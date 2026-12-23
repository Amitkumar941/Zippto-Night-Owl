# Zippto Night Owl — Final Analysis Report

**Prepared by Amit Kumar**

Post-launch analysis: 28 September to 22 November 2026.

Night = 00:00–04:00 IST. Q1, Q10 and Q11 use the full raw/cleaned dataset as specified.

## Data quality

Each cleaning operation is reproducible in clean_data.py.

## Reproducible answer table

The complete 12-question answer table, including the SQL for each answer, is also available as [business_answers.csv](business_answers.csv).

### Q1

```text
 total_delivered_orders
                 316981
```

```sql
-- Q1: Total delivered orders after cleaning

SELECT COUNT(*) AS total_delivered_orders
FROM orders
```

### Q2

```text
     city  total_net_gmv  city_rank
Bengaluru    32123771.74          1
   Mumbai    29164027.49          2
 Gurugram    17017372.66          3
Hyderabad    16815852.52          4
```

```sql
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
ORDER BY city_rank
```

### Q3

```text
 total_orders  night_orders  night_order_share_pct
       173726         29343                  16.89
```

```sql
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
WHERE since_launch = TRUE
```

### Q4

```text
hour_band  total_orders   gross_gmv  average_order_value
      Day        144383 83063651.18               575.30
    Night         29343 13940154.26               475.08
```

```sql
-- Q4: Average order value by day and night

SELECT
    hour_band,
    COUNT(*) AS total_orders,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(AVG(gmv), 2) AS average_order_value
FROM orders
WHERE since_launch = TRUE
GROUP BY hour_band
ORDER BY hour_band
```

### Q5

```text
hour_band  total_orders  on_time_orders  on_time_delivery_pct
      Day        144383           96136                 66.58
    Night         29343           23566                 80.31
```

```sql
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
ORDER BY hour_band
```

### Q6

```text
hour_band  total_orders  base_margin  store_cost  total_contribution_margin  contribution_margin_per_order
      Day        144383  14030314.88         0.0                14030314.88                          97.17
    Night         29343   1429286.72   2060800.0                 -631513.28                         -21.52
```

```sql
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
ORDER BY hour_band
```

### Q7

```text
     city  total_night_orders  total_store_cost  total_contribution_margin  contribution_margin_per_order
Hyderabad              5061.0          515200.0                 -263895.87                         -52.14
 Gurugram              5239.0          515200.0                 -265379.91                         -50.65
   Mumbai              8973.0          515200.0                  -84421.73                          -9.41
Bengaluru             10070.0          515200.0                  -17815.77                          -1.77
```

```sql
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
ORDER BY contribution_margin_per_order ASC
```

### Q8

```text
 total_night_customers  repeat_customers  repeat_rate_pct
                  8968              7687            85.72
```

```sql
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

FROM customer_orders
```

### Q9

```text
hour_band   gross_gmv  total_refunds  refund_gmv_pct
      Day 83063651.18     1503782.75            1.81
    Night 13940154.26      378998.28            2.72
```

```sql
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

ORDER BY hour_band
```

### Q10

```text
 total_duplicates_removed
                     3691
```

```sql
-- Q10: Total duplicates removed during cleaning

SELECT
    CAST(Value AS BIGINT) AS total_duplicates_removed

FROM read_csv_auto(
    'reports/data_quality_audit.csv'
)

WHERE Metric = 'Total duplicates removed'
```

### Q11

```text
 raw_utc_rows
       102224
```

```sql
-- Q11: Raw rows containing UTC timestamps

SELECT
    COUNT(*) AS raw_utc_rows

FROM read_csv_auto(
    'data/orders.csv',
    all_varchar = TRUE
)

WHERE created_at LIKE '%Z'
```

### Q12

```text
experiment_group  assigned_users  total_night_orders  night_orders_per_user  lift_vs_control_pct
         control           20902             13589.0                 0.6501                 0.00
   free_delivery           21098             15754.0                 0.7467                14.85
```

```sql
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

ORDER BY experiment_group
```

## Data quality audit

[Download supporting table](data_quality_audit.csv)

```text
                           Metric        Value
                Original raw rows    340249.00
         Exact duplicates removed      1133.00
   Rows after exact deduplication    339116.00
                    Raw test rows       917.00
                Test rows removed       911.00
          Rows after test removal    338205.00
       City names before cleaning        13.00
             City names corrected    102007.00
        City names after cleaning         4.00
                     Raw UTC rows    102224.00
               UTC rows converted    101790.00
       Logical duplicates removed      2558.00
         Total duplicates removed      3691.00
        Cleaned cancelled records      8661.00
           Cleaned refund records     10005.00
                Unmatched refunds         0.00
           Final delivered orders    316981.00
              Orders with refunds     10005.00
           Missing IST timestamps         0.00
         Missing delivery minutes         0.00
Remaining duplicate delivered IDs         0.00
                        Total GMV 179631206.20
                    Total refunds   3374553.45
                    Total net GMV 176256652.75
 Refund reconciliation difference         0.00
```

## City and hour-band economics

[Download supporting table](city_unit_economics.csv)

```text
     city hour_band  orders   gross_gmv  discounts  net_revenue  rider_cost  packaging_cost  base_margin  store_cost  contribution  margin_per_order
Bengaluru       Day   48679 27962302.45  569550.80   6756590.81   1694742.0        340753.0   4721095.81         0.0    4721095.81         96.984240
Bengaluru     Night   10070  4806626.25  108174.99   1151934.23    584060.0         70490.0    497384.23    515200.0     -17815.77         -1.769193
 Gurugram       Day   25770 14882048.36  306093.25   3593260.04    897068.0        180390.0   2515802.03         0.0    2515802.03         97.625224
 Gurugram     Night    5239  2469618.56   57209.25    590355.09    303862.0         36673.0    249820.09    515200.0    -265379.91        -50.654688
Hyderabad       Day   25581 14712791.02  301868.26   3554117.63    890202.0        179067.0   2484848.63         0.0    2484848.63         97.136493
Hyderabad     Night    5061  2420228.80   56052.32    580269.13    293538.0         35427.0    251304.13    515200.0    -263895.87        -52.143029
   Mumbai       Day   44353 25506509.35  515594.51   6163297.41   1544258.0        310471.0   4308568.41         0.0    4308568.41         97.142660
   Mumbai     Night    8973  4243680.65   96642.38   1014023.27    520434.0         62811.0    430778.27    515200.0     -84421.73         -9.408417
```

## Experiment statistics

[Download supporting table](experiment_results.csv)

```text
 control_users  treatment_users  control_mean  treatment_mean  absolute_difference  relative_lift_pct  t_statistic  p_value  ci_lower  ci_upper  statistically_significant  estimated_incremental_orders
         20902            21098      0.650129        0.746706             0.096577          14.854998     6.391414      0.0   0.06696  0.126193                       True                   2037.574682
```

## Experiment financial impact

[Download supporting table](experiment_financials.csv)

```text
experiment_group  assigned_users  night_orders  gross_gmv  total_discount  delivery_fee  net_revenue  total_contribution  contribution_per_user  contribution_per_order
         control           20902       13589.0 6448561.05       149115.64      339725.0   1725603.16           842318.16              40.298448               61.985294
   free_delivery           21098       15754.0 7491593.21       168963.30           0.0   1610978.56           586968.56              27.821052               37.258383
```

## Weekly novelty effect

[Download supporting table](novelty_effect.csv)

```text
week_start  control  free_delivery  lift_pct
2026-09-28 0.079370       0.108399 36.573467
2026-10-05 0.078892       0.100341 27.188181
2026-10-12 0.085111       0.095364 12.046574
2026-10-19 0.079035       0.090435 14.423409
2026-10-26 0.080136       0.088302 10.190613
2026-11-02 0.081475       0.091667 12.509288
2026-11-09 0.081858       0.087970  7.466850
2026-11-16 0.084250       0.084226 -0.028864
```

## Daytime cannibalization

[Download supporting table](cannibalization_results.csv)

```text
            metric  control_mean  treatment_mean  difference  lift_pct  p_value   ci_lower  ci_upper  significant
        day_orders      3.421299        3.453929    0.032630  0.953728 0.275170  -0.025978  0.091237        False
      night_orders      0.650129        0.746706    0.096577 14.854998 0.000000   0.066960  0.126193         True
      total_orders      4.071429        4.200635    0.129207  3.173494 0.000115   0.063528  0.194885         True
total_contribution    371.835689      364.370653   -7.465036 -2.007617 0.020352 -13.772113 -1.157960         True
```

## Customer behaviour (descriptive, not causal)

[Download supporting table](customer_behaviour.csv)

```text
 customer_type  customers  avg_day_orders
Day-only users      28612        3.968300
   Night users       8968        3.439117
```

## Four-week demand forecast

[Download supporting table](demand_forecast.csv)

```text
week_start  Bengaluru  Gurugram  Hyderabad  Mumbai  Total
2026-11-23       1211       642        613    1104   3570
2026-11-30       1211       642        613    1104   3570
2026-12-07       1211       642        613    1104   3570
2026-12-14       1211       642        613    1104   3570
```

## Method and limitations

Contribution uses the supplied 22% margin formula, rider and packaging costs, and every enabled store-night including zero-order nights. For dashboard experiment filters, shared costs are allocated by store-night order share, or assigned-user share on zero-order nights. The A/B comparison is intention-to-treat, with a Welch test and confidence interval. Weekly treatment effects declined significantly; novelty is a possible explanation, not uniquely proven. The forecast uses a four-week moving average with two holdout weeks and WAPE 2.81%.

# CFO Memo — Zippto Night Owl

**Prepared by:** Amit Kumar  
**Analysis period:** 28 September – 22 November 2026

## Executive Recommendation

Continue night delivery selectively, but do not expand
unconditional free delivery under the current cost structure.

## Key Findings

- Night delivery represents 16.89% of post-launch orders.
- Night customer repeat rate is 85.72%.
- Night on-time delivery is 80.31%, compared with 66.58%
  during daytime.
- Night operations generated a contribution loss of ₹6.32 lakh.
- Contribution per order is ₹97.17 during the day and
  negative ₹21.52 at night.

## City-Level Decision

- Bengaluru (-₹1.77/order): Prioritize for profitability testing.
- Mumbai (-₹9.41/order): Optimize operating costs.
- Gurugram (-₹50.65/order): Review store and operating hours.
- Hyderabad (-₹52.14/order): Reassess night operations.

## Free Delivery Experiment

Free delivery increased night orders by 14.85%.
The effect was statistically significant (p = 1.66e-10).

However, contribution per assigned user decreased from
₹40.30 to ₹27.82, resulting in an estimated incremental
night contribution loss of ₹2.63 lakh.

No statistically significant evidence of daytime
cannibalization was found.

## Recommended Actions

1. Avoid unconditional free-delivery rollout.
2. Test minimum order values and partial delivery discounts.
3. Prioritize Bengaluru as a near-break-even market.
4. Review low-demand stores and unnecessary operating costs.
5. Monitor contribution per user, repeat usage and
   delivery performance before expansion.

## Demand Outlook

The four-week moving average forecasts approximately
3,570 night orders per week, with a historical validation
WAPE of 2.81%.

The forecast assumes stable demand and does not account
for holidays or future promotional changes.

## Business Risks

- The free-delivery lift declined from 36.57% in the first
  week to approximately zero in the final week.
- The decline in treatment effect was statistically significant,
  suggesting a possible novelty effect.
- The eight-week history limits long-term forecasting reliability.
- Expansion without sufficient demand could increase operating losses.

## Conclusion

Night delivery has demonstrated customer demand, but
sustainable profitability must take priority over order growth.

# AI Usage and Judgment Report

## 1. AI Tools Used

- ChatGPT: Code assistance, debugging, statistical guidance
  and business interpretation.
- OpenRouter API: Natural-language business question answering.

## 2. AI Suggestions and Human Validation

### Case 1: City Standardization

Initial AI suggestion:
Replace inconsistent city names using a dictionary.

Issue:
The initial cleaning produced six unique cities instead of four.

Correction:
Applied string trimming and lowercase normalization
before mapping city names.

Validated result:
102,007 city names corrected and four unique cities retained.

### Case 2: Duplicate Removal

Initial AI suggestion:
Remove 1,133 exact duplicate records.

Issue:
Logical duplicates remained because the same orders were
recorded through different source systems and timestamps.

Correction:
Converted timestamps to IST, verified business columns
and removed duplicate order IDs.

Validated result:
3,691 total duplicate records removed.

### Case 3: Refund Reconciliation

Initial approach:
Match refund records to delivered orders using order IDs.

Issue:
All 10,086 refund rows failed to match because refund IDs
contained an additional "-R" suffix.

Correction:
Normalized refund IDs and removed duplicate refund records.

Validated result:
10,005 unique refund records, zero unmatched refunds
and zero financial reconciliation difference.

### Case 4: Business Interpretation

The free-delivery experiment increased night orders
by 14.85%.

However, demand growth alone was insufficient to establish
financial success.

Further analysis showed an estimated incremental night
contribution loss of ₹2.63 lakh.

Decision:
Reject unconditional free-delivery expansion based solely
on demand growth.

## 3. AI Assistant Validation

The dashboard's AI assistant receives verified SQL results
rather than calculating metrics directly from raw data.

An example profitability question was tested against
the SQL result identifying Hyderabad as the worst city
by night contribution margin per order (-₹52.14).

## 4. Limitations

- AI-generated answers may still contain errors.
- The assistant is limited to existing SQL analysis.
- The forecast uses only eight historical weeks.
- Business recommendations depend on the supplied
  cost assumptions.

## 5. Responsible AI Usage

AI was used to support analytical work, not as a replacement
for data validation.

API credentials are stored separately from source code.
Numerical findings were checked against Python and SQL
outputs before being included in the final analysis.