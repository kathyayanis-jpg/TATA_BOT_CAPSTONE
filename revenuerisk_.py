import os
import sqlite3
import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# Paths to existing files and the new output file
DB_PATH = os.path.join("data", "tataplay.db")
MODEL_PATH = os.path.join("models", "gradient_boosting.joblib")
TRAIN_SPLIT_PATH = os.path.join("data", "splits", "X_train.csv")
OUT_CSV = os.path.join("data", "processed", "revenue_at_risk.csv")

# Cutoff date and churn threshold from Part B
CUTOFF_DATE = "2026-03-31"
CHURN_THRESHOLD = 0.20

# Features used to group subscribers into 4 segments
SEGMENT_COLS = [
    "tenure_months",
    "monthly_recharge_inr",
    "add_on_count",
    "hours_watched_per_week",
    "hd_hours_per_week",
    "sports_hours_per_week",
    "channels_watched",
    "support_calls_90d",
]

# Features used to predict next-cycle recharge spend
NUM_COLS = [
    "tenure_months",
    "age",
    "add_on_count",
    "monthly_recharge_inr",
    "hours_watched_per_week",
    "hd_hours_per_week",
    "sports_hours_per_week",
    "channels_watched",
    "support_calls_90d",
    "pre_cutoff_recharges_count",
    "pre_cutoff_success_count",
    "pre_cutoff_failed_count",
    "pre_cutoff_success_amount_inr",
]
CAT_COLS = ["plan_id", "payment_mode", "auto_renew"]


def load_data():
    """Read subscribers and recharges from SQLite and add pre-cutoff recharge counts."""
    conn = sqlite3.connect(DB_PATH)
    subs = pd.read_sql_query("SELECT * FROM subscribers", conn)
    rech = pd.read_sql_query("SELECT * FROM recharges", conn)
    conn.close()

    # Keep only recharges on or before March 31, 2026
    past_rech = rech[rech["recharge_date"] <= CUTOFF_DATE].copy()
    past_rech["is_success"] = (past_rech["status"] == "success").astype(int)
    past_rech["is_failed"] = (past_rech["status"] == "failed").astype(int)
    past_rech["success_amt"] = np.where(
        past_rech["status"] == "success", past_rech["amount_inr"], 0.0
    )

    summary = (
        past_rech.groupby("subscriber_id", as_index=False)
        .agg(
            pre_cutoff_recharges_count=("recharge_id", "count"),
            pre_cutoff_success_count=("is_success", "sum"),
            pre_cutoff_failed_count=("is_failed", "sum"),
            pre_cutoff_success_amount_inr=("success_amt", "sum"),
        )
    )

    df = subs.merge(summary, on="subscriber_id", how="left")
    for col in [
        "pre_cutoff_recharges_count",
        "pre_cutoff_success_count",
        "pre_cutoff_failed_count",
        "pre_cutoff_success_amount_inr",
    ]:
        df[col] = df[col].fillna(0)

    return df


def make_segments(df):
    """Group subscribers into 4 segments using KMeans."""
    seg_x = df[SEGMENT_COLS].apply(pd.to_numeric, errors="coerce").fillna(0)

    seg_pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("kmeans", KMeans(n_clusters=4, random_state=42, n_init=10)),
    ])
    df["segment"] = seg_pipeline.fit_predict(seg_x)
    return df


def add_churn_score(df):
    """Get churn probability from the Part B Gradient Boosting model."""
    model = joblib.load(MODEL_PATH)
    X_train = pd.read_csv(TRAIN_SPLIT_PATH)

    aligned = df.reindex(columns=list(X_train.columns))
    df["p_churn"] = model.predict_proba(aligned)[:, 1]
    df["churn_alert_020"] = (df["p_churn"] >= CHURN_THRESHOLD).astype(int)
    return df


def predict_next_spend(df):
    """Train Ridge regression on non-churners with known next-cycle spend, then predict spend."""
    spend_rows = df[(df["churned"] == 0) & (df["next_cycle_recharge_inr"].notna())].copy()
    spend_rows["next_cycle_recharge_inr"] = pd.to_numeric(
        spend_rows["next_cycle_recharge_inr"], errors="coerce"
    )
    spend_rows = spend_rows.dropna(subset=["next_cycle_recharge_inr"])

    for col in NUM_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        spend_rows[col] = pd.to_numeric(spend_rows[col], errors="coerce")

    for col in CAT_COLS:
        df[col] = df[col].replace("", np.nan).fillna("Unknown").astype(str)
        spend_rows[col] = spend_rows[col].replace("", np.nan).fillna("Unknown").astype(str)

    # Split into 60% train, 20% validation, 20% test
    rng = np.random.default_rng(42)
    pick = rng.random(len(spend_rows))
    train_df = spend_rows[pick < 0.60]
    val_df = spend_rows[(pick >= 0.60) & (pick < 0.80)]
    test_df = spend_rows[pick >= 0.80]

    num_step = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])
    cat_step = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore")),
    ])

    prep = ColumnTransformer([
        ("num", num_step, NUM_COLS),
        ("cat", cat_step, CAT_COLS),
    ])

    spend_model = Pipeline([
        ("prep", prep),
        ("ridge", Ridge(alpha=1.0, random_state=42)),
    ])

    features = NUM_COLS + CAT_COLS
    spend_model.fit(train_df[features], train_df["next_cycle_recharge_inr"])

    for name, part in [("Validation", val_df), ("Test", test_df)]:
        if len(part) > 0:
            preds = spend_model.predict(part[features])
            mae = mean_absolute_error(part["next_cycle_recharge_inr"], preds)
            rmse = root_mean_squared_error(part["next_cycle_recharge_inr"], preds)
            print(f"Spend Model ({name}) -> MAE: INR {mae:.2f} | RMSE: INR {rmse:.2f}")

    raw_preds = spend_model.predict(df[features])
    df["pred_next_spend_inr"] = np.clip(raw_preds, 50.0, None)
    return df


def main():
    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)

    df = load_data()
    df = make_segments(df)
    df = add_churn_score(df)
    df = predict_next_spend(df)

    # Expected revenue at risk = churn probability * predicted next-cycle spend
    df["expected_revenue_at_risk_inr"] = df["p_churn"] * df["pred_next_spend_inr"]

    ranked = df.sort_values("expected_revenue_at_risk_inr", ascending=False).reset_index(drop=True)
    ranked["risk_rank"] = ranked.index + 1

    print("\n--- Segment Summary ---")
    seg_table = ranked.groupby("segment", as_index=False).agg(
        subscribers=("subscriber_id", "count"),
        avg_tenure_mo=("tenure_months", "mean"),
        avg_weekly_hrs=("hours_watched_per_week", "mean"),
        avg_p_churn=("p_churn", "mean"),
        actual_churn_rate=("churned", "mean"),
        total_rev_at_risk_inr=("expected_revenue_at_risk_inr", "sum"),
    )
    print(seg_table.to_string(index=False))

    print("\n--- Top 10 Subscribers by Revenue at Risk ---")
    show_cols = [
        "risk_rank",
        "subscriber_id",
        "segment",
        "plan_id",
        "p_churn",
        "pred_next_spend_inr",
        "expected_revenue_at_risk_inr",
        "churn_alert_020",
    ]
    print(ranked[show_cols].head(10).to_string(index=False))

    ranked.to_csv(OUT_CSV, index=False)
    print(f"\nSaved file to: {OUT_CSV}")


if __name__ == "__main__":
    main()