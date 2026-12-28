-- One row per household for campaign 8.
-- clean:         no other campaign active between 30 January and 25 June 2017
-- clean_earlier: no other campaign that STARTED before 8 May was active in that window
CREATE OR REPLACE TABLE campaign_status AS
WITH other AS (
    SELECT c.household_id, bool_or(d.start_date < DATE '2017-05-08') AS earlier
    FROM campaigns c
    JOIN campaign_descriptions d USING (campaign_id)
    WHERE c.campaign_id <> '8'
      AND d.start_date <= DATE '2017-06-25'
      AND d.end_date >= DATE '2017-01-30'
    GROUP BY 1
)
SELECT
    h.household_id,
    '8' AS campaign_id,
    h.household_id IN (SELECT household_id FROM campaigns WHERE campaign_id = '8') AS sent,
    h.household_id IN (SELECT household_id FROM coupon_redemptions WHERE campaign_id = '8') AS used,
    o.household_id IS NOT NULL AS other_campaign_active,
    o.household_id IS NULL AS clean,
    NOT coalesce(o.earlier, false) AS clean_earlier
FROM households h
LEFT JOIN other o USING (household_id)
ORDER BY household_id;
