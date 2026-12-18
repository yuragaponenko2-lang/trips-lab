# trips_lab — NYC taxi + 311 data pipeline

Daily Databricks pipeline in two branches:

- taxi: parquet file -> `silver.trips` -> `gold.daily_revenue`
- API: NYC 311 requests -> `silver.service_requests` (incremental, watermark)

## Job

`trips_daily` (prod, runs as service principal). Schedule: daily 05:00 America/New_York.

```
ingest ─┬─ silver ─ gold_daily_revenue ─ quality_gold_daily_revenue ─ publish_gold_daily_revenue
        ├─ rejected
        ├─ ops_retention_rejected
        └─ api_ingest ─ silver_api_requests ─ quality_service_requests
```

`gold_daily_revenue` writes a draft (`gold.daily_revenue_next`). The quality gate
checks the draft; publish copies it to `gold.daily_revenue`. A failed gate skips
publish, so readers keep the last good data.

## CI/CD

PR -> CI (ruff + pytest) -> merge to main -> GitHub Actions `deploy`:
1. deploy dev + run the dev job
2. only if dev is green: deploy prod

Prod is updated by deploy, then runs on its schedule. Never push to main directly.
Rollback: `git revert <commit-hash>` on a branch, then PR. Find the hash with
`git log --oneline`, not the PR number.

## Local

- `uv run ruff check .` and `uv run pytest -q`
- `uv build --wheel`
- `databricks bundle validate -t dev`

## Tables (CATALOG = trips_dev | trips_prod)

| table | meaning |
|---|---|
| `raw` volume `landing/trips`, `landing/api311` | landed source files |
| `silver.trips` | clean trips, money as DECIMAL(18,2) |
| `silver.service_requests` | clean 311 rows, deduped by unique_key |
| `gold.daily_revenue_next` | draft, nobody reads it |
| `gold.daily_revenue` | published gold |
| `ops.rejected_rows` | rejected rows + reason |
| `ops.ingest_watermark` | last loaded API value per source |

## Known healthy numbers (prod)

- gold: 31 days, revenue 81,499,579.05
- silver.trips: 3,020,831 rows, January sum 81,499,579.05
- rejects: 45,935 (1.5% of raw)
- silver.service_requests: 50,000 rows, 50,000 distinct unique_key
- watermark nyc311: 2020-01-08T22:43:05.000 (advances on every load)

## If a run fails

1. Databricks Workflows -> run -> open the failed task -> read its log.
2. Check email (on_failure notification is on the job).
3. Wrong gold numbers? Look at `gold.daily_revenue_next` (draft), not the published table.
4. API failure? Check `ops.ingest_watermark` did not move. A failed load must not advance it.
5. Duplicates in `silver.service_requests`? The gate `quality_service_requests` should have failed the run — check it is still wired as a task.

## Where things live

- code: this repo (`src/`, `sql/`, `resources/`)
- deployed files: `/Workspace/Shared/.bundle/trips_lab/{dev,prod}/files`
- alert: SQL -> Alerts -> `gold_health` (condition `failed_checks > 0`, daily 06:00 America/New_York)
- secrets: GitHub repository secrets, used by `.github/workflows/deploy.yml`
