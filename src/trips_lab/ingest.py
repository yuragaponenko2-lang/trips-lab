"""Download the raw trips CSV into the landing volume."""

import argparse
import os
import sys

import requests

PARQUET_URL = "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2023-01.parquet"
FILENAME = "yellow_tripdata_2023-01.parquet"

def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", required=True, help="catalog to write into")
    parser.add_argument("--force", action="store_true", help="re-download even if present")
    return parser.parse_args(argv)

def ensure_landing(catalog: str) -> None:
    """Create schemas, the landing volume and the reject table.

    Order matters: a schema must exist before objects are created inside it.
    """
    from databricks.sdk.runtime import spark

    for schema in ("raw", "silver", "gold", "ops"):
        spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalog}.{schema}")

    spark.sql(f"CREATE VOLUME IF NOT EXISTS {catalog}.raw.landing")

    spark.sql(
        f"""
        CREATE TABLE IF NOT EXISTS {catalog}.ops.rejected_rows (
            source_table STRING,
            failed_rules ARRAY<STRING>,
            payload      VARIANT,
            rejected_at  TIMESTAMP,
            row_hash     STRING
        )
        """
    )
    existing = {f.name for f in spark.table(f"{catalog}.ops.rejected_rows").schema.fields}
    if "row_hash" not in existing:
        spark.sql(f"ALTER TABLE {catalog}.ops.rejected_rows ADD COLUMNS (row_hash STRING)")

    spark.sql(
        f"""
        CREATE TABLE IF NOT EXISTS {catalog}.ops.ingest_watermark (
            source            STRING,
            last_loaded_value STRING,
            updated_at        TIMESTAMP
        )
        """
    )
    


def download(url: str, dest: str) -> int:
    """Stream `url` into `dest` through a .tmp file; return the bytes written."""
    tmp = dest + ".tmp"
    written = 0
    with requests.get(url, stream=True, timeout=(10, 120)) as response:
        response.raise_for_status()
        with open(tmp, "wb") as out:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                out.write(chunk)
                written += len(chunk)
    os.replace(tmp, dest)
    return written

def main() -> None:                              # ← no parameters
    args = parse_args(sys.argv[1:])              # ← read them from sys.argv yourself
    ensure_landing(args.catalog)

    dest = f"/Volumes/{args.catalog}/raw/landing/trips/{FILENAME}"
    if os.path.exists(dest) and os.path.getsize(dest) > 0 and not args.force:
        print(f"path={dest} status=skipped")
        return
    
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    written = download(PARQUET_URL, dest)

    print(f"path={dest} bytes={written} status=created")

if __name__ == "__main__":
    main() 