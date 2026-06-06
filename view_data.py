import sqlite3

DB_PATH = "data/plans.db"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Read all rows from the table, newest first
cursor.execute("""
    SELECT provider, name, price, sale_price, data_mb, period, scraped_at
    FROM plan_snapshots
    ORDER BY scraped_at DESC
""")

rows = cursor.fetchall()

print(f"Total records: {len(rows)}")
print("=" * 80)
for row in rows:
    provider, name, price, sale_price, data_mb, period, scraped_at = row
    print(f"[{scraped_at}] {provider} | {name} | ${price} (sale ${sale_price}) | {data_mb}MB | {period}")

conn.close()