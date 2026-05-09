"""Optional live smoke test for WicketWise credentials and integration.

Usage:
    GOOGLE_CLOUD_PROJECT=wicketwise-demo BIGQUERY_DATASET=cricket \
    uv run python scripts/smoke_test.py

Checks:
  1. BigQuery connectivity — list_matches returns >= 1 match
  2. BigQuery data integrity — get_match_summary for t20wc2024_final
  3. Gemini API reachability (only if GEMINI_API_KEY set)
  4. One live analysis run (only if GEMINI_API_KEY set)

Exit code 0 if all checks pass, 1 if any fail.
"""

from __future__ import annotations

import os
import sys
import uuid


def main() -> None:
    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    dataset = os.environ.get("BIGQUERY_DATASET")
    if not project or not dataset:
        print("ERROR: Set GOOGLE_CLOUD_PROJECT and BIGQUERY_DATASET env vars.")
        sys.exit(1)

    gemini_api_key = os.environ.get("GEMINI_API_KEY")

    passed = 0
    failed = 0

    def check(name: str, ok: bool, detail: str = "") -> None:
        nonlocal passed, failed
        status = "PASS" if ok else "FAIL"
        if ok:
            passed += 1
        else:
            failed += 1
        suffix = f" ({detail})" if detail else ""
        print(f"  [{status}] {name}{suffix}")

    print("=== WicketWise Smoke Test ===\n")

    # --- Check 1: BigQuery connectivity ---
    print("--- BigQuery connectivity ---")
    repo = None
    try:
        from wicketwise.config import get_settings

        get_settings.cache_clear()

        from wicketwise.data.repository import BigQueryMatchRepository

        repo = BigQueryMatchRepository.from_runtime_settings()
        matches = repo.list_matches()
        check("list_matches returns data", len(matches) >= 1, f"{len(matches)} match(es)")
    except Exception as e:
        check("BigQuery connectivity", False, str(e))

    # --- Check 2: BigQuery data integrity ---
    print("\n--- BigQuery data integrity ---")
    if repo is not None:
        try:
            summary = repo.get_match_summary("t20wc2024_final")
            check("get_match_summary (t20wc2024_final)", summary is not None)
            if summary:
                check("winner is India", summary.winner == "India", f"got {summary.winner}")
        except Exception as e:
            check("get_match_summary", False, str(e))
    else:
        check("get_match_summary", False, "skipped — BigQuery not available")

    # --- Check 3: Gemini API reachability ---
    if gemini_api_key:
        print("\n--- Gemini API reachability ---")
        try:
            from google import genai

            client = genai.Client(api_key=gemini_api_key)
            settings = get_settings()
            response = client.models.generate_content(
                model=settings.gemini_model,
                contents="Reply with exactly: ok",
            )
            text = getattr(response, "text", "") or ""
            check("Gemini API responds", len(text.strip()) > 0, f"response: {text.strip()[:50]}")
        except Exception as e:
            check("Gemini API reachability", False, str(e))

        # --- Check 4: One live analysis ---
        print("\n--- Live analysis run ---")
        if repo is not None:
            try:
                from wicketwise.agent.gemini import run_gemini_analysis_sync
                from wicketwise.agent.schemas import AnalysisState

                state = AnalysisState(
                    analysis_id=f"smoke-{uuid.uuid4().hex[:8]}",
                    match_id="t20wc2024_final",
                    losing_team="South Africa",
                )
                completed = run_gemini_analysis_sync(state, repo)
                check(
                    "analysis status",
                    completed.status == "complete",
                    f"got {completed.status}"
                    + (f": {completed.error}" if completed.error else ""),
                )
                if completed.final_verdict:
                    has_evidence = len(completed.final_verdict.evidence_ids) > 0
                    check(
                        "verdict has evidence_ids",
                        has_evidence,
                        f"{len(completed.final_verdict.evidence_ids)} id(s)",
                    )
                else:
                    check("verdict exists", False, "no final_verdict on completed state")
            except Exception as e:
                check("live analysis", False, str(e))
        else:
            check("live analysis", False, "skipped — BigQuery not available")
    else:
        print("\n--- Gemini checks skipped (GEMINI_API_KEY not set) ---")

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
