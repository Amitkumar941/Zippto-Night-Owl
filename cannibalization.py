import duckdb
import pandas as pd
from scipy import stats

con = duckdb.connect("zippto.duckdb")

# 1. Calculate day and night orders per user

users = con.execute("""
    SELECT
        e.customer_id,
        e.experiment_group,

        COUNT(o.order_id) FILTER (
            WHERE o.hour_band = 'Day'
        ) AS day_orders,

        COUNT(o.order_id) FILTER (
            WHERE o.hour_band = 'Night'
        ) AS night_orders,

        COUNT(o.order_id) AS total_orders,

        COALESCE(
            SUM(o.margin_before_store_cost), 0
        ) AS total_contribution

    FROM experiment_assignment e

    LEFT JOIN order_economics o
        ON e.customer_id = o.customer_id
        AND o.created_at_ist >=
            CAST(e.assigned_at AS TIMESTAMP)

    GROUP BY
        e.customer_id,
        e.experiment_group
""").df()


# 2. Separate experiment groups

control = users[
    users["experiment_group"] == "control"
]

treatment = users[
    users["experiment_group"] == "free_delivery"
]


# 3. Compare metrics and statistical significance

results = []

metrics = [
    "day_orders",
    "night_orders",
    "total_orders",
    "total_contribution"
]

for metric in metrics:

    control_mean = control[metric].mean()

    treatment_mean = treatment[metric].mean()

    difference = treatment_mean - control_mean

    lift = (
        difference / control_mean * 100
        if control_mean != 0 else float("nan")
    )

    test = stats.ttest_ind(
        treatment[metric],
        control[metric],
        equal_var=False
    )

    ci = test.confidence_interval(
        confidence_level=0.95
    )

    results.append({
        "metric": metric,
        "control_mean": control_mean,
        "treatment_mean": treatment_mean,
        "difference": difference,
        "lift_pct": lift,
        "p_value": test.pvalue,
        "ci_lower": ci.low,
        "ci_upper": ci.high,
        "significant": test.pvalue < 0.05
    })


# 4. Display results

summary = pd.DataFrame(results)

print("\n===== CANNIBALIZATION ANALYSIS =====")

print(summary.round(6).to_string(index=False))


# 5. Estimate displaced daytime orders

day_difference = (
    treatment["day_orders"].mean()
    - control["day_orders"].mean()
)

night_difference = (
    treatment["night_orders"].mean()
    - control["night_orders"].mean()
)

total_difference = (
    treatment["total_orders"].mean()
    - control["total_orders"].mean()
)

print("\n===== INCREMENTAL ORDER IMPACT =====")

print("Incremental day orders:",
      round(day_difference * len(treatment), 2))

print("Incremental night orders:",
      round(night_difference * len(treatment), 2))

print("Net incremental orders:",
      round(total_difference * len(treatment), 2))

if night_difference > 0:

    cannibalization_rate = (
        max(0, -day_difference)
        / night_difference
    ) * 100

    print("Estimated cannibalization rate:",
          round(cannibalization_rate, 2), "%")


# 6. Save results

summary.to_csv(
    "reports/cannibalization_results.csv",
    index=False
)

con.close()

print("\nCannibalization analysis completed!")