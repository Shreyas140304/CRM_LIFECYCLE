--1
SELECT
    lifecycle_stage,
    COUNT(*) AS total_leads
FROM classified_leads
GROUP BY lifecycle_stage
ORDER BY total_leads DESC;

-- 2
SELECT
    assigned_team,
    priority,
    COUNT(*) AS total_leads
FROM classified_leads
GROUP BY assigned_team, priority
ORDER BY assigned_team, priority;  

-- 3
SELECT
    l.lead_id,
    l.first_name,
    l.last_name,
    l.company,
    SUM(o.amount) AS customer_lifetime_value,
    MAX(o.contract_end_date) AS contract_end_date
FROM leads l
JOIN orders o
    ON l.lead_id = o.lead_id
WHERE o.contract_end_date BETWEEN '2026-11-16' AND '2026-12-16'
GROUP BY
    l.lead_id,
    l.first_name,
    l.last_name,
    l.company
ORDER BY customer_lifetime_value DESC;

-- 4
SELECT
    source,
    COUNT(*) AS total_leads,
    SUM(CASE WHEN lifecycle_stage IN
        ('SQL', 'Opportunity', 'Existing Customer',
         'Onboarding', 'Renewal', 'Service Attention')
        THEN 1 ELSE 0 END) AS sql_or_better,
    ROUND(
        100.0 * SUM(CASE WHEN lifecycle_stage IN
            ('SQL', 'Opportunity', 'Existing Customer',
             'Onboarding', 'Renewal', 'Service Attention')
            THEN 1 ELSE 0 END) / COUNT(*), 2
    ) AS conversion_share
FROM classified_leads
GROUP BY source
ORDER BY conversion_share DESC;

SELECT
    t.ticket_id,
    t.lead_id,
    l.company,
    t.status,
    t.severity,
    COALESCE(SUM(o.amount), 0) AS customer_value
FROM tickets t
JOIN leads l ON t.lead_id = l.lead_id
LEFT JOIN orders o ON t.lead_id = o.lead_id
WHERE t.severity = 'High'
  AND t.status IN ('Open', 'Pending', 'Escalated')
GROUP BY t.ticket_id, t.lead_id, l.company, t.status, t.severity
ORDER BY customer_value DESC;


-- Just to fix deduplication
SELECT
    LOWER(TRIM(email)) AS email,
    COUNT(*) AS duplicate_count
FROM leads
WHERE email IS NOT NULL
GROUP BY LOWER(TRIM(email))
HAVING COUNT(*) > 1;