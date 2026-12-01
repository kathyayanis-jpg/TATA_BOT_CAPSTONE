import os
import pandas as pd
from sklearn.model_selection import train_test_split

# 1. Load prepared feature dataset
df = pd.read_csv("data/processed/modeling_features.csv")

target_col = "churned"
X = df.drop(columns=[target_col])
y = df[target_col].astype(int)

# 2. First hold out 20% as the final unseen TEST set (random_state=42)
X_train_val, X_test, y_train_val, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    stratify=y,
    random_state=42,
)

# 3. Split the remaining 80% into TRAIN (75% of 80% = 60% total) and VALIDATION (25% of 80% = 20% total)
X_train, X_val, y_train, y_val = train_test_split(
    X_train_val,
    y_train_val,
    test_size=0.25,
    stratify=y_train_val,
    random_state=42,
)

os.makedirs("data/splits", exist_ok=True)
X_train.to_csv("data/splits/X_train.csv", index=False)
X_val.to_csv("data/splits/X_val.csv", index=False)
X_test.to_csv("data/splits/X_test.csv", index=False)
y_train.to_csv("data/splits/y_train.csv", index=False)
y_val.to_csv("data/splits/y_val.csv", index=False)
y_test.to_csv("data/splits/y_test.csv", index=False)

print("Split complete with random_state=42:")
print(f"Train rows: {len(X_train)} | churn rate: {y_train.mean():.4f}")
print(f"Val rows:   {len(X_val)} | churn rate: {y_val.mean():.4f}")
print(f"Test rows:  {len(X_test)} | churn rate: {y_test.mean():.4f}")