-- Publish the checked candidate as the real table. Runs only if the quality gate passed.
CREATE OR REPLACE TABLE IDENTIFIER({{catalog}} || '.gold.daily_revenue') AS
SELECT * FROM IDENTIFIER({{catalog}} || '.gold.daily_revenue_next');
