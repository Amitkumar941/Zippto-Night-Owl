import duckdb
import pandas as pd
from scipy import stats

con = duckdb.connect("zippto.duckdb")

# Weekly night orders for every assigned user
df = con.execute("""
    SELECT
        e.customer_id,
        e.experiment_group,
        w.week_start,
        COUNT(o.order_id) AS night_orders
    FROM experiment_assignment e

    CROSS JOIN generate_series(
        DATE '2026-09-28',
        DATE '2026-11-16',
        INTERVAL '7 days'
    ) AS w(week_start)

    LEFT JOIN orders o
        ON e.customer_id = o.customer_id
        AND o.hour_band = 'Night'
        AND o.since_launch = TRUE
        AND DATE_TRUNC('week', o.created_at_ist) = w.week_start

    GROUP BY 1, 2, 3
""").df()

con.close()

# Weekly experiment comparison
weekly = df.groupby(
    ["week_start", "experiment_group"]
)["night_orders"].mean().unstack()

weekly["lift_pct"] = (
    (weekly["free_delivery"] / weekly["control"] - 1) * 100
)

print("\nWeekly Experiment Results:")
print(weekly.round(4))

# Compare first four and last four weeks per user
users = df.pivot(
    index=["customer_id", "experiment_group"],
    columns="week_start",
    values="night_orders"
)

early = users.iloc[:, :4].mean(axis=1)
late = users.iloc[:, 4:].mean(axis=1)

change = late - early

groups = change.index.get_level_values("experiment_group")

control = change[groups == "control"]
treatment = change[groups == "free_delivery"]

result = stats.ttest_ind(treatment, control, equal_var=False)

print("\nChange in Treatment Effect:",
      round(treatment.mean() - control.mean(), 4))

print("Novelty Effect P-value:", result.pvalue)

weekly.to_csv("reports/novelty_effect.csv")