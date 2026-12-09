-- Quality gate: every check must pass, otherwise the task fails.
-- assert_true(condition, message) raises USER_RAISED_EXCEPTION when false.

SELECT
    -- 1. completeness: January has exactly 31 days
    assert_true(
        (SELECT count(*) FROM IDENTIFIER({{catalog}} || '.gold.daily_revenue_next')) = 31,
        'FAIL: gold.daily_revenue must contain 31 days for January 2023'
    ) AS days_ok,

    -- 2. no broken values
    assert_true(
        (SELECT count(*) FROM IDENTIFIER({{catalog}} || '.gold.daily_revenue_next')
          WHERE trip_date IS NULL OR trips IS NULL OR trips <= 0 OR total_revenue < 0) = 0,
        'FAIL: gold.daily_revenue has null dates, non-positive trips or negative revenue'
    ) AS values_ok,

    -- 3. reconciliation: gold must equal silver for January (two independent paths)
    assert_true(
        (SELECT round(sum(total_revenue), 2) FROM IDENTIFIER({{catalog}} || '.gold.daily_revenue_next'))
        =
        (SELECT round(sum(total_amount), 2) FROM IDENTIFIER({{catalog}} || '.silver.trips')
          WHERE tpep_pickup_datetime >= '2023-01-01'
            AND tpep_pickup_datetime <  '2023-02-01'),
        'FAIL: gold total revenue does not match silver January total'
    ) AS reconciliation_ok,

    -- 4. source health: we should never be dropping more than 5% of rows
    assert_true(
        (SELECT count(*) FROM IDENTIFIER({{catalog}} || '.ops.rejected_rows'))
        < 0.05 * (SELECT count(*) FROM read_files(
                      '/Volumes/' || {{catalog}} || '/raw/landing/trips/yellow_tripdata_2023-01.parquet',
                      format => 'parquet')),
        'FAIL: more than 5% of raw rows were rejected - check the source file'
    ) AS reject_rate_ok;
