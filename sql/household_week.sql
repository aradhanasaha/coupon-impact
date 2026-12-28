-- One row per household and Monday-start week, including weeks with no purchase ($0).
-- week_no 1 starts 30 January 2017; earlier weeks are zero or negative.
CREATE OR REPLACE TABLE household_week AS
WITH weeks AS (
    SELECT unnest(generate_series(DATE '2017-01-02', $through::DATE, INTERVAL 7 DAY))::DATE AS week_start
),
eligible AS (
    SELECT DISTINCT product_id FROM coupons WHERE campaign_id = '8'
),
spend AS (
    SELECT
        t.household_id,
        date_trunc('week', t.trip_date)::DATE AS week_start,
        sum(t.sales_value + t.coupon_match_disc) AS spend,
        count(DISTINCT t.basket_id) AS trips,
        coalesce(sum(t.sales_value + t.coupon_match_disc) FILTER (e.product_id IS NOT NULL), 0) AS eligible_spend,
        sum(t.coupon_disc) AS coupon_disc,
        sum(t.coupon_match_disc) AS match_disc,
        max(t.trip_date) AS last_trip
    FROM transactions t
    LEFT JOIN eligible e USING (product_id)
    GROUP BY ALL
)
SELECT
    h.household_id,
    w.week_start,
    (w.week_start - DATE '2017-01-30') // 7 + 1 AS week_no,
    coalesce(s.spend, 0) AS spend,
    coalesce(s.trips, 0) AS trips,
    coalesce(s.eligible_spend, 0) AS eligible_spend,
    coalesce(s.coupon_disc, 0) AS coupon_disc,
    coalesce(s.match_disc, 0) AS match_disc,
    s.last_trip
FROM households h
CROSS JOIN weeks w
LEFT JOIN spend s USING (household_id, week_start)
ORDER BY ALL;
