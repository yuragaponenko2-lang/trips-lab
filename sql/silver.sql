-- Silver: clean, typed, deduplicated trips.
-- Rules mirror trips_lab.transform (unit-tested in tests/test_transform.py).
-- {{catalog}} comes from resources/trips_daily.job.yml and is a STRING literal,
-- so identifiers are built with IDENTIFIER(...) and paths with read_files(...).

CREATE OR REPLACE TABLE IDENTIFIER({{catalog}} || '.silver.trips') AS
SELECT DISTINCT
    tpep_pickup_datetime,
    tpep_dropoff_datetime,
    trip_distance,
    CAST(payment_type AS INT) AS payment_type,
    CASE CAST(payment_type AS INT)
      WHEN 1 THEN 'credit_card'
      WHEN 2 THEN 'cash'
      WHEN 3 THEN 'no_charge'
      WHEN 4 THEN 'dispute'
      WHEN 5 THEN 'unknown'
      WHEN 6 THEN 'voided'
      ELSE 'other'
    END AS payment_method,
    CAST(fare_amount  AS DECIMAL(18,2)) AS fare_amount,
    CAST(tip_amount   AS DECIMAL(18,2)) AS tip_amount,
    CAST(total_amount AS DECIMAL(18,2)) AS total_amount,
    PULocationID,
    DOLocationID
FROM read_files(
        '/Volumes/' || {{catalog}} || '/raw/landing/trips/yellow_tripdata_2023-01.parquet',
        format => 'parquet'
     )
WHERE trip_distance > 0
  AND total_amount IS NOT NULL
  AND tpep_dropoff_datetime > tpep_pickup_datetime;

