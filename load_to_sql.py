"""
PhonePe Pulse - Load CSVs into SQL (SQLite) and run KPI queries
===============================================================
How to run (after data_extraction.py):
    python load_to_sql.py

What it does:
    1. Creates the database file "phonepe_pulse.db"
    2. Creates the 6 tables from schema.sql
    3. Loads the 6 CSV files from the "csv_output" folder into those tables
    4. Runs the KPI queries in schema.sql and prints the results

SQLite comes built into Python, so nothing extra needs installing.
"""

import os
import sqlite3

import pandas as pd

CSV_FOLDER = "csv_output"
DB_FILE = "phonepe_pulse.db"
SCHEMA_FILE = "schema.sql"

TABLES = [
    "aggregated_transaction",
    "aggregated_user",
    "map_transaction",
    "map_user",
    "top_transaction",
    "top_user",
]


def split_schema(sql_text):
    """Separate the CREATE TABLE part from the named KPI queries."""
    parts = sql_text.split("-- QUERY:")
    create_part = parts[0]
    queries = []
    for block in parts[1:]:
        title, _, body = block.partition("\n")
        queries.append((title.strip(), body.strip()))
    return create_part, queries


def main():
    with open(SCHEMA_FILE, encoding="utf-8") as f:
        create_sql, queries = split_schema(f.read())

    conn = sqlite3.connect(DB_FILE)

    # Step 1 + 2: create tables
    conn.executescript(create_sql)

    # Step 3: load CSVs
    for table in TABLES:
        csv_path = os.path.join(CSV_FOLDER, f"{table}.csv")
        df = pd.read_csv(csv_path)
        df.to_sql(table, conn, if_exists="append", index=False)
        print(f"Loaded {len(df):>7,} rows into {table}")

    # Step 4: run KPI queries
    pd.set_option("display.width", 120)
    for title, sql in queries:
        print("\n" + "=" * 70)
        print(title)
        print("=" * 70)
        print(pd.read_sql_query(sql, conn).to_string(index=False))

    conn.close()
    print(f"\nDatabase saved as '{DB_FILE}'.")


if __name__ == "__main__":
    main()
