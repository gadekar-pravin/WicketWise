from __future__ import annotations

import json
from datetime import date
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from wicketwise.agent.gemini import (
    _MAX_TOOL_ROUNDS,
    _TOOL_PHASES,
    MAX_GEMINI_TURNS,
    run_gemini_analysis_sync,
)
from wicketwise.agent.loop import run_mock_analysis
from wicketwise.agent.schemas import AnalysisState, FactorAttributionOutput, PlanOutput
from wicketwise.analysis.state import AnalysisStore
from wicketwise.config import Settings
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


def test_mock_loop_populates_interaction_log():
    store = AnalysisStore()
    state = store.create(match_id="t20-001", losing_team="Australia")

    run_mock_analysis(state.analysis_id, FakeAgentRepository(), store)
    completed = store.get(state.analysis_id)

    assert completed is not None
    log = completed.interaction_log
    assert len(log) > 0
    entry_types = {entry.entry_type for entry in log}
    assert {"phase_start", "phase_complete", "tool_call", "tool_result"}.issubset(entry_types)
    assert all(entry.timestamp for entry in log)
    assert log[0].sequence == 1


def test_mock_loop_incremental_saves():
    """Verify store.save() is called more than once during analysis."""

    class SpyStore(AnalysisStore):
        def __init__(self) -> None:
            super().__init__()
            self.save_count = 0

        def save(self, state) -> None:
            self.save_count += 1
            super().save(state)

    spy_store = SpyStore()
    state = spy_store.create(match_id="t20-001", losing_team="Australia")

    run_mock_analysis(state.analysis_id, FakeAgentRepository(), spy_store)

    # At minimum: create(1) + 8 phase saves + final save = 10
    assert spy_store.save_count > 2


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


class FakeGeminiResponse:
    def __init__(
        self,
        text: str = "",
        function_calls: list[SimpleNamespace] | None = None,
    ) -> None:
        self.text = text
        self.function_calls = function_calls or []


class FakeGeminiModels:
    def __init__(self, responses: list[FakeGeminiResponse]) -> None:
        self.responses = responses
        self.calls = []

    def generate_content(self, *, model, contents, config):
        self.calls.append({"model": model, "contents": contents, "config": config})
        if not self.responses:
            raise AssertionError("No fake Gemini response queued.")
        return self.responses.pop(0)


class FakeGeminiClient:
    def __init__(self, responses: list[FakeGeminiResponse]) -> None:
        self.models = FakeGeminiModels(responses)


def test_gemini_loop_records_tool_calls_and_completes():
    client = FakeGeminiClient(
        [
            _text_response(_plan_output()),
            FakeGeminiResponse(function_calls=_successful_tool_calls()),
            _text_response(_evidence_output()),
            _text_response(_judge_output()),
            _text_response(_pivot_output()),
            _text_response(_counterfactual_output()),
            _text_response(_attribution_output()),
            _text_response(_verdict_output()),
            _text_response(_self_check_output()),
        ]
    )

    completed = run_gemini_analysis_sync(
        _analysis_state(),
        FakeAgentRepository(),
        settings=_gemini_settings(),
        client=client,
    )

    assert completed.status == "complete"
    assert {event.event_type for event in completed.trace_events} >= {
        "tool_request",
        "tool_result",
        "model_output",
    }
    assert completed.evidence_ledger
    assert all("rows" not in evidence.model_dump() for evidence in completed.evidence_ledger)
    assert completed.final_verdict is not None
    assert completed.final_verdict.evidence_ids == ["EVID-001"]
    assert completed.self_check is not None
    assert completed.self_check.all_passed is True


def test_gemini_json_repair_validates_corrected_phase_output():
    client = FakeGeminiClient(
        [
            FakeGeminiResponse(text="not json"),
            _text_response(_plan_output()),
        ]
    )

    completed = run_gemini_analysis_sync(
        _analysis_state(),
        FakeAgentRepository(),
        settings=_gemini_settings(),
        client=client,
        max_turns=2,
    )

    assert completed.status == "failed"
    assert any("JSON repair requested" in event.summary for event in completed.trace_events)
    assert any(
        event.phase == "plan" and event.event_type == "model_output"
        for event in completed.trace_events
    )
    assert completed.error == "Gemini analysis exceeded the max turn limit."


def test_gemini_tool_failure_stays_out_of_evidence_ledger():
    client = FakeGeminiClient(
        [
            _text_response(_plan_output()),
            FakeGeminiResponse(
                function_calls=[
                    SimpleNamespace(
                        name="get_phase_performance",
                        args={"match_id": "missing", "innings_number": 2},
                    )
                ]
            ),
            _text_response(_evidence_output()),
        ]
    )

    completed = run_gemini_analysis_sync(
        _analysis_state(),
        FakeAgentRepository(),
        settings=_gemini_settings(),
        client=client,
        max_turns=3,
    )

    assert completed.status == "failed"
    assert completed.evidence_ledger == []
    assert any(event.event_type == "fallback" for event in completed.trace_events)
    assert any("Match not found." in event.summary for event in completed.trace_events)


def test_gemini_max_turn_stop_marks_analysis_failed():
    client = FakeGeminiClient([])

    completed = run_gemini_analysis_sync(
        _analysis_state(),
        FakeAgentRepository(),
        settings=_gemini_settings(),
        client=client,
        max_turns=0,
    )

    assert completed.status == "failed"
    assert completed.error == "Gemini analysis exceeded the max turn limit."
    assert completed.trace_events[-1].event_type == "fallback"


def test_gemini_live_mode_requires_api_key_without_injected_client():
    completed = run_gemini_analysis_sync(
        _analysis_state(),
        FakeAgentRepository(),
        settings=Settings(analysis_mode="gemini", gemini_api_key=None),
    )

    assert completed.status == "failed"
    assert completed.error == "GEMINI_API_KEY is required when ANALYSIS_MODE=gemini."


def _analysis_state() -> AnalysisState:
    return AnalysisState(
        analysis_id="analysis-001",
        match_id="t20-001",
        losing_team="Australia",
        status="running",
    )


def _gemini_settings() -> Settings:
    return Settings(
        analysis_mode="gemini",
        gemini_api_key="test-key",
        gemini_model="test-gemini-model",
    )


def _text_response(payload: dict) -> FakeGeminiResponse:
    return FakeGeminiResponse(text=json.dumps(payload))


def _successful_tool_calls() -> list[SimpleNamespace]:
    return [
        SimpleNamespace(
            name="get_phase_performance",
            args={"match_id": "t20-001", "innings_number": 2},
        ),
        SimpleNamespace(
            name="get_partnerships",
            args={"match_id": "t20-001", "innings_number": 2},
        ),
        SimpleNamespace(
            name="get_bowling_matchups",
            args={"match_id": "t20-001", "innings_number": 2},
        ),
        SimpleNamespace(
            name="get_extras_summary",
            args={"match_id": "t20-001", "innings_number": 2},
        ),
        SimpleNamespace(name="get_pivot_candidates", args={"match_id": "t20-001"}),
    ]


def _plan_output() -> dict:
    hypotheses = [
        "Powerplay collapse",
        "Middle-over squeeze",
        "Partnership breakdown",
        "Bowling matchup dominance",
        "Extras cost",
    ]
    return {
        "phase": "plan",
        "reasoning_type": "planning",
        "hypotheses": hypotheses,
        "investigation_order": hypotheses,
        "planned_tools": [
            "get_phase_performance",
            "get_partnerships",
            "get_bowling_matchups",
            "get_extras_summary",
            "get_pivot_candidates",
        ],
        "summary": "Plan five evidence-backed hypotheses.",
    }


def _evidence_output() -> dict:
    return {
        "phase": "evidence",
        "reasoning_type": "lookup",
        "summary": "Tool results are ready for evidence normalization.",
    }


def _judge_output() -> dict:
    return {
        "phase": "judge",
        "reasoning_type": "causal_analysis",
        "judgments": [
            {
                "hypothesis": "Powerplay collapse",
                "status": "supported",
                "confidence": 0.82,
                "evidence_ids": ["EVID-001"],
                "explanation": "Powerplay evidence supports the claim.",
            },
            {
                "hypothesis": "Middle-over squeeze",
                "status": "supported",
                "confidence": 0.74,
                "evidence_ids": ["EVID-002"],
                "explanation": "Middle-over evidence supports the claim.",
            },
            {
                "hypothesis": "Partnership breakdown",
                "status": "supported",
                "confidence": 0.7,
                "evidence_ids": ["EVID-003"],
                "explanation": "Partnership evidence supports the claim.",
            },
            {
                "hypothesis": "Bowling matchup dominance",
                "status": "supported",
                "confidence": 0.68,
                "evidence_ids": ["EVID-004"],
                "explanation": "Matchup evidence supports the claim.",
            },
            {
                "hypothesis": "Extras cost",
                "status": "supported",
                "confidence": 0.6,
                "evidence_ids": ["EVID-005"],
                "explanation": "Extras evidence supports the claim.",
            },
        ],
        "summary": "Five hypotheses judged.",
    }


def _pivot_output() -> dict:
    return {
        "phase": "pivot",
        "reasoning_type": "causal_analysis",
        "pivots": [
            {
                "event": "David Warner dismissed in the first over.",
                "innings_number": 2,
                "over_or_ball": "1.1",
                "metric_name": "match_control_swing",
                "metric_value": -15.0,
                "explanation": "The early wicket shifted control.",
                "evidence_ids": ["EVID-006"],
            }
        ],
        "summary": "Pivot reviewed.",
    }


def _counterfactual_output() -> dict:
    return {
        "phase": "counterfactual",
        "reasoning_type": "counterfactual",
        "counterfactuals": [
            {
                "scenario": "If Australia had protected the powerplay.",
                "estimate": "The chase would likely have lasted deeper.",
                "evidence_ids": ["EVID-001"],
            }
        ],
        "summary": "Counterfactual estimated.",
    }


def _attribution_output() -> dict:
    return {
        "phase": "attribution",
        "reasoning_type": "arithmetic",
        "factors": [
            {
                "name": "Powerplay collapse",
                "percentage": 100,
                "evidence_ids": ["EVID-001"],
            }
        ],
        "total_pct": 100,
    }


def _verdict_output() -> dict:
    return {
        "phase": "verdict",
        "reasoning_type": "synthesis",
        "headline": "Australia's loss traces to the powerplay collapse.",
        "short_verdict": "The decisive factor was the opening pressure.",
        "detailed_explanation": "The verdict cites normalized evidence EVID-001.",
        "main_cause": "Powerplay collapse",
        "secondary_causes": [],
        "pivot_summary": "The first-over wicket shifted control.",
        "confidence": "high",
        "evidence_ids": ["EVID-001"],
    }


def _self_check_output() -> dict:
    return {
        "phase": "self_check",
        "reasoning_type": "verification",
        "checks": [
            {
                "name": "Evidence separation",
                "status": "pass",
                "detail": "Tool results stayed out of the ledger.",
            },
            {
                "name": "Attribution total",
                "status": "pass",
                "detail": "Attribution sums to 100.",
            },
            {
                "name": "Verdict citations",
                "status": "pass",
                "detail": "Verdict cites evidence IDs.",
            },
        ],
        "all_passed": True,
        "issues_found": [],
    }


def test_tool_phases_constant_only_includes_evidence():
    assert _TOOL_PHASES == frozenset({"evidence"})


def test_max_gemini_turns_lowered_to_40():
    assert MAX_GEMINI_TURNS == 40


def test_gemini_tools_only_passed_during_evidence_phase():
    """Non-evidence phases must not receive tool declarations."""
    client = FakeGeminiClient(
        [
            _text_response(_plan_output()),
            FakeGeminiResponse(function_calls=_successful_tool_calls()),
            _text_response(_evidence_output()),
            _text_response(_judge_output()),
            _text_response(_pivot_output()),
            _text_response(_counterfactual_output()),
            _text_response(_attribution_output()),
            _text_response(_verdict_output()),
            _text_response(_self_check_output()),
        ]
    )

    completed = run_gemini_analysis_sync(
        _analysis_state(),
        FakeAgentRepository(),
        settings=_gemini_settings(),
        client=client,
    )

    assert completed.status == "complete"

    calls = client.models.calls
    assert len(calls) == 9

    # Call order: plan(0), evidence(1,2), judge(3), pivot(4),
    # counterfactual(5), attribution(6), verdict(7), self_check(8).
    evidence_indices = {1, 2}
    for i, call in enumerate(calls):
        config = call["config"]
        if i in evidence_indices:
            assert config.tools, f"Call {i} (evidence) should include tools"
        else:
            assert config.tools is None, (
                f"Call {i} (non-evidence) should omit tools entirely, got {config.tools!r}"
            )


def test_tool_round_cap_disables_tools_after_max_rounds():
    """After _MAX_TOOL_ROUNDS tool-call rounds, the next generate call must omit tools."""
    # Build _MAX_TOOL_ROUNDS tool-call responses, then a text response for evidence.
    responses: list[FakeGeminiResponse] = [_text_response(_plan_output())]
    for _ in range(_MAX_TOOL_ROUNDS):
        responses.append(
            FakeGeminiResponse(
                function_calls=[
                    SimpleNamespace(
                        name="get_phase_performance",
                        args={"match_id": "t20-001", "innings_number": 2},
                    )
                ]
            )
        )
    # After the cap, the next call should have tools disabled; model returns text.
    responses.append(_text_response(_evidence_output()))
    # Remaining phases.
    responses.extend(
        [
            _text_response(_judge_output()),
            _text_response(_pivot_output()),
            _text_response(_counterfactual_output()),
            _text_response(_attribution_output()),
            _text_response(_verdict_output()),
            _text_response(_self_check_output()),
        ]
    )

    client = FakeGeminiClient(responses)

    completed = run_gemini_analysis_sync(
        _analysis_state(),
        FakeAgentRepository(),
        settings=_gemini_settings(),
        client=client,
        max_turns=50,
    )

    assert completed.status == "complete"

    # Verify the call right after the cap (index 1 + _MAX_TOOL_ROUNDS) has tools disabled.
    calls = client.models.calls
    cap_call_index = 1 + _MAX_TOOL_ROUNDS  # plan(0), then _MAX_TOOL_ROUNDS tool rounds, then this
    assert calls[cap_call_index]["config"].tools is None, (
        f"Call at index {cap_call_index} (after tool cap) should omit tools"
    )
