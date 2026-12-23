"""Run locally after the analysis scripts. Export aggregates only."""
from pathlib import Path
from itertools import product
import pandas as pd

REPORTS = Path("reports")


def build(orders, nights, assignments):
    orders["date"] = pd.to_datetime(orders["date"])
    nights["night_date"] = pd.to_datetime(nights["night_date"])
    nights["week"] = nights["night_date"].map(
        orders.drop_duplicates("date").set_index("date")["week"]
    )
    assert nights["week"].notna().all(), "Missing calendar dates"
    orders["group"] = orders["experiment_group"].fillna("unassigned")

    output = {name: [] for name in ["kpis", "weekly", "hourly", "city", "store", "band"]}
    cities = ["All"] + sorted(orders["city"].unique().tolist())
    weeks = ["All"] + sorted(orders["week"].unique().tolist())
    groups = ["All", "control", "free_delivery"]
    if (orders["group"] == "unassigned").any():
        groups.append("unassigned")

    def add(name, frame, key):
        if not frame.empty:
            output[name].append(frame.assign(filter_key=key))

    def summary(df, by, fixed):
        # Outer join preserves store-nights with zero orders.
        totals = df.groupby(by, as_index=False).agg(
            orders=("order_id", "count"), gross_gmv=("gmv", "sum"),
            net_gmv=("net_gmv", "sum"), base_margin=("margin_before_store_cost", "sum"),
            net_revenue=("net_revenue", "sum"), rider_cost=("rider_cost", "sum"),
            packaging_cost=("packaging_cost", "sum")
        )
        costs = fixed.groupby(by, as_index=False)["store_cost"].sum()
        result = totals.merge(costs, on=by, how="outer").fillna(0)
        result["contribution"] = result["base_margin"] - result["store_cost"]
        result["margin_per_order"] = result["contribution"] / result["orders"].replace(0, float("nan"))
        return result

    for group in groups:
        g = orders if group == "All" else orders[orders["group"] == group]
        fixed = nights.copy()

        if group != "All":
            counts = g[g["hour_band"] == "Night"].groupby(
                ["store_id", "date"]
            ).size().rename("selected_orders").reset_index()
            fixed = fixed.merge(
                counts, left_on=["store_id", "night_date"],
                right_on=["store_id", "date"], how="left"
            )
            share = (assignments["experiment_group"] == group).mean()
            weight = (fixed["selected_orders"].fillna(0) /
                      fixed["night_orders"].replace(0, float("nan"))).fillna(share)
            fixed["store_cost"] *= weight

        for city, band, week in product(cities, ["All", "Day", "Night"], weeks):
            key = f"{city}|{band}|{week}|{group}"
            df, costs = g, fixed
            if city != "All":
                df, costs = df[df.city == city], costs[costs.city == city]
            if week != "All":
                df, costs = df[df.week == week], costs[costs.week == week]
            if band != "All":
                df = df[df.hour_band == band]
            if band == "Day":
                costs = costs.iloc[:0]

            n = len(df)
            store_cost = costs["store_cost"].sum()
            contribution = df["margin_before_store_cost"].sum() - store_cost
            repeat = df.groupby("customer_id").size()
            add("kpis", pd.DataFrame([{
                "city_filter": city, "band_filter": band, "week_filter": week,
                "group_filter": group, "orders": n, "gmv": df.gmv.sum(),
                "net_gmv": df.net_gmv.sum(), "aov": df.gmv.mean(),
                "on_time_pct": 100 * df.on_time.mean(),
                "repeat_pct": 100 * (repeat >= 2).mean(),
                "contribution": contribution,
                "margin_per_order": contribution / n if n else float("nan"),
                "night_orders": (df.hour_band == "Night").sum(),
                "store_cost": store_cost
            }]), key)

            add("weekly", df.groupby(["week", "hour_band"]).size()
                .reset_index(name="orders"), key)
            add("hourly", df.groupby(["city", "hour"]).size()
                .reset_index(name="orders"), key)
            add("city", summary(df, ["city"], costs), key)
            add("store", summary(df, ["city", "store_id"], costs), key)
            band_costs = costs.assign(hour_band="Night")
            add("band", summary(df, ["hour_band"], band_costs), key)

    REPORTS.mkdir(exist_ok=True)
    for name, frames in output.items():
        pd.concat(frames, ignore_index=True).round(6).to_csv(
            REPORTS / f"dashboard_{name}.csv", index=False
        )

    # Check that the public export matches the known full-scope order count.
    full = pd.concat(output["kpis"]).set_index("filter_key").loc["All|All|All|All"]
    assert int(full["orders"]) == len(orders)
    assert abs(full["store_cost"] - nights["store_cost"].sum()) < 0.01
    print("Dashboard export:", int(full["orders"]), "orders")
    print("Night orders:", int(full["night_orders"]))
    print("Contribution:", round(full["contribution"], 2))


def build_report():
    parts = ["# Zippto Night Owl — Final Analysis Report", "**Prepared by Amit Kumar**",
             "Post-launch analysis: 28 September to 22 November 2026.",
             "Night = 00:00–04:00 IST. Q1, Q10 and Q11 use the full raw/cleaned dataset as specified.",
             "## Data quality", "Each cleaning operation is reproducible in clean_data.py.",
             "## Reproducible answer table",
             "The complete 12-question answer table, including the SQL for each answer, is also available as [business_answers.csv](business_answers.csv)."]

    answers = pd.read_csv(REPORTS / "business_answers.csv")
    for _, row in answers.iterrows():
        parts.extend([f"### Q{row['Question']}", "```text\n" + row["Answer"] + "\n```",
                      "```sql\n" + row["SQL Query"] + "\n```"])

    tables = [
        ("Data quality audit", "data_quality_audit.csv"),
        ("City and hour-band economics", "city_unit_economics.csv"),
        ("Experiment statistics", "experiment_results.csv"),
        ("Experiment financial impact", "experiment_financials.csv"),
        ("Weekly novelty effect", "novelty_effect.csv"),
        ("Daytime cannibalization", "cannibalization_results.csv"),
        ("Customer behaviour (descriptive, not causal)", "customer_behaviour.csv"),
        ("Four-week demand forecast", "demand_forecast.csv")
    ]
    for title, filename in tables:
        frame = pd.read_csv(REPORTS / filename)
        parts.extend([f"## {title}", f"[Download supporting table]({filename})",
                      "```text\n" + frame.round(6).to_string(index=False) + "\n```"])
    parts.extend([
        "## Method and limitations",
        "Contribution uses the supplied 22% margin formula, rider and packaging costs, and every enabled store-night including zero-order nights. For dashboard experiment filters, shared costs are allocated by store-night order share, or assigned-user share on zero-order nights. The A/B comparison is intention-to-treat, with a Welch test and confidence interval. Weekly treatment effects declined significantly; novelty is a possible explanation, not uniquely proven. The forecast uses a four-week moving average with two holdout weeks and WAPE 2.81%.",
        (REPORTS / "cfo_memo.md").read_text(encoding="utf-8"),
        (REPORTS / "ai_judgment.md").read_text(encoding="utf-8")
    ])
    (REPORTS / "final_report.md").write_text("\n\n".join(parts), encoding="utf-8")
    print("Final public report created: reports/final_report.md")


if __name__ == "__main__":
    import duckdb
    with duckdb.connect("zippto.duckdb", read_only=True) as con:
        orders = con.execute("""
            SELECT o.*, e.experiment_group
            FROM order_economics o LEFT JOIN experiment_assignment e
            ON o.customer_id = e.customer_id
        """).df()
        nights = con.execute("SELECT * FROM store_night_economics").df()
        assignments = con.execute("SELECT experiment_group FROM experiment_assignment").df()
    build(orders, nights, assignments)
    build_report()
    print("All deployment-ready aggregate reports saved.")
