import sqlite3

conn = sqlite3.connect("data/tataplay.db")
cursor = conn.cursor()

for table in ["subscribers", "recharges", "plans"]:
    cursor.execute(f"PRAGMA table_info({table})")
    cols = [row[1] for row in cursor.fetchall()]
    print(f"{table} columns:", cols)

conn.close()