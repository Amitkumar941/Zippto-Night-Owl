-- Q1: Total delivered orders after cleaning

SELECT COUNT(*) AS total_delivered_orders
FROM orders;


-- Q2: Net GMV by city since launch, ranked

SELECT
    city,
    ROUND(SUM(net_gmv), 2) AS total_net_gmv,
    RANK() OVER (
        ORDER BY SUM(net_gmv) DESC
    ) AS city_rank
FROM orders
WHERE since_launch = TRUE
GROUP BY city
ORDER BY city_rank;

-- Q3: Percentage of orders placed at night

SELECT
    COUNT(*) AS total_orders,
    COUNT(CASE WHEN hour_band = 'Night' THEN 1 END)
        AS night_orders,
    ROUND(
        100.0 * COUNT(
            CASE WHEN hour_band = 'Night' THEN 1 END
        ) / COUNT(*), 2
    ) AS night_order_share_pct
FROM orders
WHERE since_launch = TRUE;

-- Q4: Average order value by day and night

SELECT
    hour_band,
    COUNT(*) AS total_orders,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(AVG(gmv), 2) AS average_order_value
FROM orders
WHERE since_launch = TRUE
GROUP BY hour_band
ORDER BY hour_band;

-- Q5: On-time delivery percentage by day and night

SELECT
    hour_band,
    COUNT(*) AS total_orders,
    COUNT(CASE WHEN on_time = TRUE THEN 1 END)
        AS on_time_orders,
    ROUND(
        100.0 * COUNT(
            CASE WHEN on_time = TRUE THEN 1 END
        ) / COUNT(*), 2
    ) AS on_time_delivery_pct
FROM orders
WHERE since_launch = TRUE
GROUP BY hour_band
ORDER BY hour_band;

-- Q6: Contribution margin per order

WITH summary AS (
    SELECT
        hour_band,
        COUNT(*) AS total_orders,
        SUM(margin_before_store_cost) AS base_margin
    FROM order_economics
    GROUP BY hour_band
),

costs AS (
    SELECT SUM(store_cost) AS night_cost
    FROM store_night_economics
)

SELECT
    hour_band,
    total_orders,
    ROUND(base_margin, 2) AS base_margin,
    CASE WHEN hour_band = 'Night'
        THEN night_cost ELSE 0
    END AS store_cost,
    ROUND(
        base_margin - CASE WHEN hour_band = 'Night'
            THEN night_cost ELSE 0 END, 2
    ) AS total_contribution_margin,
    ROUND(
        (base_margin - CASE WHEN hour_band = 'Night'
            THEN night_cost ELSE 0 END)
        / total_orders, 2
    ) AS contribution_margin_per_order
FROM summary
CROSS JOIN costs
ORDER BY hour_band;


-- Q7: Worst-performing city by night margin

SELECT
    city,
    SUM(night_orders) AS total_night_orders,
    ROUND(SUM(store_cost), 2) AS total_store_cost,
    ROUND(SUM(contribution_margin), 2)
        AS total_contribution_margin,
    ROUND(
        SUM(contribution_margin)
        / NULLIF(SUM(night_orders), 0), 2
    ) AS contribution_margin_per_order
FROM store_night_economics
GROUP BY city
ORDER BY contribution_margin_per_order ASC;

-- Q8: Night customer repeat rate

WITH customer_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM orders
    WHERE since_launch = TRUE
        AND hour_band = 'Night'
    GROUP BY customer_id
)

SELECT
    COUNT(*) AS total_night_customers,

    COUNT(*) FILTER (
        WHERE night_orders >= 2
    ) AS repeat_customers,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE night_orders >= 2
        ) / COUNT(*), 2
    ) AS repeat_rate_pct

FROM customer_orders;

-- Q9: Refund percentage by day and night

SELECT
    hour_band,

    ROUND(SUM(gmv), 2) AS gross_gmv,

    ROUND(SUM(refund_amount), 2)
        AS total_refunds,

    ROUND(
        100.0 * SUM(refund_amount)
        / NULLIF(SUM(gmv), 0), 2
    ) AS refund_gmv_pct

FROM orders

WHERE since_launch = TRUE

GROUP BY hour_band

ORDER BY hour_band;

-- Q10: Total duplicates removed during cleaning

SELECT
    CAST(Value AS BIGINT) AS total_duplicates_removed

FROM read_csv_auto(
    'reports/data_quality_audit.csv'
)

WHERE Metric = 'Total duplicates removed';

-- Q11: Raw rows containing UTC timestamps

SELECT
    COUNT(*) AS raw_utc_rows

FROM read_csv_auto(
    'data/orders.csv',
    all_varchar = TRUE
)

WHERE created_at LIKE '%Z';

-- Q12: Night orders per assigned user

WITH user_orders AS (

    SELECT
        e.customer_id,
        e.experiment_group,
        COUNT(o.order_id) AS night_orders

    FROM experiment_assignment e

    LEFT JOIN orders o
        ON e.customer_id = o.customer_id
        AND o.hour_band = 'Night'
        AND o.since_launch = TRUE
        AND o.created_at_ist >= CAST(e.assigned_at AS TIMESTAMP)

    GROUP BY
        e.customer_id,
        e.experiment_group
),

group_summary AS (

    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(night_orders) AS total_night_orders,
        AVG(night_orders) AS orders_per_user

    FROM user_orders

    GROUP BY experiment_group
)

SELECT
    experiment_group,
    assigned_users,
    total_night_orders,

    ROUND(orders_per_user, 4)
        AS night_orders_per_user,

    ROUND(
        100.0 * (
            orders_per_user /
            NULLIF(
                MAX(
                    CASE
                        WHEN experiment_group = 'control'
                        THEN orders_per_user
                    END
                ) OVER (), 0
            ) - 1
        ), 2
    ) AS lift_vs_control_pct

FROM group_summary

ORDER BY experiment_group;