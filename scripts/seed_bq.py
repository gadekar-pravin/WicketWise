"""Create BigQuery tables and load seed data for WicketWise.

Usage:
    uv run python scripts/seed_bq.py

Requires GOOGLE_CLOUD_PROJECT and BIGQUERY_DATASET env vars.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from google.cloud import bigquery

SCRIPT_DIR = Path(__file__).resolve().parent
SCHEMA_FILE = SCRIPT_DIR / "schema.sql"
SEED_DIR = SCRIPT_DIR / "seed_data"

TABLE_FILES = [
    ("matches", "matches.json"),
    ("innings_progression", "innings_progression.json"),
    ("phase_stats", "phase_stats.json"),
    ("partnerships", "partnerships.json"),
    ("bowling_matchups", "bowling_matchups.json"),
    ("extras", "extras.json"),
    ("pivot_candidates", "pivot_candidates.json"),
]


def main() -> None:
    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    dataset = os.environ.get("BIGQUERY_DATASET")
    if not project or not dataset:
        print("ERROR: Set GOOGLE_CLOUD_PROJECT and BIGQUERY_DATASET env vars.")
        sys.exit(1)

    client = bigquery.Client(project=project)
    dataset_ref = f"{project}.{dataset}"

    # --- Step 1: Execute DDL ---
    print(f"=== Creating tables in {dataset_ref} ===\n")
    ddl_text = SCHEMA_FILE.read_text()
    ddl_text = ddl_text.replace("{PROJECT}", project).replace("{DATASET}", dataset)

    for statement in ddl_text.split(";"):
        statement = statement.strip()
        if not statement or statement.startswith("--"):
            continue
        client.query(statement).result()

    print("Tables created (or already exist).\n")

    # --- Step 2: Load data ---
    print("=== Loading seed data ===\n")
    for table_name, json_file in TABLE_FILES:
        table_id = f"{dataset_ref}.{table_name}"
        json_path = SEED_DIR / json_file

        with open(json_path) as f:
            rows = json.load(f)

        job_config = bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
        )

        job = client.load_table_from_json(rows, table_id, job_config=job_config)
        job.result()  # Wait for completion

        table = client.get_table(table_id)
        print(f"  {table_name:25s} -> {table.num_rows:>5} rows loaded")

    print("\n=== Seed complete ===")


if __name__ == "__main__":
    main()
