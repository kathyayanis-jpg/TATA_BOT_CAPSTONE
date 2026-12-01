import os
import joblib
import pandas as pd
from pandas.api.types import is_bool_dtype, is_numeric_dtype
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# 1. Load split datasets
X_train = pd.read_csv("data/splits/X_train.csv")
X_val = pd.read_csv("data/splits/X_val.csv")
y_train = pd.read_csv("data/splits/y_train.csv").squeeze("columns").astype(int)
y_val = pd.read_csv("data/splits/y_val.csv").squeeze("columns").astype(int)

# 2. Separate true numeric columns from text/ID/categorical columns strictly from X_train
numeric_cols = []
categorical_cols = []

for col in X_train.columns:
    s = X_train[col]
    if is_numeric_dtype(s) and not is_bool_dtype(s):
        numeric_cols.append(col)
    else:
        # Check if values can actually be converted to float
        converted = pd.to_numeric(s, errors="coerce")
        non_null_orig = s.notna().sum()
        non_null_conv = converted.notna().sum()
        if non_null_orig > 0 and non_null_orig == non_null_conv:
            X_train[col] = converted
            X_val[col] = pd.to_numeric(X_val[col], errors="coerce")
            numeric_cols.append(col)
        else:
            X_train[col] = s.astype(str).where(s.notna(), other=pd.NA)
            X_val[col] = X_val[col].astype(str).where(X_val[col].notna(), other=pd.NA)
            categorical_cols.append(col)

print("Numeric columns:", numeric_cols)
print("Categorical columns:", categorical_cols)

# 3. Build preprocessing fitted ONLY inside each pipeline on X_train
numeric_transformer = Pipeline(
    steps=[
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ]
)

categorical_transformer = Pipeline(
    steps=[
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore")),
    ]
)

preprocessor = ColumnTransformer(
    transformers=[
        ("num", numeric_transformer, numeric_cols),
        ("cat", categorical_transformer, categorical_cols),
    ]
)

# 4. Candidate models
models = {
    "logistic_regression": LogisticRegression(max_iter=1000, random_state=42),
    "random_forest": RandomForestClassifier(
        n_estimators=200, random_state=42, class_weight="balanced"
    ),
    "gradient_boosting": GradientBoostingClassifier(random_state=42),
}

os.makedirs("models", exist_ok=True)
results = []

for name, clf in models.items():
    pipe = Pipeline(
        steps=[
            ("prep", preprocessor),
            ("model", clf),
        ]
    )
    pipe.fit(X_train, y_train)
    joblib.dump(pipe, f"models/{name}.joblib")

    val_probs = pipe.predict_proba(X_val)[:, 1]
    val_preds = (val_probs >= 0.50).astype(int)

    results.append(
        {
            "model": name,
            "roc_auc": round(roc_auc_score(y_val, val_probs), 4),
            "precision@0.5": round(precision_score(y_val, val_preds, zero_division=0), 4),
            "recall@0.5": round(recall_score(y_val, val_preds, zero_division=0), 4),
            "f1@0.5": round(f1_score(y_val, val_preds, zero_division=0), 4),
        }
    )

results_df = pd.DataFrame(results).sort_values(by="roc_auc", ascending=False)
print("\n=== Validation Metrics (Default Threshold = 0.50) ===")
print(results_df.to_string(index=False))