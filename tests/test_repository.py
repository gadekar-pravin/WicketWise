from __future__ import annotations

from datetime import date
from typing import Any

from wicketwise.data.repository import BigQueryMatchRepository
from wicketwise.data.schemas import InningsProgressionRow, MatchLibraryRow, MatchSummary

MATCH_ROW = {
    "match_id": "t20-001",
    "team_1": "India",
    "team_2": "Australia",
    "date": date(2024, 6, 24),
    "venue": "St Lucia",
    "match_type": "T20I",
    "winner": "India",
    "loser": "Australia",
    "winning_margin": "24 runs",
    "toss_winner": "Australia",
    "toss_decision": "field",
    "player_of_match": "Rohit Sharma",
    "storyline_tags": ["powerplay", "middle_overs"],
    "description": "India defended after a fast start.",
}

SUMMARY_ROW = {
    "match_id": "t20-001",
    "team_1": "India",
    "team_2": "Australia",
    "winner": "India",
    "loser": "Australia",
    "winning_margin": "24 runs",
    "innings_1_total": "205/5 (20 overs)",
    "innings_2_total": "181/7 (20 overs)",
    "venue": "St Lucia",
    "date": date(2024, 6, 24),
    "toss": "Australia chose to field",
    "player_of_match": "Rohit Sharma",
}


class FakeQueryClient:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def query(self, sql: str, parameters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        self.calls.append((sql, parameters or {}))
        if "FROM matches_table" in sql and "WHERE match_id" not in sql:
            return [MATCH_ROW]
        if "FROM matches_table" in sql and parameters == {"match_id": "t20-001"}:
            return [SUMMARY_ROW]
        if "FROM matches_table" in sql:
            return []
        if "FROM progression_table" in sql:
            return [
                {
                    "match_id": "t20-001",
                    "innings_number": 2,
                    "over": 1,
                    "runs": 8,
                    "cumulative": 15,
                    "wickets": 1,
                    "run_rate": 7.5,
                },
                {
                    "match_id": "t20-001",
                    "innings_number": 1,
                    "over": 1,
                    "runs": 12,
                    "cumulative": 12,
                    "wickets": 0,
                    "run_rate": 12.0,
                },
            ]
        raise AssertionError(f"Unexpected SQL: {sql}")


def test_mocked_bigquery_rows_parse_into_expected_match_objects():
    match = MatchLibraryRow.model_validate(MATCH_ROW)
    summary = MatchSummary.model_validate(SUMMARY_ROW)
    progression = InningsProgressionRow.model_validate(
        {
            "match_id": "t20-001",
            "innings_number": 1,
            "over": 1,
            "runs": 12,
            "cumulative": 12,
            "wickets": 0,
            "run_rate": 12.0,
        }
    )

    assert match.match_id == "t20-001"
    assert match.storyline_tags == ["powerplay", "middle_overs"]
    assert summary.innings_1_total == "205/5 (20 overs)"
    assert progression.cumulative == 12


def test_repository_lists_curated_matches():
    query_client = FakeQueryClient()
    repository = BigQueryMatchRepository(query_client, "matches_table", "progression_table")

    matches = repository.list_matches()

    assert [match.match_id for match in matches] == ["t20-001"]
    assert "ORDER BY date DESC" in query_client.calls[0][0]


def test_repository_returns_match_summary_or_none():
    repository = BigQueryMatchRepository(FakeQueryClient(), "matches_table", "progression_table")

    assert repository.get_match_summary("t20-001") is not None
    assert repository.get_match_summary("missing") is None


def test_repository_returns_ordered_match_progression():
    repository = BigQueryMatchRepository(FakeQueryClient(), "matches_table", "progression_table")

    progression = repository.get_match_progression("t20-001")

    assert [(row.innings_number, row.over) for row in progression] == [(1, 1), (2, 1)]
