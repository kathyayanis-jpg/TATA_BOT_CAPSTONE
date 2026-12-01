-- Query 1: City churn summary (total subscribers, churned count, churn rate, and city rank)
SELECT
    city,
    COUNT(*) AS total_subscribers,
    SUM(CASE WHEN churned = 1 THEN 1 ELSE 0 END) AS churned_count,
    ROUND(100.0 * SUM(CASE WHEN churned = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct,
    RANK() OVER (
        ORDER BY 1.0 * SUM(CASE WHEN churned = 1 THEN 1 ELSE 0 END) / COUNT(*) DESC
    ) AS churn_rank
FROM subscribers
GROUP BY city
ORDER BY churn_rate_pct DESC;


-- Query 2: Monthly recharge trend (successful recharges count, revenue, and running total)
SELECT
    SUBSTR(recharge_date, 1, 7) AS recharge_month,
    COUNT(*) AS success_recharges,
    ROUND(SUM(amount_inr), 2) AS total_amount_inr,
    ROUND(SUM(SUM(amount_inr)) OVER (ORDER BY SUBSTR(recharge_date, 1, 7)), 2) AS running_total_inr
FROM recharges
WHERE status = 'success'
GROUP BY SUBSTR(recharge_date, 1, 7)
ORDER BY recharge_month;


-- Query 3: Plan spend & ranking (subscriber count, average monthly recharge, and rank by plan)
SELECT
    p.plan_name,
    p.monthly_price_inr,
    COUNT(*) AS subscriber_count,
    ROUND(AVG(s.monthly_recharge_inr), 2) AS avg_monthly_recharge_inr,
    ROUND(100.0 * SUM(CASE WHEN s.churned = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct,
    DENSE_RANK() OVER (ORDER BY AVG(s.monthly_recharge_inr) DESC) AS spend_rank
FROM subscribers s
LEFT JOIN plans p ON s.plan_id = p.plan_id
GROUP BY p.plan_name, p.monthly_price_inr
ORDER BY spend_rank;


-- Query 4: Risky activity check (churn rate by failed recharges & support calls, plus overall share)
WITH sub_risk AS (
    SELECT
        s.subscriber_id,
        s.churned,
        s.support_calls_90d,
        COALESCE(r.failed_count, 0) AS failed_recharges
    FROM subscribers s
    LEFT JOIN (
        SELECT
            subscriber_id,
            COUNT(*) AS failed_count
        FROM recharges
        WHERE status = 'failed'
        GROUP BY subscriber_id
    ) r ON s.subscriber_id = r.subscriber_id
)
SELECT
    CASE WHEN failed_recharges >= 1 THEN 'Has Failed Recharge (1+)' ELSE 'No Failed Recharge (0)' END AS recharge_risk,
    CASE WHEN support_calls_90d >= 3 THEN 'High Support Calls (3+)' ELSE 'Low Support Calls (0-2)' END AS support_risk,
    COUNT(*) AS subscriber_count,
    SUM(CASE WHEN churned = 1 THEN 1 ELSE 0 END) AS churned_count,
    ROUND(100.0 * SUM(CASE WHEN churned = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_all_subscribers
FROM sub_risk
GROUP BY recharge_risk, support_risk
ORDER BY churn_rate_pct DESC;