-- Quality gate for the API branch.
-- Runs after silver_api_requests rebuilds silver.service_requests.
-- assert_true(condition, message) raises USER_RAISED_EXCEPTION when false.

SELECT
    -- 1. table exists and is not empty
    assert_true(
        (SELECT count(*) FROM IDENTIFIER({{catalog}} || '.silver.service_requests')) > 0,
        'FAIL: silver.service_requests is empty - api landing files missing?'
    ) AS rows_ok,

    -- 2. no broken key columns
    assert_true(
        (SELECT count(*) FROM IDENTIFIER({{catalog}} || '.silver.service_requests')
          WHERE created_date IS NULL OR unique_key IS NULL) = 0,
        'FAIL: silver.service_requests has null created_date or unique_key'
    ) AS keys_ok,

    -- 3. no duplicate records (same unique_key twice = double load)
    assert_true(
        (SELECT count(*) FROM IDENTIFIER({{catalog}} || '.silver.service_requests'))
        =
        (SELECT count(DISTINCT unique_key) FROM IDENTIFIER({{catalog}} || '.silver.service_requests')),
        'FAIL: silver.service_requests has duplicate unique_key values'
    ) AS dedupe_ok,

    -- 4. watermark never ahead of the data (bookmark must not skip records)
    assert_true(
        (SELECT count(*) FROM IDENTIFIER({{catalog}} || '.ops.ingest_watermark')
          WHERE source = 'nyc311'
            AND last_loaded_value > CAST((SELECT max(created_date) FROM IDENTIFIER({{catalog}} || '.silver.service_requests')) AS STRING)) = 0,
        'FAIL: watermark is ahead of silver data - records may have been skipped'
    ) AS watermark_ok;
