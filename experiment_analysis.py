import duckdb
import numpy as np
import pandas as pd
from scipy import stats
from pathlib import Path

con = duckdb.connect("zippto.duckdb")

# 1. Validate experiment assignments

validation = con.execute("""
    SELECT
        COUNT(*) AS total_assignments,
        COUNT(DISTINCT customer_id) AS unique_users,
        COUNT(DISTINCT experiment_group) AS total_groups
    FROM experiment_assignment
""").df()

print("\n===== ASSIGNMENT VALIDATION =====")
print(validation.to_string(index=False))

assert validation["total_assignments"].iloc[0] == \
       validation["unique_users"].iloc[0], \
       "Duplicate experiment assignments found!"


# 2. Calculate night orders for every assigned user

users = con.execute("""
    SELECT
        e.customer_id,
        e.experiment_group,
        COUNT(o.order_id) AS night_orders

    FROM experiment_assignment e

    LEFT JOIN orders o
        ON e.customer_id = o.customer_id
        AND o.hour_band = 'Night'
        AND o.since_launch = TRUE
        AND o.created_at_ist >=
            CAST(e.assigned_at AS TIMESTAMP)

    GROUP BY
        e.customer_id,
        e.experiment_group
""").df()


# 3. Separate experiment groups

control = users.loc[
    users["experiment_group"] == "control",
    "night_orders"
].to_numpy()

treatment = users.loc[
    users["experiment_group"] == "free_delivery",
    "night_orders"
].to_numpy()

assert len(control) + len(treatment) == len(users)


# 4. Calculate descriptive statistics

control_mean = control.mean()
treatment_mean = treatment.mean()

difference = treatment_mean - control_mean

lift = (difference / control_mean) * 100

print("\n===== EXPERIMENT SUMMARY =====")

print("Control users:", len(control))
print("Treatment users:", len(treatment))

print("Control mean:", round(control_mean, 4))
print("Treatment mean:", round(treatment_mean, 4))

print("Absolute difference:", round(difference, 4))
print("Relative lift (%):", round(lift, 2))

print("Control zero-order users:", (control == 0).sum())
print("Treatment zero-order users:", (treatment == 0).sum())


# 5. Welch's independent t-test

result = stats.ttest_ind(
    treatment,
    control,
    equal_var=False
)

print("\n===== HYPOTHESIS TEST =====")

print("T-statistic:", round(result.statistic, 4))
print("P-value:", f"{result.pvalue:.6e}")

significant = result.pvalue < 0.05

print("Statistically significant:", significant)


# 6. Calculate 95% confidence interval

ci = result.confidence_interval(
    confidence_level=0.95
)

print("\n===== CONFIDENCE INTERVAL =====")

print("Lower bound:", round(ci.low, 4))
print("Upper bound:", round(ci.high, 4))


# 7. Incremental orders estimate

incremental_orders = difference * len(treatment)

print("\n===== BUSINESS IMPACT =====")

print(
    "Estimated incremental night orders:",
    round(incremental_orders, 2)
)


# 8. Save experiment results

summary = pd.DataFrame([{
    "control_users": len(control),
    "treatment_users": len(treatment),
    "control_mean": control_mean,
    "treatment_mean": treatment_mean,
    "absolute_difference": difference,
    "relative_lift_pct": lift,
    "t_statistic": result.statistic,
    "p_value": result.pvalue,
    "ci_lower": ci.low,
    "ci_upper": ci.high,
    "statistically_significant": significant,
    "estimated_incremental_orders": incremental_orders
}])

Path("reports").mkdir(exist_ok=True)

summary.to_csv(
    "reports/experiment_results.csv",
    index=False
)

users.to_csv(
    "reports/experiment_user_metrics.csv",
    index=False
)



# 9. Check experiment assignment balance

balance_test = stats.chisquare(
    [len(control), len(treatment)]
)

print("\n===== EXPERIMENT BALANCE =====")

print("Sample ratio mismatch p-value:",
      round(balance_test.pvalue, 6))


# 10. Calculate financial impact

financial = con.execute("""
    WITH user_financials AS (

        SELECT
            e.customer_id,
            e.experiment_group,

            COUNT(o.order_id) AS night_orders,

            COALESCE(SUM(o.gmv), 0)
                AS gross_gmv,

            COALESCE(SUM(o.discount), 0)
                AS total_discount,

            COALESCE(SUM(o.delivery_fee), 0)
                AS delivery_fee,

            COALESCE(SUM(o.net_revenue), 0)
                AS net_revenue,

            COALESCE(
                SUM(o.margin_before_store_cost), 0
            ) AS contribution_margin

        FROM experiment_assignment e

        LEFT JOIN order_economics o
            ON e.customer_id = o.customer_id
            AND o.hour_band = 'Night'
            AND o.created_at_ist >=
                CAST(e.assigned_at AS TIMESTAMP)

        GROUP BY
            e.customer_id,
            e.experiment_group
    )

    SELECT
        experiment_group,

        COUNT(*) AS assigned_users,

        SUM(night_orders) AS night_orders,

        SUM(gross_gmv) AS gross_gmv,

        SUM(total_discount) AS total_discount,

        SUM(delivery_fee) AS delivery_fee,

        SUM(net_revenue) AS net_revenue,

        SUM(contribution_margin)
            AS total_contribution,

        AVG(contribution_margin)
            AS contribution_per_user,

        SUM(contribution_margin)
            / NULLIF(SUM(night_orders), 0)
            AS contribution_per_order

    FROM user_financials

    GROUP BY experiment_group

    ORDER BY experiment_group
""").df()

print("\n===== EXPERIMENT FINANCIAL IMPACT =====")

print(financial.round(4).to_string(index=False))


# 11. Estimate incremental contribution

control_fin = financial.loc[
    financial["experiment_group"] == "control"
].iloc[0]

treatment_fin = financial.loc[
    financial["experiment_group"] == "free_delivery"
].iloc[0]

margin_difference = (
    treatment_fin["contribution_per_user"]
    - control_fin["contribution_per_user"]
)

incremental_contribution = (
    margin_difference * len(treatment)
)

print("\n===== INCREMENTAL FINANCIAL IMPACT =====")

print("Contribution difference per user:",
      round(margin_difference, 4))

print("Estimated incremental contribution:",
      round(incremental_contribution, 2))

financial.to_csv(
    "reports/experiment_financials.csv",
    index=False
)
con.close()
print("\nExperiment analysis completed successfully!")