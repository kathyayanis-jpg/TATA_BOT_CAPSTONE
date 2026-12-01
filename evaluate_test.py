import joblib
import pandas as pd
from pandas.api.types import is_bool_dtype, is_numeric_dtype
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

COST_FN = 1200.0
COST_FP = 300.0
NO_ACTION_BASELINE_COST = 74160.0
BEST_MODEL_NAME = "gradient_boosting"
BEST_THRESHOLD = 0.20

X_train = pd.read_csv("data/splits/X_train.csv")
X_test = pd.read_csv("data/splits/X_test.csv")
y_test = pd.read_csv("data/splits/y_test.csv").squeeze("columns").astype(int)

for col in X_train.columns:
    s = X_train[col]
    if is_numeric_dtype(s) and not is_bool_dtype(s):
        X_test[col] = pd.to_numeric(X_test[col], errors="coerce")
    else:
        converted = pd.to_numeric(s, errors="coerce")
        non_null_orig = s.notna().sum()
        non_null_conv = converted.notna().sum()
        if non_null_orig > 0 and non_null_orig == non_null_conv:
            X_test[col] = pd.to_numeric(X_test[col], errors="coerce")
        else:
            X_test[col] = X_test[col].astype(str).where(X_test[col].notna(), other=pd.NA)

model = joblib.load(f"models/{BEST_MODEL_NAME}.joblib")
test_probs = model.predict_proba(X_test)[:, 1]
test_preds = (test_probs >= BEST_THRESHOLD).astype(int)

tn, fp, fn, tp = confusion_matrix(y_test, test_preds, labels=[0, 1]).ravel()
test_cost = fn * COST_FN + fp * COST_FP
cost_pct = 100.0 * test_cost / NO_ACTION_BASELINE_COST

print("=== Final Held-Out Test Set Evaluation ===")
print(f"Model:          {BEST_MODEL_NAME}")
print(f"Threshold:      {BEST_THRESHOLD:.2f}")
print(f"ROC-AUC:        {roc_auc_score(y_test, test_probs):.4f}")
print(f"Precision:      {precision_score(y_test, test_preds, zero_division=0):.4f}")
print(f"Recall:         {recall_score(y_test, test_preds, zero_division=0):.4f}")
print(f"F1-Score:       {f1_score(y_test, test_preds, zero_division=0):.4f}")
print(f"Business Cost:  INR {test_cost:.2f} ({cost_pct:.2f}% of baseline | FN={fn} @ {COST_FN}, FP={fp} @ {COST_FP})")
print(f"Confusion Mat:  TN={tn}, FP={fp}, FN={fn}, TP={tp}\n")
print(classification_report(y_test, test_preds, digits=4))