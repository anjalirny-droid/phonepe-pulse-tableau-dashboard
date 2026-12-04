"""
PhonePe Pulse - Data Extraction Script
======================================
Reads the JSON files from the PhonePe Pulse GitHub repository
(https://github.com/PhonePe/pulse) and converts them into 6 CSV files
for analysis in Tableau and storage in SQL.

How to run:
    1. git clone https://github.com/PhonePe/pulse.git
    2. python data_extraction.py pulse/data

Output (in the "csv_output" folder):
    aggregated_transaction.csv  - State, Year, Quarter, Transaction_Type, Count, Amount
    aggregated_user.csv         - State, Year, Quarter, Registered_Users
    map_transaction.csv         - State, Year, Quarter, District, Count, Amount
    map_user.csv                - State, Year, Quarter, District, Registered_Users
    top_transaction.csv         - State, Year, Quarter, District, Count, Amount
    top_user.csv                - State, Year, Quarter, District, Registered_Users

Note: PhonePe restructured this repository in September 2026 (the "amount"
field was removed and earlier periods were restated). If the "amount" key
is missing from a file, the Amount column is left empty.
"""

import json
import os
import sys

import pandas as pd


def clean_state(name):
    """'andaman-&-nicobar-islands' -> 'Andaman & Nicobar Islands'"""
    return name.replace("-", " ").title()


def clean_district(name):
    """'ernakulam district' -> 'Ernakulam'"""
    name = name.strip()
    if name.lower().endswith(" district"):
        name = name[: -len(" district")]
    return name.title()


def walk_state_files(base_folder):
    """
    Goes through  <base_folder>/<state>/<year>/<quarter>.json
    and yields (state, year, quarter, json_data) for every file.
    """
    if not os.path.isdir(base_folder):
        print(f"  Folder not found, skipped: {base_folder}")
        return
    for state in sorted(os.listdir(base_folder)):
        state_path = os.path.join(base_folder, state)
        if not os.path.isdir(state_path):
            continue
        for year in sorted(os.listdir(state_path)):
            year_path = os.path.join(state_path, year)
            if not os.path.isdir(year_path):
                continue
            for file_name in sorted(os.listdir(year_path)):
                if not file_name.endswith(".json"):
                    continue
                quarter = int(file_name.replace(".json", ""))
                with open(os.path.join(year_path, file_name), encoding="utf-8") as f:
                    data = json.load(f)
                yield clean_state(state), int(year), quarter, data.get("data") or {}


def extract_aggregated_transaction(data_root):
    rows = []
    folder = os.path.join(data_root, "aggregated", "transaction", "country", "india", "state")
    for state, year, quarter, d in walk_state_files(folder):
        for item in d.get("transactionData") or []:
            for metric in item.get("paymentInstruments") or []:
                rows.append({
                    "State": state, "Year": year, "Quarter": quarter,
                    "Transaction_Type": item.get("name"),
                    "Transaction_Count": metric.get("count"),
                    "Transaction_Amount": metric.get("amount"),
                })
    return pd.DataFrame(rows)


def extract_aggregated_user(data_root):
    rows = []
    folder = os.path.join(data_root, "aggregated", "user", "country", "india", "state")
    for state, year, quarter, d in walk_state_files(folder):
        agg = d.get("aggregated") or {}
        rows.append({
            "State": state, "Year": year, "Quarter": quarter,
            "Registered_Users": agg.get("registeredUsers", agg.get("registeredCount")),
        })
    return pd.DataFrame(rows)


def extract_map_transaction(data_root):
    rows = []
    folder = os.path.join(data_root, "map", "transaction", "hover", "country", "india", "state")
    for state, year, quarter, d in walk_state_files(folder):
        for item in d.get("hoverDataList") or []:
            for metric in item.get("metric") or []:
                rows.append({
                    "State": state, "Year": year, "Quarter": quarter,
                    "District": clean_district(item.get("name", "")),
                    "Transaction_Count": metric.get("count"),
                    "Transaction_Amount": metric.get("amount"),
                })
    return pd.DataFrame(rows)


def extract_map_user(data_root):
    rows = []
    folder = os.path.join(data_root, "map", "user", "hover", "country", "india", "state")
    for state, year, quarter, d in walk_state_files(folder):
        for district, values in (d.get("hoverData") or {}).items():
            rows.append({
                "State": state, "Year": year, "Quarter": quarter,
                "District": clean_district(district),
                "Registered_Users": values.get("registeredUsers", values.get("registeredCount")),
            })
    return pd.DataFrame(rows)


def extract_top_transaction(data_root):
    rows = []
    folder = os.path.join(data_root, "top", "transaction", "country", "india", "state")
    for state, year, quarter, d in walk_state_files(folder):
        for item in d.get("districts") or []:
            metric = item.get("metric") or {}
            rows.append({
                "State": state, "Year": year, "Quarter": quarter,
                "District": clean_district(item.get("entityName", "")),
                "Transaction_Count": metric.get("count"),
                "Transaction_Amount": metric.get("amount"),
            })
    return pd.DataFrame(rows)


def extract_top_user(data_root):
    rows = []
    folder = os.path.join(data_root, "top", "user", "country", "india", "state")
    for state, year, quarter, d in walk_state_files(folder):
        for item in d.get("districts") or []:
            rows.append({
                "State": state, "Year": year, "Quarter": quarter,
                "District": clean_district(item.get("name", item.get("entityName", ""))),
                "Registered_Users": item.get("registeredUsers", item.get("registeredCount")),
            })
    return pd.DataFrame(rows)


def main():
    data_root = sys.argv[1] if len(sys.argv) > 1 else os.path.join("pulse", "data")
    out_dir = "csv_output"
    os.makedirs(out_dir, exist_ok=True)

    jobs = {
        "aggregated_transaction.csv": extract_aggregated_transaction,
        "aggregated_user.csv": extract_aggregated_user,
        "map_transaction.csv": extract_map_transaction,
        "map_user.csv": extract_map_user,
        "top_transaction.csv": extract_top_transaction,
        "top_user.csv": extract_top_user,
    }
    for file_name, extract in jobs.items():
        df = extract(data_root)
        df = df.drop_duplicates()
        df.to_csv(os.path.join(out_dir, file_name), index=False)
        print(f"{file_name:28s} {len(df):>7,} rows")

    print(f"\nDone. CSV files saved in '{out_dir}' folder.")


if __name__ == "__main__":
    main()
