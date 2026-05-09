from __future__ import annotations

from datetime import date

from wicketwise.data.schemas import (
    BowlingMatchupRow,
    ExtrasSummaryRow,
    InningsProgressionRow,
    MatchSummary,
    PartnershipRow,
    PhasePerformanceRow,
    PivotCandidateRow,
)
from wicketwise.tools import cricket
from wicketwise.tools.declarations import TOOL_DECLARATIONS


class FakeToolRepository:
    def __init__(
        self,
        *,
        optional_rows: bool = True,
        include_win_probability: bool = False,
    ) -> None:
        self.optional_rows = optional_rows
        self.include_win_probability = include_win_probability

    def get_match_summary(self, match_id: str) -> MatchSummary | None:
        if match_id == "missing":
            return None
        return MatchSummary(
            match_id=match_id,
            team_1="India",
            team_2="Australia",
            winner="India",
            loser="Australia",
            winning_margin="24 runs",
            innings_1_total="205/5 (20 overs)",
            innings_2_total="181/7 (20 overs)",
            venue="St Lucia",
            date=date(2024, 6, 24),
            toss="Australia chose to field",
            player_of_match="Rohit Sharma",
        )

    def get_match_progression(self, match_id: str) -> list[InningsProgressionRow]:
        return [
            InningsProgressionRow(
                match_id=match_id,
                innings_number=1,
                over=1,
                runs=12,
                cumulative=12,
                wickets=0,
                run_rate=12.0,
            )
        ]

    def get_phase_performance(
        self,
        match_id: str,
        innings_number: int,
    ) -> list[PhasePerformanceRow]:
        if not self.optional_rows:
            return []
        return [
            PhasePerformanceRow(
                match_id=match_id,
                innings_number=innings_number,
                phase="powerplay",
                overs="1-6",
                runs=36,
                wickets=2,
                run_rate=6.0,
                boundaries=4,
                sixes=1,
                dot_ball_pct=38.9,
            )
        ]

    def get_partnerships(self, match_id: str, innings_number: int) -> list[PartnershipRow]:
        if not self.optional_rows:
            return []
        return [
            PartnershipRow(
                match_id=match_id,
                innings_number=innings_number,
                wicket_number=1,
                batter_1="David Warner",
                batter_2="Travis Head",
                runs=4,
                balls=3,
                run_rate=8.0,
                contribution_pct=2.2,
            )
        ]

    def get_bowling_matchups(
        self,
        match_id: str,
        innings_number: int,
    ) -> list[BowlingMatchupRow]:
        if not self.optional_rows:
            return []
        return [
            BowlingMatchupRow(
                match_id=match_id,
                innings_number=innings_number,
                bowler="Jasprit Bumrah",
                batter="David Warner",
                balls=6,
                runs_conceded=2,
                wickets=1,
                dot_balls=4,
                economy=2.0,
            )
        ]

    def get_extras_summary(self, match_id: str, innings_number: int) -> list[ExtrasSummaryRow]:
        if not self.optional_rows:
            return []
        return [
            ExtrasSummaryRow(
                match_id=match_id,
                innings_number=innings_number,
                total_extras=5,
                wides=2,
                no_balls=1,
                byes=1,
                leg_byes=1,
                penalty=0,
            )
        ]

    def get_pivot_candidates(self, match_id: str) -> list[PivotCandidateRow]:
        if not self.optional_rows:
            return []
        pivot = PivotCandidateRow(
            match_id=match_id,
            pivot_id="PV-001",
            over_or_ball="1.1",
            innings_number=2,
            actual_event="David Warner dismissed in the first over.",
            state_before="AUS 0/0, chasing 206",
            state_after="AUS 4/1",
            match_control_swing=-15.0,
            pivot_severity=0.6,
            score_pressure_change="Required rate pressure rose immediately.",
            why_it_mattered="The early wicket exposed the middle order.",
            evidence_indicators=["first-over wicket"],
        )
        if self.include_win_probability:
            pivot.win_probability_swing = -0.12
        return [pivot]


def test_each_tool_returns_fixture_backed_structured_output():
    repository = FakeToolRepository()

    assert cricket.get_match_summary("t20-001", repository)["summary"]["winner"] == "India"
    assert cricket.get_innings_progression("t20-001", 1, repository)["rows"][0]["over"] == 1
    phase_result = cricket.get_phase_performance("t20-001", 2, repository)
    partnership_result = cricket.get_partnerships("t20-001", 2, repository)

    assert phase_result["rows"][0]["phase"] == "powerplay"
    assert partnership_result["rows"][0]["batter_1"] == "David Warner"
    assert cricket.get_bowling_matchups("t20-001", 2, repository)["rows"][0]["bowler"]
    assert cricket.get_extras_summary("t20-001", 2, repository)["rows"][0]["total_extras"] == 5
    assert cricket.get_pivot_candidates("t20-001", repository)["rows"][0]["pivot_id"] == "PV-001"


def test_invalid_match_id_returns_explicit_error_object():
    repository = FakeToolRepository()

    result = cricket.get_phase_performance("missing", 1, repository)

    assert result == {
        "error": "Match not found.",
        "match_id": "missing",
        "tool": "get_phase_performance",
    }


def test_missing_optional_data_is_unavailable_not_fabricated():
    repository = FakeToolRepository(optional_rows=False)

    result = cricket.get_bowling_matchups("t20-001", 2, repository)

    assert result["available"] is False
    assert result["rows"] == []


def test_pivot_tool_omits_win_probability_unless_source_provides_it():
    without_probability = cricket.get_pivot_candidates("t20-001", FakeToolRepository())
    with_probability = cricket.get_pivot_candidates(
        "t20-001",
        FakeToolRepository(include_win_probability=True),
    )

    assert "win_probability_swing" not in without_probability["rows"][0]
    assert with_probability["rows"][0]["win_probability_swing"] == -0.12


def test_evidence_preview_collects_both_innings_and_match_level_pivots():
    preview = cricket.build_evidence_preview("t20-001", FakeToolRepository())

    assert [item["innings_number"] for item in preview["innings"]] == [1, 2]
    assert preview["pivot_candidates"]["available"] is True


def test_tool_declarations_are_plain_dicts_with_all_phase_3_tools():
    declaration_names = {declaration["name"] for declaration in TOOL_DECLARATIONS}

    assert declaration_names == {
        "get_match_summary",
        "get_innings_progression",
        "get_phase_performance",
        "get_partnerships",
        "get_bowling_matchups",
        "get_extras_summary",
        "get_pivot_candidates",
    }
