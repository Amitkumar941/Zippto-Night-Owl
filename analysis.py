import duckdb
import json

con = duckdb.connect("zippto.duckdb")

# Load datasets into DuckDB
tables = {
    "orders": "cleaned_orders",
    "stores": "stores",
    "riders": "riders",
    "rider_costs": "cost_rider_by_hour",
    "experiment_assignment": "experiment_assignment"
}

for table, filename in tables.items():

    con.execute(f"""
        CREATE OR REPLACE TABLE {table} AS
        SELECT *
        FROM read_csv_auto('data/{filename}.csv')
    """)

# Load cost configuration
with open("data/cost_sheet.json", "r") as file:
    costs = json.load(file)

con.execute("""
    CREATE OR REPLACE TABLE cost_config (
        gross_margin DOUBLE,
        packaging_cost DOUBLE,
        night_store_cost DOUBLE
    )
""")

con.execute(
    "INSERT INTO cost_config VALUES (?, ?, ?)",
    [
        costs["gross_margin_on_goods"],
        costs["packaging_cost_per_order"],
        costs["night_store_cost_per_store_per_night_inr"]
    ]
)
# Build unit economics view
with open("sql/unit_economics.sql", "r") as file:
    con.execute(file.read())

# Validate unit economics
print("\n===== UNIT ECONOMICS VALIDATION =====")

print(con.execute("""
    SELECT
        COUNT(*) AS total_orders,
        COUNT(*) - COUNT(DISTINCT order_id)
            AS duplicate_orders,
        COUNT(*) FILTER (WHERE rider_cost IS NULL)
            AS missing_rider_cost,
        COUNT(*) FILTER (WHERE night_enabled IS NULL)
            AS missing_store_match,
        COUNT(*) FILTER (
            WHERE hour_band = 'Night'
            AND night_enabled = FALSE
        ) AS night_orders_at_disabled_stores
    FROM order_economics
""").df().to_string(index=False))

print("\nNight-enabled stores by city:")

print(con.execute("""
    SELECT
        city,
        COUNT(*) AS total_stores,
        COUNT(*) FILTER (WHERE night_enabled)
            AS night_enabled_stores
    FROM stores
    GROUP BY city
    ORDER BY city
""").df().to_string(index=False))

print("\nPost-launch date range:")

print(con.execute("""
    SELECT
        MIN(date) AS first_date,
        MAX(date) AS last_date,
        COUNT(DISTINCT date) AS total_days
    FROM order_economics
""").df().to_string(index=False))

print("\nOrder economics by hour band:")

print(con.execute("""
    SELECT
        hour_band,
        COUNT(*) AS total_orders,
        ROUND(SUM(net_revenue), 2) AS net_revenue,
        ROUND(SUM(rider_cost), 2) AS rider_cost,
        ROUND(SUM(packaging_cost), 2) AS packaging_cost,
        ROUND(SUM(margin_before_store_cost), 2)
            AS margin_before_store_cost
    FROM order_economics
    GROUP BY hour_band
""").df().to_string(index=False))

# Execute business questions
with open("sql/business_questions.sql", "r") as file:
    queries = file.read().split(";")

for i, query in enumerate(queries, start=1):

    if query.strip():
        print(f"\nQuestion {i}:")
        print(con.execute(query).df().to_string(index=False))

con.close()