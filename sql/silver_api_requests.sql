-- Read every JSON file api_ingest has landed and rebuild the table.
-- Rebuilding from all landed files is idempotent: same files => same table.
CREATE OR REPLACE TABLE IDENTIFIER({{catalog}} || '.silver.service_requests') AS
SELECT
    created_date,
    unique_key,
    complaint_type,
    borough,
    status
FROM read_files(
        '/Volumes/' || {{catalog}} || '/raw/landing/api311/**/*.json',
        format => 'json'
     )
WHERE created_date IS NOT NULL;
