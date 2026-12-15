-- Gold: the business answer. One row per day, January 2023 only.
-- Scope is deliberate: silver holds all valid trips, gold answers "January revenue".

CREATE OR REPLACE TABLE IDENTIFIER({{catalog}} || '.gold.daily_revenue_next') AS
SELECT
    date_trunc('day', tpep_pickup_datetime)                       AS trip_date,
    count(*)                                                      AS trips,
    round(sum(total_amount), 2)                                   AS total_revenue,
    round(avg(total_amount), 2)                                   AS avg_trip_amount,
    round(avg(trip_distance), 2)                                  AS avg_distance,
    round(sum(IF(payment_method = 'credit_card', 1, 0)) / count(*), 4) AS share_card
FROM IDENTIFIER({{catalog}} || '.silver.trips')
WHERE tpep_pickup_datetime >= '2023-01-01'
  AND tpep_pickup_datetime <  '2023-02-01'
  AND payment_method = 'credit_card'
GROUP BY 1;
