from __future__ import annotations

from datetime import date
from typing import Any

from wicketwise.data.repository import BigQueryMatchRepository
from wicketwise.data.schemas import (
    BowlingMatchupRow,
    ExtrasSummaryRow,
    InningsProgressionRow,
    MatchLibraryRow,
    MatchSummary,
    PartnershipRow,
    PhasePerformanceRow,
    PivotCandidateRow,
)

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

PHASE_ROW = {
    "match_id": "t20-001",
    "innings_number": 2,
    "phase": "powerplay",
    "overs": "1-6",
    "runs": 36,
    "wickets": 2,
    "run_rate": 6.0,
    "boundaries": 4,
    "sixes": 1,
    "dot_ball_pct": 38.9,
}

PARTNERSHIP_ROW = {
    "match_id": "t20-001",
    "innings_number": 2,
    "wicket_number": 1,
    "batter_1": "David Warner",
    "batter_2": "Travis Head",
    "runs": 4,
    "balls": 3,
    "run_rate": 8.0,
    "contribution_pct": 2.2,
}

BOWLING_MATCHUP_ROW = {
    "match_id": "t20-001",
    "innings_number": 2,
    "bowler": "Jasprit Bumrah",
    "batter": "David Warner",
    "balls": 6,
    "runs_conceded": 2,
    "wickets": 1,
    "dot_balls": 4,
    "economy": 2.0,
}

EXTRAS_ROW = {
    "match_id": "t20-001",
    "innings_number": 2,
    "total_extras": 5,
    "wides": 2,
    "no_balls": 1,
    "byes": 1,
    "leg_byes": 1,
    "penalty": 0,
}

PIVOT_ROW = {
    "match_id": "t20-001",
    "pivot_id": "PV-001",
    "over_or_ball": "1.1",
    "innings_number": 2,
    "actual_event": "David Warner dismissed in the first over.",
    "state_before": "AUS 0/0, chasing 206",
    "state_after": "AUS 4/1",
    "match_control_swing": -15.0,
    "pivot_severity": 0.6,
    "score_pressure_change": "Required rate pressure rose immediately.",
    "why_it_mattered": "The early wicket exposed the middle order.",
    "evidence_indicators": ["first-over wicket"],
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
        if "FROM phase_stats_table" in sql:
            return [PHASE_ROW]
        if "FROM partnerships_table" in sql:
            return [PARTNERSHIP_ROW]
        if "FROM bowling_matchups_table" in sql:
            return [BOWLING_MATCHUP_ROW]
        if "FROM extras_table" in sql:
            return [EXTRAS_ROW]
        if "FROM pivot_candidates_table" in sql:
            return [PIVOT_ROW]
        raise AssertionError(f"Unexpected SQL: {sql}")


def make_repository(query_client: FakeQueryClient | None = None) -> BigQueryMatchRepository:
    return BigQueryMatchRepository(
        query_client or FakeQueryClient(),
        "matches_table",
        "progression_table",
        "phase_stats_table",
        "partnerships_table",
        "bowling_matchups_table",
        "extras_table",
        "pivot_candidates_table",
    )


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
    phase = PhasePerformanceRow.model_validate(PHASE_ROW)
    partnership = PartnershipRow.model_validate(PARTNERSHIP_ROW)
    bowling_matchup = BowlingMatchupRow.model_validate(BOWLING_MATCHUP_ROW)
    extras = ExtrasSummaryRow.model_validate(EXTRAS_ROW)
    pivot = PivotCandidateRow.model_validate(PIVOT_ROW)

    assert match.match_id == "t20-001"
    assert match.storyline_tags == ["powerplay", "middle_overs"]
    assert summary.innings_1_total == "205/5 (20 overs)"
    assert progression.cumulative == 12
    assert phase.phase == "powerplay"
    assert partnership.wicket_number == 1
    assert bowling_matchup.economy == 2.0
    assert extras.total_extras == 5
    assert pivot.evidence_indicators == ["first-over wicket"]


def test_repository_lists_curated_matches():
    query_client = FakeQueryClient()
    repository = make_repository(query_client)

    matches = repository.list_matches()

    assert [match.match_id for match in matches] == ["t20-001"]
    assert "ORDER BY date DESC" in query_client.calls[0][0]


def test_repository_returns_match_summary_or_none():
    repository = make_repository()

    assert repository.get_match_summary("t20-001") is not None
    assert repository.get_match_summary("missing") is None


def test_repository_returns_ordered_match_progression():
    repository = make_repository()

    progression = repository.get_match_progression("t20-001")

    assert [(row.innings_number, row.over) for row in progression] == [(1, 1), (2, 1)]


def test_repository_returns_phase_performance_for_innings():
    query_client = FakeQueryClient()
    repository = make_repository(query_client)

    rows = repository.get_phase_performance("t20-001", 2)

    assert rows[0].phase == "powerplay"
    assert "FROM phase_stats_table" in query_client.calls[-1][0]
    assert query_client.calls[-1][1] == {"match_id": "t20-001", "innings_number": 2}


def test_repository_returns_partnerships_for_innings():
    repository = make_repository()

    rows = repository.get_partnerships("t20-001", 2)

    assert rows[0].batter_1 == "David Warner"


def test_repository_returns_bowling_matchups_for_innings():
    repository = make_repository()

    rows = repository.get_bowling_matchups("t20-001", 2)

    assert rows[0].bowler == "Jasprit Bumrah"


def test_repository_returns_extras_summary_for_innings():
    repository = make_repository()

    rows = repository.get_extras_summary("t20-001", 2)

    assert rows[0].total_extras == 5


def test_repository_returns_pivot_candidates_for_match():
    repository = make_repository()

    rows = repository.get_pivot_candidates("t20-001")

    assert rows[0].pivot_id == "PV-001"
