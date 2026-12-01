import os
import pandas as pd

# 1. Find raw plans.csv
if os.path.exists("data/raw/plans.csv"):
    raw_plans = "data/raw/plans.csv"
elif os.path.exists("data/plans.csv"):
    raw_plans = "data/plans.csv"
else:
    raw_plans = "plans.csv"

# 2. Read and clean plans.csv
plans = pd.read_csv(raw_plans)
plans = plans.drop_duplicates()

# 3. Save cleaned file to data/clean/plans.csv
os.makedirs("data/clean", exist_ok=True)
plans.to_csv("data/clean/plans.csv", index=False)

# 4. Print summary check
print("Done! Saved to data/clean/plans.csv")
print("Clean plans rows:", len(plans))