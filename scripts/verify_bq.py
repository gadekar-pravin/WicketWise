"""Verify WicketWise BigQuery tables after seeding.

Usage:
    uv run python scripts/verify_bq.py

Requires GOOGLE_CLOUD_PROJECT and BIGQUERY_DATASET env vars.
Read-only — safe to run repeatedly.
"""

from __future__ import annotations

import os
import sys

from google.cloud import bigquery

EXPECTED_TABLES = {
    "matches": 10,
    "innings_progression": None,  # varies with shortened innings
    "phase_stats": 60,
    "partnerships": None,  # varies per match
    "bowling_matchups": None,  # varies per match
    "extras": 20,
    "pivot_candidates": None,  # 25-30
}

ALL_TAGS = [
    "close_chase",
    "death_over_failure",
    "bowling_matchup_dominance",
    "powerplay_collapse",
    "top_order_failure",
    "middle_over_squeeze",
    "partnership_breakdown",
    "extras_cost",
    "toss_factor",
    "finisher_heroics",
]


def main() -> None:
    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    dataset = os.environ.get("BIGQUERY_DATASET")
    if not project or not dataset:
        print("ERROR: Set GOOGLE_CLOUD_PROJECT and BIGQUERY_DATASET env vars.")
        sys.exit(1)

    client = bigquery.Client(project=project)
    dataset_ref = f"{project}.{dataset}"
    passed = 0
    failed = 0

    def check(name: str, ok: bool, detail: str = "") -> None:
        nonlocal passed, failed
        status = "PASS" if ok else "FAIL"
        if not ok:
            failed += 1
        else:
            passed += 1
        suffix = f" ({detail})" if detail else ""
        print(f"  [{status}] {name}{suffix}")

    print(f"=== Verifying {dataset_ref} ===\n")

    # --- Check 1: All tables exist with plausible row counts ---
    print("--- Table existence and row counts ---")
    for table_name, expected_count in EXPECTED_TABLES.items():
        table_id = f"{dataset_ref}.{table_name}"
        try:
            table = client.get_table(table_id)
            row_count = table.num_rows
            if expected_count is not None:
                check(
                    f"{table_name} exists",
                    row_count == expected_count,
                    f"{row_count} rows, expected {expected_count}",
                )
            else:
                check(f"{table_name} exists", row_count > 0, f"{row_count} rows")
        except Exception as e:
            check(f"{table_name} exists", False, str(e))

    # --- Check 2: innings_progression.over range is 1-20 ---
    print("\n--- innings_progression.over range ---")
    rows = list(
        client.query(
            f"SELECT MIN(`over`) AS mn, MAX(`over`) AS mx "
            f"FROM `{dataset_ref}.innings_progression`"
        ).result()
    )
    if rows:
        mn, mx = rows[0]["mn"], rows[0]["mx"]
        check("over range starts at 1", mn == 1, f"min={mn}")
        check("over range max <= 20", 1 <= mx <= 20, f"max={mx}")

    # --- Check 3: All 10 storyline tags appear ---
    print("\n--- Storyline tag coverage ---")
    tag_rows = list(
        client.query(
            f"SELECT DISTINCT tag FROM `{dataset_ref}.matches`, "
            f"UNNEST(storyline_tags) AS tag"
        ).result()
    )
    found_tags = {row["tag"] for row in tag_rows}
    for tag in ALL_TAGS:
        check(f"tag '{tag}' present", tag in found_tags)

    # --- Check 4: toss computed column works ---
    print("\n--- Toss computed column ---")
    toss_rows = list(
        client.query(
            f"SELECT CONCAT(toss_winner, ' chose to ', toss_decision) AS toss "
            f"FROM `{dataset_ref}.matches` LIMIT 1"
        ).result()
    )
    if toss_rows:
        toss_val = toss_rows[0]["toss"]
        check("toss computed column", "chose to" in toss_val, f"'{toss_val}'")

    # --- Check 5: innings totals are non-null ---
    print("\n--- Innings totals non-null ---")
    null_rows = list(
        client.query(
            f"SELECT COUNT(*) AS cnt FROM `{dataset_ref}.matches` "
            f"WHERE innings_1_total IS NULL OR innings_2_total IS NULL"
        ).result()
    )
    if null_rows:
        cnt = null_rows[0]["cnt"]
        check("innings totals non-null", cnt == 0, f"{cnt} null rows")

    # --- Check 6: sample get_match_summary query ---
    print("\n--- Sample match summary query ---")
    summary_rows = list(
        client.query(
            f"""
            SELECT
                match_id, team_1, team_2, winner, loser, winning_margin,
                innings_1_total, innings_2_total, venue, date,
                CONCAT(toss_winner, ' chose to ', toss_decision) AS toss,
                player_of_match
            FROM `{dataset_ref}.matches`
            WHERE match_id = 't20wc2024_final'
            LIMIT 1
            """
        ).result()
    )
    if summary_rows:
        row = dict(summary_rows[0])
        check("match summary has match_id", row.get("match_id") == "t20wc2024_final")
        check("match summary has winner", row.get("winner") == "India")
        check("match summary has toss", "chose to" in (row.get("toss") or ""))
    else:
        check("match summary query returned rows", False, "no rows")

    # --- Check 7: extras components sum to total ---
    print("\n--- Extras internal consistency ---")
    extras_rows = list(
        client.query(
            f"SELECT COUNT(*) AS bad FROM `{dataset_ref}.extras` "
            f"WHERE total_extras != wides + no_balls + byes + leg_byes + penalty"
        ).result()
    )
    if extras_rows:
        bad = extras_rows[0]["bad"]
        check("extras components sum to total", bad == 0, f"{bad} mismatched rows")

    # --- Summary ---
    total = passed + failed
    print(f"\n=== {passed}/{total} checks passed ===")
    if failed:
        print(f"    {failed} check(s) FAILED")
        sys.exit(1)
    else:
        print("    All checks passed!")


if __name__ == "__main__":
    main()
