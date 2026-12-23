-- Run after journeyiq.warehouse has created clean_events and event_times.
-- The queries intentionally use distinct users rather than raw event counts.

-- Daily active users
SELECT
    CAST(event_ts AS DATE) AS activity_date,
    COUNT(DISTINCT user_id) AS dau
FROM event_times
WHERE event_name = 'active'
GROUP BY 1
ORDER BY 1;

-- Ordered activation funnel (per-user first timestamps)
WITH first_touch AS (
    SELECT
        user_id,
        MIN(event_ts) FILTER (WHERE event_name = 'landing') AS landing_at,
        MIN(event_ts) FILTER (WHERE event_name = 'signup') AS signup_at,
        MIN(event_ts) FILTER (WHERE event_name = 'activated') AS activated_at,
        MIN(event_ts) FILTER (WHERE event_name = 'purchase') AS purchase_at
    FROM event_times
    GROUP BY user_id
),
ordered AS (
    SELECT
        user_id,
        landing_at IS NOT NULL AS landed,
        signup_at >= landing_at AND landing_at IS NOT NULL AS signed_up,
        activated_at >= signup_at AND signup_at IS NOT NULL AS activated,
        purchase_at >= activated_at AND activated_at IS NOT NULL AS purchased
    FROM first_touch
)
SELECT
    COUNT(*) FILTER (WHERE landed) AS landing_users,
    COUNT(*) FILTER (WHERE signed_up) AS signup_users,
    COUNT(*) FILTER (WHERE activated) AS activated_users,
    COUNT(*) FILTER (WHERE purchased) AS purchasing_users
FROM ordered;

-- Exact D1 / D7 / D30 activity from the first activation date.
WITH cohorts AS (
    SELECT user_id, CAST(MIN(event_ts) AS DATE) AS cohort_date
    FROM event_times
    WHERE event_name = 'activated'
    GROUP BY user_id
),
activity AS (
    SELECT DISTINCT user_id, CAST(event_ts AS DATE) AS activity_date
    FROM event_times
    WHERE event_name = 'active'
),
offsets AS (SELECT * FROM (VALUES (1), (7), (30)) AS t(day))
SELECT
    c.cohort_date,
    o.day,
    COUNT(DISTINCT c.user_id) AS cohort_users,
    COUNT(DISTINCT a.user_id) AS retained_users,
    COUNT(DISTINCT a.user_id)::DOUBLE / NULLIF(COUNT(DISTINCT c.user_id), 0) AS retention_rate
FROM cohorts c
CROSS JOIN offsets o
LEFT JOIN activity a
    ON a.user_id = c.user_id
   AND a.activity_date = c.cohort_date + o.day
GROUP BY c.cohort_date, o.day
ORDER BY c.cohort_date, o.day;
