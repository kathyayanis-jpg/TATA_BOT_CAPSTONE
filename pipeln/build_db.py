import sqlite3
import pandas as pd

# 1. Load raw CSV files
plans = pd.read_csv("data/raw/plans.csv", keep_default_na=False)
subscribers = pd.read_csv("data/raw/subscribers.csv", keep_default_na=False)
recharges = pd.read_csv("data/raw/recharges.csv", keep_default_na=False)
tickets = pd.read_csv("data/raw/tickets.csv", keep_default_na=False)

# 2. Now Remove exact duplicate rows
subscribers = subscribers.drop_duplicates()
recharges = recharges.drop_duplicates()

# 3. Give city names in subscribers
cty_mp = {
    "madras": "Chennai",
    "bombay": "Mumbai",
    "bangalore": "Bengaluru",
    "new delhi": "Delhi",
    "hyd": "Hyderabad",
    "calcutta": "Kolkata",
}
subscribers["city"] = (
    subscribers["city"]
    .str.strip()
    .str.lower()
    .replace(cty_mp)
    .str.title()
)

# 4. Neutralize auto_renew values
subscribers["auto_renew"] = (
    subscribers["auto_renew"]
    .str.strip()
    .str.lower()
    .map({"yes": "Yes", "y": "Yes", "no": "No", "n": "No"})
)

# 5. Fix impossible ages and empty values in subscribers
subscribers["age"] = pd.to_numeric(subscribers["age"], errors="coerce")
subscribers.loc[
    (subscribers["age"] <= 0) | (subscribers["age"] > 120), "age"
] = pd.NA

subscribers["payment_mode"] = subscribers["payment_mode"].replace("", "Unknown")
subscribers["next_cycle_recharge_inr"] = pd.to_numeric(
    subscribers["next_cycle_recharge_inr"], errors="coerce"
)

# 6. Clean recharges: strip 'INR ', lowercase status,uncommon subscriber_ids
recharges["amount_inr"] = (
    recharges["amount_inr"].str.replace("INR ", "", regex=False).astype(float)
)
recharges["status"] = recharges["status"].str.strip().str.lower()
recharges = recharges[recharges["subscriber_id"].isin(subscribers["subscriber_id"])]

# 7. Save cleaned tables to SQLite database
conn = sqlite3.connect("data/tataplay.db")
plans.to_sql("plans", conn, if_exists="replace", index=False)
subscribers.to_sql("subscribers", conn, if_exists="replace", index=False)
recharges.to_sql("recharges", conn, if_exists="replace", index=False)
tickets.to_sql("tickets", conn, if_exists="replace", index=False)

# 8. Verify row counts per table
for table_name in ["plans", "subscribers", "recharges", "tickets"]:
    row_count = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
    print(f"{table_name}: {row_count} rows")

# 9. Run SQLite window function query (running recharge total per subscriber)
window_query = """
SELECT
    subscriber_id,
    recharge_date,
    amount_inr,
    ROW_NUMBER() OVER (
        PARTITION BY subscriber_id
        ORDER BY recharge_date DESC
    ) AS recharge_rank_latest_first,
    SUM(amount_inr) OVER (
        PARTITION BY subscriber_id
        ORDER BY recharge_date
    ) AS cumulative_recharge_inr
FROM recharges
WHERE status = 'success'
LIMIT 10;
"""
print(pd.read_sql_query(window_query, conn))

conn.close()