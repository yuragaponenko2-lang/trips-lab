"""Load new NYC 311 service requests from the Socrata API, using a watermark."""

import argparse
import json
import os
import sys
from datetime import datetime, timezone

import requests

SOURCE = "nyc311"
API_URL = "https://data.cityofnewyork.us/resource/erm2-nwe9.json"
PAGE_SIZE = 5000


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", required=True)
    parser.add_argument("--since", help="override the watermark (backfills), e.g. 2023-01-01T00:00:00.000")
    return parser.parse_args(argv)


def read_watermark(spark, catalog: str, source: str) -> str | None:
    """Where did the last successful load stop? None = never loaded."""
    rows = spark.sql(
        f"SELECT last_loaded_value FROM {catalog}.ops.ingest_watermark WHERE source = '{source}'"
    ).collect()
    return rows[0]["last_loaded_value"] if rows else None


def write_watermark(spark, catalog: str, source: str, value: str) -> None:
    """Remember the newest record we have landed."""
    spark.sql(
        f"""
        MERGE INTO {catalog}.ops.ingest_watermark AS t
        USING (SELECT '{source}' AS source, '{value}' AS last_loaded_value) AS s
        ON t.source = s.source
        WHEN MATCHED THEN UPDATE SET
            t.last_loaded_value = s.last_loaded_value,
            t.updated_at = current_timestamp()
        WHEN NOT MATCHED THEN INSERT (source, last_loaded_value, updated_at)
            VALUES (s.source, s.last_loaded_value, current_timestamp())
        """
    )


def fetch_since(since: str | None) -> list[dict]:
    """Ask the API for rows created after `since`, oldest first."""
    params = {"$limit": PAGE_SIZE, "$order": "created_date"}
    if since:
        params["$where"] = f"created_date > '{since}'"
    response = requests.get(API_URL, params=params, timeout=(10, 120))
    response.raise_for_status()
    return response.json()


def write_json_lines(records: list[dict], dest: str) -> int:
    """Write JSON lines through a .tmp file, then rename. Never a half file."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record) + "\n")
    os.replace(tmp, dest)
    return os.path.getsize(dest)


def main() -> None:
    from databricks.sdk.runtime import spark

    args = parse_args(sys.argv[1:])

    since = args.since or read_watermark(spark, args.catalog, SOURCE)
    print(f"since={since}")

    records = fetch_since(since)
    print(f"new_records={len(records)}")

    if not records:
        print("status=no_new_data")
        return

    newest = max(record["created_date"] for record in records)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest = f"/Volumes/{args.catalog}/raw/landing/api311/loaded_at={stamp}/records.json"

    size = write_json_lines(records, dest)
    print(f"path={dest} bytes={size}")

    # ONLY after the file exists: move the watermark forward
    write_watermark(spark, args.catalog, SOURCE, newest)
    print(f"status=created watermark={newest}")


if __name__ == "__main__":
    main()