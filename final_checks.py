import duckdb
import pandas as pd

con = duckdb.connect("zippto.duckdb")

# City-wise day and night economics
economics = con.execute("""
    WITH base AS (
        SELECT
            city,
            hour_band,
            COUNT(*) AS orders,
            SUM(gmv) AS gross_gmv,
            SUM(discount) AS discounts,
            SUM(net_revenue) AS net_revenue,
            SUM(rider_cost) AS rider_cost,
            SUM(packaging_cost) AS packaging_cost,
            SUM(margin_before_store_cost) AS base_margin
        FROM order_economics
        GROUP BY city, hour_band
    ),
    costs AS (
        SELECT city, SUM(store_cost) AS night_cost
        FROM store_night_economics
        GROUP BY city
    ),
    summary AS (
        SELECT base.*,
            CASE WHEN hour_band = 'Night'
                THEN night_cost ELSE 0
            END AS store_cost
        FROM base
        JOIN costs USING (city)
    )
    SELECT *,
        base_margin - store_cost AS contribution,
        (base_margin - store_cost) / orders AS margin_per_order
    FROM summary
    ORDER BY city, hour_band
""").df()

print("\nCity-wise Unit Economics:")
print(economics.round(2).to_string(index=False))

economics.to_csv("reports/city_unit_economics.csv", index=False)


# Do night customers order more during the day?
customers = con.execute("""
    WITH activity AS (
        SELECT customer_id,
            COUNT(*) FILTER (WHERE hour_band = 'Day') AS day_orders,
            COUNT(*) FILTER (WHERE hour_band = 'Night') AS night_orders
        FROM order_economics
        GROUP BY customer_id
    )
    SELECT
        CASE WHEN night_orders > 0
            THEN 'Night users' ELSE 'Day-only users'
        END AS customer_type,
        COUNT(*) AS customers,
        AVG(day_orders) AS avg_day_orders
    FROM activity
    GROUP BY customer_type
""").df()

print("\nCustomer Behaviour:")
print(customers.round(2).to_string(index=False))

customers.to_csv("reports/customer_behaviour.csv", index=False)


# Generate answer table with SQL queries
with open("sql/business_questions.sql", encoding="utf-8") as file:
    queries = file.read().split(";")

answers = []

for sql in queries:
    if sql.strip():
        result = con.execute(sql).df()

        answers.append({
            "Question": len(answers) + 1,
            "Answer": result.to_string(index=False),
            "SQL Query": sql.strip()
        })

pd.DataFrame(answers).to_csv(
    "reports/business_answers.csv", index=False
)

con.close()

print("\nFinal analytical reports created!")