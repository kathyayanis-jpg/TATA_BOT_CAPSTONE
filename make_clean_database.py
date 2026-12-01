import sqlite3
import pandas as pd

# 1. Read the 3 cleaned CSV files
subscribers = pd.read_csv("data/clean/subscribers.csv")
recharges = pd.read_csv("data/clean/recharges.csv")
plans = pd.read_csv("data/clean/plans.csv")

# 2. Connect to (or create) the SQLite database file data/tataplay.db
conn = sqlite3.connect("data/tataplay.db")

# 3. Save each DataFrame as a table inside data/tataplay.db
subscribers.to_sql("subscribers", conn, if_exists="replace", index=False)
recharges.to_sql("recharges", conn, if_exists="replace", index=False)
plans.to_sql("plans", conn, if_exists="replace", index=False)

# 4. Check row counts inside the database to be 100% sure
cursor = conn.cursor()
for table_name in ["subscribers", "recharges", "plans"]:
    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
    count = cursor.fetchone()[0]
    print(f"Table '{table_name}' row count:", count)

# 5. Close the database connection
conn.close()
print("Done! Database saved to data/tataplay.db")