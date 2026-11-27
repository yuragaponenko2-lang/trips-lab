-- Park every row that fails the silver rules. Idempotent: reruns insert nothing new.
MERGE INTO IDENTIFIER({{catalog}} || '.ops.rejected_rows') AS tgt
USING (
    SELECT
        '/Volumes/' || {{catalog}} || '/raw/landing/trips/yellow_tripdata_2023-01.parquet' AS source_table,
        array_compact(array(
            IF(trip_distance IS NULL OR trip_distance <= 0, 'distance_not_positive', NULL),
            IF(total_amount IS NULL, 'amount_missing', NULL),
            IF(tpep_dropoff_datetime IS NULL OR tpep_dropoff_datetime <= tpep_pickup_datetime,
               'timestamps_not_increasing', NULL)
        )) AS failed_rules,
        parse_json(to_json(struct(*))) AS payload,
        current_timestamp() AS rejected_at,
        sha2(to_json(struct(
            tpep_pickup_datetime, tpep_dropoff_datetime, trip_distance,
            total_amount, fare_amount, tip_amount, payment_type,
            PULocationID, DOLocationID
        )), 256) AS row_hash
    FROM read_files(
            '/Volumes/' || {{catalog}} || '/raw/landing/trips/yellow_tripdata_2023-01.parquet',
            format => 'parquet'
         )
    WHERE NOT (trip_distance > 0
               AND total_amount IS NOT NULL
               AND tpep_dropoff_datetime > tpep_pickup_datetime)
) AS src
ON tgt.source_table = src.source_table AND tgt.row_hash = src.row_hash
WHEN NOT MATCHED THEN
    INSERT (source_table, failed_rules, payload, rejected_at, row_hash)
    VALUES (src.source_table, src.failed_rules, src.payload, src.rejected_at, src.row_hash);
