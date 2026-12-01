import os
import pandas as pd

# 1. Load cleaned tables
subs = pd.read_csv("data/clean/subscribers.csv")
recharges = pd.read_csv("data/clean/recharges.csv")

# 2. Standardize messy city names & casing (safe mapping of known aliases)
city_map = {
    "madras": "Chennai",
    "chennai": "Chennai",
    "hyd": "Hyderabad",
    "hyderabad": "Hyderabad",
    "bombay": "Mumbai",
    "mumbai": "Mumbai",
    "calcutta": "Kolkata",
    "kolkata": "Kolkata",
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "new delhi": "Delhi",
    "delhi": "Delhi",
    "pune": "Pune",
}
subs["city_clean"] = (
    subs["city"]
    .astype(str)
    .str.strip()
    .str.lower()
    .map(city_map)
    .fillna(subs["city"].astype(str).str.strip().str.title())
)

# 3. Optional pre-2026-04-01 recharge summary per subscriber (strictly before April 2026 churn window)
recharges["recharge_date"] = pd.to_datetime(recharges["recharge_date"], errors="coerce")
pre_cutoff = recharges[recharges["recharge_date"] < "2026-04-01"].copy()

rec_summary = (
    pre_cutoff.groupby("subscriber_id")
    .agg(
        pre_cutoff_recharges_count=("recharge_id", "count"),
        pre_cutoff_success_count=("status", lambda s: (s == "success").sum()),
        pre_cutoff_failed_count=("status", lambda s: (s == "failed").sum()),
        pre_cutoff_success_amount_inr=(
            "amount_inr",
            lambda amt: amt[pre_cutoff.loc[amt.index, "status"] == "success"].sum(),
        ),
    )
    .reset_index()
)

df = subs.merge(rec_summary, on="subscriber_id", how="left")
for col in [
    "pre_cutoff_recharges_count",
    "pre_cutoff_success_count",
    "pre_cutoff_failed_count",
    "pre_cutoff_success_amount_inr",
]:
    df[col] = df[col].fillna(0)

# 4. Drop leaky columns & raw uncleaned city/ID columns before modeling
leaky_or_id_cols = [
    "subscriber_id",
    "city",
    "closure_request_logged",
    "next_cycle_recharge_inr",
]
cols_to_drop = [c for c in leaky_or_id_cols if c in df.columns]
model_df = df.drop(columns=cols_to_drop)

os.makedirs("data/processed", exist_ok=True)
model_df.to_csv("data/processed/modeling_features.csv", index=False)

print("Saved data/processed/modeling_features.csv")
print("Shape:", model_df.shape)
print("Dropped columns:", cols_to_drop)
print("Columns kept:", list(model_df.columns))