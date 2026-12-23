-- Calculate order-level unit economics

CREATE OR REPLACE VIEW order_economics AS

SELECT
    o.*,

    ROUND(
        c.gross_margin * (o.gmv - o.discount)
        + o.delivery_fee, 2
    ) AS net_revenue,

    r.rider_cost_per_order AS rider_cost,

    c.packaging_cost,

    s.night_enabled,

    ROUND(
        c.gross_margin * (o.gmv - o.discount)
        + o.delivery_fee
        - r.rider_cost_per_order
        - c.packaging_cost, 2
    ) AS margin_before_store_cost

FROM orders o

LEFT JOIN rider_costs r
    ON o.hour = r.hour

LEFT JOIN stores s
    ON o.store_id = s.store_id

CROSS JOIN cost_config c

WHERE o.since_launch = TRUE;

-- Create a calendar for every post-launch night

CREATE OR REPLACE VIEW night_calendar AS

SELECT CAST(night_date AS DATE) AS night_date

FROM generate_series(
    DATE '2026-09-28',
    DATE '2026-11-22',
    INTERVAL '1 day'
) AS t(night_date);


-- Calculate operating cost for every store-night

CREATE OR REPLACE VIEW store_night_economics AS

SELECT
    s.store_id,
    s.city,
    n.night_date,

    COUNT(o.order_id) AS night_orders,

    COALESCE(SUM(o.net_revenue), 0)
        AS net_revenue,

    COALESCE(SUM(o.margin_before_store_cost), 0)
        AS margin_before_store_cost,

    c.night_store_cost AS store_cost,

    COALESCE(SUM(o.margin_before_store_cost), 0)
        - c.night_store_cost AS contribution_margin

FROM stores s

CROSS JOIN night_calendar n

CROSS JOIN cost_config c

LEFT JOIN order_economics o
    ON s.store_id = o.store_id
    AND n.night_date = o.date
    AND o.hour_band = 'Night'

WHERE s.night_enabled = TRUE

GROUP BY
    s.store_id,
    s.city,
    n.night_date,
    c.night_store_cost;