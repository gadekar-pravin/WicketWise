from __future__ import annotations

from datetime import date

import pytest
from pydantic import ValidationError

from wicketwise.agent.loop import run_mock_analysis
from wicketwise.agent.schemas import FactorAttributionOutput, PlanOutput
from wicketwise.analysis.state import AnalysisStore
from wicketwise.data.schemas import (
    BowlingMatchupRow,
    ExtrasSummaryRow,
    InningsProgressionRow,
    MatchSummary,
    PartnershipRow,
    PhasePerformanceRow,
    PivotCandidateRow,
)


class FakeAgentRepository:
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
                innings_number=2,
                over=1,
                runs=8,
                cumulative=8,
                wickets=1,
                run_rate=8.0,
            )
        ]

    def get_phase_performance(
        self,
        match_id: str,
        innings_number: int,
    ) -> list[PhasePerformanceRow]:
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
            ),
            PhasePerformanceRow(
                match_id=match_id,
                innings_number=innings_number,
                phase="middle",
                overs="7-15",
                runs=78,
                wickets=3,
                run_rate=8.67,
                boundaries=7,
                sixes=2,
                dot_ball_pct=31.1,
            ),
        ]

    def get_partnerships(self, match_id: str, innings_number: int) -> list[PartnershipRow]:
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
        return [
            PivotCandidateRow(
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
        ]


def test_phase_output_schemas_require_phase_and_reasoning_type():
    with pytest.raises(ValidationError):
        PlanOutput.model_validate(
            {
                "hypotheses": ["Powerplay collapse"],
                "investigation_order": ["Powerplay collapse"],
                "planned_tools": ["get_phase_performance"],
                "summary": "Missing required phase metadata.",
            }
        )


def test_attribution_schema_requires_percentages_to_sum_to_100():
    with pytest.raises(ValidationError):
        FactorAttributionOutput.model_validate(
            {
                "phase": "attribution",
                "reasoning_type": "arithmetic",
                "factors": [
                    {
                        "name": "Powerplay collapse",
                        "percentage": 80,
                        "evidence_ids": ["EVID-001"],
                    }
                ],
                "total_pct": 80,
            }
        )


def test_mock_loop_completes_from_running_state():
    store = AnalysisStore()
    state = store.create(match_id="t20-001", losing_team="Australia")

    assert state.status == "running"

    run_mock_analysis(state.analysis_id, FakeAgentRepository(), store)
    completed = store.get(state.analysis_id)

    assert completed is not None
    assert completed.status == "complete"


def test_mock_loop_keeps_raw_tool_results_out_of_evidence_ledger():
    store = AnalysisStore()
    state = store.create(match_id="t20-001", losing_team="Australia")

    run_mock_analysis(state.analysis_id, FakeAgentRepository(), store)
    completed = store.get(state.analysis_id)

    assert completed is not None
    assert completed.evidence_ledger
    assert all("rows" not in evidence.model_dump() for evidence in completed.evidence_ledger)
    assert {event.event_type for event in completed.trace_events} >= {
        "tool_request",
        "tool_result",
    }


def test_mock_loop_outputs_required_judgments_and_citations():
    store = AnalysisStore()
    state = store.create(match_id="t20-001", losing_team="Australia")

    run_mock_analysis(state.analysis_id, FakeAgentRepository(), store)
    completed = store.get(state.analysis_id)

    assert completed is not None
    assert len(completed.hypotheses) >= 5
    assert [event.phase for event in completed.trace_events if event.event_type == "model_output"][
        -4:
    ] == [
        "counterfactual",
        "attribution",
        "verdict",
        "self_check",
    ]
    assert completed.factor_attribution is not None
    assert completed.factor_attribution.total_pct == 100
    assert completed.final_verdict is not None
    assert completed.final_verdict.evidence_ids
    assert completed.self_check is not None
    assert completed.self_check.all_passed is True
