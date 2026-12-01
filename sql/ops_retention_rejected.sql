-- Keep rejects for 6 months, then drop them. Runs from the daily job (cheap).
DELETE FROM IDENTIFIER({{catalog}} || '.ops.rejected_rows')
WHERE rejected_at < current_timestamp() - INTERVAL 6 MONTHS;
