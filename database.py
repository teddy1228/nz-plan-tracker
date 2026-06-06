import sqlite3
import os
from datetime import datetime

# Database file location (auto-created if it doesn't exist), inside the data folder
DB_PATH = "data/plans.db"


def init_db():
    # Make sure the data folder exists, create it if not
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Create the table only if it doesn't already exist
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS plan_snapshots (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            provider    TEXT,
            name        TEXT,
            price       TEXT,
            sale_price  TEXT,
            data_mb     TEXT,
            period      TEXT,
            scraped_at  TEXT
        )
    """)

    conn.commit()
    conn.close()
    print("Database ready:", DB_PATH)


def save_plans(plans):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Current timestamp, shared by this batch of records
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    for plan in plans:
        cursor.execute("""
            INSERT INTO plan_snapshots
                (provider, name, price, sale_price, data_mb, period, scraped_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            plan["provider"],
            plan["name"],
            plan["price"],
            plan["sale_price"],
            plan["data_mb"],
            plan["period"],
            now,
        ))

    conn.commit()
    conn.close()
    print(f"Saved {len(plans)} records, timestamp {now}")


def get_all_plans():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row   # Return rows as dict-like objects
    cursor = conn.cursor()

    cursor.execute("""
        SELECT provider, name, price, sale_price, data_mb, period, scraped_at
        FROM plan_snapshots
        ORDER BY scraped_at DESC
    """)

    rows = cursor.fetchall()
    conn.close()

    # Convert each row into a plain dictionary
    return [dict(row) for row in rows]


# Initialize the database when this file is run directly
if __name__ == "__main__":
    init_db()