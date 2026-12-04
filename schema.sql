-- =====================================================================
-- PhonePe Pulse - SQL Schema and KPI Queries (SQLite)
-- Tables are filled by load_to_sql.py from the CSVs made by
-- data_extraction.py
-- =====================================================================

-- ---------- TABLES ----------

DROP TABLE IF EXISTS aggregated_transaction;
CREATE TABLE aggregated_transaction (
    State               TEXT    NOT NULL,
    Year                INTEGER NOT NULL,
    Quarter             INTEGER NOT NULL,
    Transaction_Type    TEXT    NOT NULL,
    Transaction_Count   INTEGER,
    Transaction_Amount  REAL
);

DROP TABLE IF EXISTS aggregated_user;
CREATE TABLE aggregated_user (
    State             TEXT    NOT NULL,
    Year              INTEGER NOT NULL,
    Quarter           INTEGER NOT NULL,
    Registered_Users  INTEGER
);

DROP TABLE IF EXISTS map_transaction;
CREATE TABLE map_transaction (
    State               TEXT    NOT NULL,
    Year                INTEGER NOT NULL,
    Quarter             INTEGER NOT NULL,
    District            TEXT    NOT NULL,
    Transaction_Count   INTEGER,
    Transaction_Amount  REAL
);

DROP TABLE IF EXISTS map_user;
CREATE TABLE map_user (
    State             TEXT    NOT NULL,
    Year              INTEGER NOT NULL,
    Quarter           INTEGER NOT NULL,
    District          TEXT    NOT NULL,
    Registered_Users  INTEGER
);

DROP TABLE IF EXISTS top_transaction;
CREATE TABLE top_transaction (
    State               TEXT    NOT NULL,
    Year                INTEGER NOT NULL,
    Quarter             INTEGER NOT NULL,
    District            TEXT    NOT NULL,
    Transaction_Count   INTEGER,
    Transaction_Amount  REAL
);

DROP TABLE IF EXISTS top_user;
CREATE TABLE top_user (
    State             TEXT    NOT NULL,
    Year              INTEGER NOT NULL,
    Quarter           INTEGER NOT NULL,
    District          TEXT    NOT NULL,
    Registered_Users  INTEGER
);

-- ---------- KPI QUERIES ----------
-- Each query below has its own title line, so load_to_sql.py
-- can run and print them one by one.

-- QUERY: Overall KPIs (total count, total value in lakh crore, average transaction value)
SELECT
    SUM(Transaction_Count)                              AS Total_Transactions,
    ROUND(SUM(Transaction_Amount) / 1e12, 2)            AS Total_Value_Lakh_Crore,
    ROUND(SUM(Transaction_Amount) / SUM(Transaction_Count), 0) AS Avg_Transaction_Value_Rs
FROM aggregated_transaction;

-- QUERY: Yearly transaction value with YoY growth %
WITH yearly AS (
    SELECT Year, SUM(Transaction_Amount) AS Amount
    FROM aggregated_transaction
    GROUP BY Year
)
SELECT
    Year,
    ROUND(Amount / 1e7, 0) AS Value_Crore,
    ROUND(100.0 * (Amount - LAG(Amount) OVER (ORDER BY Year))
                / LAG(Amount) OVER (ORDER BY Year), 1) AS YoY_Growth_Pct
FROM yearly
ORDER BY Year;

-- QUERY: Top 10 states by transaction value
SELECT State,
       ROUND(SUM(Transaction_Amount) / 1e7, 0) AS Value_Crore
FROM aggregated_transaction
GROUP BY State
ORDER BY SUM(Transaction_Amount) DESC
LIMIT 10;

-- QUERY: Transaction type split (% of value)
SELECT Transaction_Type,
       ROUND(100.0 * SUM(Transaction_Amount)
             / (SELECT SUM(Transaction_Amount) FROM aggregated_transaction), 1) AS Share_Pct
FROM aggregated_transaction
GROUP BY Transaction_Type
ORDER BY Share_Pct DESC;

-- QUERY: Top 10 districts by transaction value (district names kept with state)
SELECT District, State,
       ROUND(SUM(Transaction_Amount) / 1e7, 0) AS Value_Crore
FROM map_transaction
GROUP BY State, District
ORDER BY SUM(Transaction_Amount) DESC
LIMIT 10;

-- QUERY: Registered users in the latest quarter (cumulative, so NOT summed across quarters)
SELECT Year, Quarter, SUM(Registered_Users) AS Registered_Users
FROM aggregated_user
WHERE Year * 10 + Quarter = (SELECT MAX(Year * 10 + Quarter) FROM aggregated_user)
GROUP BY Year, Quarter;
