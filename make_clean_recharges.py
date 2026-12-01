import os
import pandas as pd

# 1. Find raw recharges.csv
if os.path.exists("data/raw/recharges.csv"):
    raw_recharges = "data/raw/recharges.csv"
elif os.path.exists("data/recharges.csv"):
    raw_recharges = "data/recharges.csv"
else:
    raw_recharges = "recharges.csv"

# 2. Load raw recharges and clean subscribers
recharges = pd.read_csv(raw_recharges)
subs = pd.read_csv("data/clean/subscribers.csv")

# 3. Clean IDs and drop duplicate rows / duplicate recharge_ids
recharges["recharge_id"] = recharges["recharge_id"].astype(str).str.strip()
recharges["subscriber_id"] = recharges["subscriber_id"].astype(str).str.strip()
recharges = recharges.drop_duplicates()
recharges = recharges.drop_duplicates(subset=["recharge_id"], keep="first")

# 4. Remove rows whose subscriber_id is not in clean subscribers.csv (10 orphan rows)
valid_ids = set(subs["subscriber_id"])
recharges = recharges[recharges["subscriber_id"].isin(valid_ids)].copy()

# 5. Lowercase status ('SUCCESS' / 'Success' -> 'success')
recharges["status"] = recharges["status"].astype(str).str.strip().str.lower()

# 6. Parse recharge_date cleanly
recharges["recharge_date"] = pd.to_datetime(recharges["recharge_date"]).dt.strftime("%Y-%m-%d")

# 7. Clean amount_inr: keep valid numbers, and rebuild non-numeric values from monthly_recharge_inr
numeric_amount = pd.to_numeric(recharges["amount_inr"], errors="coerce")
bad_amount_mask = numeric_amount.isna()
print("Rebuilt non-numeric amounts:", int(bad_amount_mask.sum()))

sub_monthly_map = subs.set_index("subscriber_id")["monthly_recharge_inr"]
recharges["amount_inr"] = numeric_amount.fillna(recharges["subscriber_id"].map(sub_monthly_map))

# 8. Save cleaned file to data/clean/recharges.csv
os.makedirs("data/clean", exist_ok=True)
recharges.to_csv("data/clean/recharges.csv", index=False)

# 9. Print summary checks
success_total = recharges.loc[recharges["status"] == "success", "amount_inr"].sum()
print("Done! Saved to data/clean/recharges.csv")
print("Clean recharges rows:", len(recharges))
print("Status counts:\n", recharges["status"].value_counts())
print("Total success amount_inr:", int(round(success_total)))