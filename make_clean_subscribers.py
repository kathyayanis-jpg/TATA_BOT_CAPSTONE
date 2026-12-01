import os
import pandas as pd
import numpy as np

# 1. Find the raw subscribers.csv file
if os.path.exists("data/raw/subscribers.csv"):
    raw_file = "data/raw/subscribers.csv"
elif os.path.exists("data/subscribers.csv"):
    raw_file = "data/subscribers.csv"
else:
    raw_file = "subscribers.csv"

# 2. Read the CSV file into a table (DataFrame)
df = pd.read_csv(raw_file)

# 3. Remove duplicate subscriber rows
df = df.drop_duplicates()
df = df.drop_duplicates(subset=["subscriber_id"], keep="first")

# 4. Clean the 'age' column (keep only ages from 10 to 100)
df["age"] = pd.to_numeric(df["age"], errors="coerce")
df.loc[df["age"] < 10, "age"] = np.nan
df.loc[df["age"] > 100, "age"] = np.nan

# 5. Clean the 'payment_mode' column (fix spaces/capital letters, keep blanks as missing)
df["payment_mode"] = df["payment_mode"].str.strip().str.lower()
df["payment_mode"] = df["payment_mode"].replace({
    "upi": "UPI",
    "card": "Card",
    "netbanking": "NetBanking",
    "net banking": "NetBanking",
    "cash": "Cash",
})

# 6. Create the 'data/clean' folder if it does not exist yet
os.makedirs("data/clean", exist_ok=True)

# 7. Save the cleaned table to data/clean/subscribers.csv
df.to_csv("data/clean/subscribers.csv", index=False)

# 8. Print simple results to check our work
print("Done! Saved to data/clean/subscribers.csv")
print("Total rows:", len(df))
print("Churned count:", (df["churned"] == 1).sum())
print("Missing ages:", df["age"].isna().sum())
print("Missing payment modes:", df["payment_mode"].isna().sum())
