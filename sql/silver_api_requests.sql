-- Read every JSON file api_ingest has landed and rebuild the table.
-- Dedupe by unique_key, keeping the newest version of each request:
-- the 311 API updates records over time and the loader may land a record twice.
CREATE OR REPLACE TABLE IDENTIFIER({{catalog}} || '.silver.service_requests') AS
SELECT created_date, unique_key, complaint_type, borough, status
FROM read_files(
        '/Volumes/' || {{catalog}} || '/raw/landing/api311/**/*.json',
        format => 'json'
     )
WHERE created_date IS NOT NULL
QUALIFY row_number() 
    OVER (PARTITION BY unique_key ORDER BY _metadata.file_path DESC, created_date DESC) = 1

