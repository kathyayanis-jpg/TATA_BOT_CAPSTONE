import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score

COST_FN = 1200.0
COST_FP = 300.0
NO_ACTION_BASELINE_COST = 74160.0
MAX_ALLOWED_COST = 0.60 * NO_ACTION_BASELINE_COST  # 44496.0
MIN_RECALL = 0.55
MIN_F1 = 0.50

X_val = pd.read_csv("data/splits/X_val.csv")
y_val = pd.read_csv("data/splits/y_val.csv").squeeze("columns").astype(int)

model_names = ["logistic_regression", "random_forest", "gradient_boosting"]
thresholds = np.round(np.linspace(0.10, 0.90, 81), 2)

best_overall = None
summary_rows = []

for name in model_names:
    pipe = joblib.load(f"models/{name}.joblib")
    probs = pipe.predict_proba(X_val)[:, 1]

    eligible_rows = []
    all_rows = []

    for th in thresholds:
        preds = (probs >= th).astype(int)
        tn, fp, fn, tp = confusion_matrix(y_val, preds, labels=[0, 1]).ravel()
        total_cost = fn * COST_FN + fp * COST_FP
        rec = recall_score(y_val, preds, zero_division=0)
        prec = precision_score(y_val, preds, zero_division=0)
        f1 = f1_score(y_val, preds, zero_division=0)
        meets_benchmarks = (
            (rec >= MIN_RECALL)
            and (f1 >= MIN_F1)
            and (total_cost <= MAX_ALLOWED_COST)
        )

        row = {
            "model": name,
            "threshold": float(th),
            "business_cost": round(total_cost, 2),
            "cost_vs_baseline_pct": round(100.0 * total_cost / NO_ACTION_BASELINE_COST, 2),
            "recall": round(rec, 4),
            "precision": round(prec, 4),
            "f1": round(f1, 4),
            "fn": int(fn),
            "fp": int(fp),
            "meets_all_targets": meets_benchmarks,
        }
        all_rows.append(row)
        if meets_benchmarks:
            eligible_rows.append(row)

    candidates = eligible_rows if eligible_rows else all_rows
    best_for_model = min(candidates, key=lambda r: r["business_cost"])
    summary_rows.append(best_for_model)

    if best_overall is None or best_for_model["business_cost"] < best_overall["business_cost"]:
        best_overall = best_for_model

print(f"No-Action Baseline Cost: INR {NO_ACTION_BASELINE_COST:.2f} | 60% Cap: INR {MAX_ALLOWED_COST:.2f}")
print("=== Best Threshold per Model on Validation (0.10 to 0.90 Sweep) ===")
print(pd.DataFrame(summary_rows).to_string(index=False))
print("\nBest Overall Model & Threshold:", best_overall)