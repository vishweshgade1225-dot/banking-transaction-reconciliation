-- Run in BANKING_ANALYTICS_DB after checking raw counts.
CREATE OR REPLACE VIEW cleaned.nov_processor AS
SELECT upper(trim(payment_ref)) AS ref, cast(event_utc AS timestamp) AS captured_at,
 cast(amount AS decimal(18,2)) AS usd, upper(trim(status)) AS state,
 coalesce(nullif(trim(channel),''),'Unknown') AS channel, copies
FROM (SELECT payment_ref,event_utc,amount,status,channel,currency,count(*) AS copies
 FROM raw.processor_transactions GROUP BY payment_ref,event_utc,amount,status,channel,currency) x
WHERE currency='USD';

CREATE OR REPLACE VIEW cleaned.nov_ledger AS
SELECT entry_id, nullif(upper(trim(payment_ref)),'') AS ref,
 cast(posted_utc AS timestamp) AS posted_at, cast(amount AS decimal(18,2)) AS usd, copies
FROM (SELECT entry_id,payment_ref,posted_utc,amount,currency,status,count(*) AS copies
 FROM raw.ledger_transactions GROUP BY entry_id,payment_ref,posted_utc,amount,currency,status) x
WHERE currency='USD' AND status='POSTED';

-- Aggregate debits before joining to prevent counting one capture twice.
CREATE OR REPLACE VIEW analytics.nov_cases AS
WITH debits AS (
 SELECT ref, CASE WHEN ref IS NULL THEN entry_id END AS unlinked,
 count(*) AS postings, sum(usd) AS booked, min(posted_at) AS first_post,
 max(posted_at) AS last_post, min(entry_id) AS first_id
 FROM cleaned.nov_ledger
 GROUP BY ref, CASE WHEN ref IS NULL THEN entry_id END
), captures AS (SELECT * FROM cleaned.nov_processor WHERE state='CAPTURED')
SELECT coalesce(p.ref,d.ref,d.unlinked) AS case_id, p.captured_at,d.first_post,d.last_post,
 coalesce(p.channel,'Ledger only') AS channel, d.first_id, coalesce(d.postings,0) AS postings,
 coalesce(p.usd,0) AS expected, coalesce(d.booked,0) AS booked,
 coalesce(d.booked,0)-coalesce(p.usd,0) AS delta,
 CASE WHEN d.unlinked IS NOT NULL THEN 'Missing reference'
 WHEN p.ref IS NULL THEN 'Ledger only'
 WHEN d.ref IS NULL THEN 'No linked posting'
 WHEN d.postings>1 THEN 'Multiple postings'
 WHEN p.usd<>d.booked THEN 'Amount mismatch'
 ELSE 'Matched' END AS outcome
FROM captures p FULL OUTER JOIN debits d ON p.ref=d.ref;

SELECT outcome,count(*) AS cases,sum(expected) AS expected_usd,sum(booked) AS booked_usd,
 sum(delta) AS net_usd,sum(abs(delta)) AS gross_usd
FROM analytics.nov_cases GROUP BY outcome ORDER BY outcome;
