-- One row per household, using only weeks $first to $last (numbered from 30 January 2017).
-- trend: average weekly spend in the later half minus the earlier half; $mid is the last week of the earlier half.
-- days_since: days from the last trip to the end of the window, capped at the window length.
SELECT
    household_id,
    avg(spend) AS spend,
    avg(trips) AS trips,
    count(*) FILTER (trips > 0) AS active_weeks,
    avg(spend) FILTER (week_no > $mid) - avg(spend) FILTER (week_no <= $mid) AS trend,
    coalesce(
        DATE '2017-01-30' + 7 * $last::INT - max(last_trip),
        7 * ($last::INT - $first::INT + 1)
    ) AS days_since,
    coalesce(sum(spend) FILTER (week_no <= $mid), 0) AS early_spend,
    coalesce(sum(spend) FILTER (week_no > $mid), 0) AS late_spend
FROM household_week
WHERE week_no BETWEEN $first AND $last
GROUP BY household_id
ORDER BY household_id
