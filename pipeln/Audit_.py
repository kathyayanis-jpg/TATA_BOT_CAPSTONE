import pandas as pd 
# 1) Load the data from the CSV file while maintaining the empty strings visible
subscribers_df = pd.read_csv("data/raw/subscribers.csv",keep_default_na=False)
recharges_df=pd.read_csv("data/raw/recharges.csv",keep_default_na=False)
# 2) Inspect shape and columns
print("subscribers shape:",subscribers_df.shape)
print("subscribers columns:",subscribers_df.columns.tolist())
print("recharges shape:",recharges_df.shape)
print("recharges columns:",recharges_df.columns.tolist())
# 3) Check for duplicate rows and  uncommon ID's 
print("exact duplicate rows in subscribers:",subscribers_df.duplicated().sum())
print("exact duplicate rows in recharges:",recharges_df.duplicated().sum())
if "subscriber_id" in subscribers_df.columns:
    print("unique subscriber_id's in subscribers:",subscribers_df["subscriber_id"].nunique())
# 4) check empty strings ("") per column in subscribers
for col in subscribers_df.columns: 
    empty_count = (subscribers_df[col] == "").sum()
    if empty_count > 0:
        print(f"Column '{col}' has {empty_count} empty strings.") 
# 5) check wheather the recharges has subscriber_id's that are not in subscribers
if "subscriber_id" in subscribers_df.columns and "subscriber_id" in recharges_df.columns:
   valid_ids=set(subscribers_df["subscriber_id"])
   invalid_ids=(~recharges_df["subscriber_id"].isin(valid_ids)).sum()
   print("recharges with unknown subscriber_id's:",invalid_ids)

# 6) Check messy city names & auto_renew values in subscribers
print("Unique cities:", subscribers_df["city"].unique().tolist())
print("Unique auto_renew:", subscribers_df["auto_renew"].unique().tolist())
# 7) Check impossible ages (<= 0 or > 120)
ages = pd.to_numeric(subscribers_df["age"], errors="coerce")
bad_ages = subscribers_df[(ages <= 0) | (ages > 120)]
print("Impossible age count:", len(bad_ages))
print("Impossible age values:", bad_ages["age"].tolist())
# 8) Check 'INR ' text inside amount_inr & casing in status (recharges)
inr_prefixed = recharges_df["amount_inr"].str.startswith("INR ", na=False).sum()
print("Recharges with 'INR ' prefix:", inr_prefixed)
print("Unique recharge statuses:", recharges_df["status"].unique().tolist())
# 9) Check unreadable '...' tickets in tickets.csv
tickets = pd.read_csv("data/raw/tickets.csv", dtype=str)
bad_tickets = (tickets["text"].str.strip() == "...").sum()
print("Unreadable '...' tickets:", bad_tickets)
print("unique auto_renew values:",subscribers_df["auto_renew"].unique().tolist())
ages_num=pd.to_numeric(subscribers_df["age"],errors="coerce")
wrong_ages=subscribers_df[(ages_num<=0) | (ages_num>120)]
print("count of impossible ages:",len(wrong_ages),"values:",wrong_ages["age"].tolist())
print("count of recharges with 'INR ' prefix:",recharges_df["amount_inr"].str.startswith("INR ",na=False).sum())
print("unique recharge statuses:",recharges_df["status"].unique().tolist())
print("count of unreadable '...' tickets:",(tickets["text"].str.strip()=="...").sum())