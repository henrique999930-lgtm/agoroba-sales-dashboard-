# scripts/preview_db.py
import sqlite3
import pandas as pd
conn = sqlite3.connect("database/sales_insight.db")
tables = [row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table';")]
print("Tabelas no DB:", tables)
for t in tables:
    print("\n---", t, "---")
    df = pd.read_sql(f"SELECT * FROM {t} LIMIT 5", conn)
    print(df)
conn.close()
