from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from wicketwise.agent.schemas import (
    AgentEvent,
    AnalysisState,
    AttributionFactor,
    CounterfactualEstimate,
    EvidenceObject,
    FactorAttributionOutput,
    FinalVerdict,
    HypothesisJudgment,
    LogEntry,
    LogEntryType,
    PivotMoment,
    PlanOutput,
    SelfCheckItem,
    SelfCheckOutput,
)
from wicketwise.analysis.state import AnalysisStore
from wicketwise.tools import cricket
from wicketwise.tools.cricket import CricketDataRepository

HYPOTHESIS_TAXONOMY = [
    "powerplay_collapse",
    "top_order_failure",
    "middle_over_squeeze",
    "death_over_failure",
    "partnership_breakdown",
    "bowling_matchup_dominance",
    "extras_cost",
    "close_chase",
    "toss_factor",
    "finisher_heroics",
]

HYPOTHESIS_LABELS = {
    "powerplay_collapse": "Powerplay collapse",
    "top_order_failure": "Top-order failure",
    "middle_over_squeeze": "Middle-over squeeze",
    "death_over_failure": "Death-over failure",
    "partnership_breakdown": "Partnership breakdown",
    "bowling_matchup_dominance": "Bowling matchup dominance",
    "extras_cost": "Extras cost",
    "close_chase": "Close chase pressure",
    "toss_factor": "Toss factor",
    "finisher_heroics": "Finisher heroics",
}


def run_mock_analysis(
    analysis_id: str,
    repository: CricketDataRepository,
    store: AnalysisStore,
) -> None:
    """Run the deterministic Phase 4 mock agent and persist the final state."""
    state = store.get(analysis_id)
    if state is None:
        return

    try:
        state.status = "running"
        _run_mock_analysis_in_place(state, repository, store=store)
        state.status = "complete"
    except Exception as exc:  # pragma: no cover - defensive boundary for background tasks
        state.status = "failed"
        state.error = str(exc)
        _append_event(
            state,
            phase="self_check",
            reasoning_type="fallback",
            event_type="fallback",
            summary=f"Analysis failed: {exc}",
        )
    finally:
        store.save(state)


def run_mock_analysis_sync(
    state: AnalysisState,
    repository: CricketDataRepository,
) -> AnalysisState:
    """Test-friendly synchronous runner that returns the completed state."""
    working_state = state.model_copy(deep=True)
    working_state.status = "running"
    _run_mock_analysis_in_place(working_state, repository)
    working_state.status = "complete"
    return working_state


def _run_mock_analysis_in_place(
    state: AnalysisState,
    repository: CricketDataRepository,
    store: AnalysisStore | None = None,
) -> None:
    def _save() -> None:
        if store:
            store.save(state)

    # --- Plan phase ---
    _append_log(state, phase="plan", entry_type="phase_start", summary="Starting plan phase.")
    losing_innings = _derive_losing_innings(state.match_id, state.losing_team, repository)
    hypotheses = [HYPOTHESIS_LABELS[key] for key in HYPOTHESIS_TAXONOMY[:5]]
    plan = PlanOutput(
        phase="plan",
        reasoning_type="planning",
        hypotheses=hypotheses,
        investigation_order=hypotheses,
        planned_tools=[
            "get_phase_performance",
            "get_partnerships",
            "get_bowling_matchups",
            "get_extras_summary",
            "get_pivot_candidates",
        ],
        summary=f"Selected five deterministic hypotheses for {state.losing_team}.",
    )
    _append_event(
        state,
        phase=plan.phase,
        reasoning_type=plan.reasoning_type,
        event_type="model_output",
        summary=plan.summary,
    )
    _append_log(state, phase="plan", entry_type="phase_complete", summary="Plan phase complete.")
    _save()

    # --- Evidence phase ---
    _append_log(
        state, phase="evidence", entry_type="phase_start", summary="Starting evidence collection."
    )
    tool_results = {
        "phase": _call_tool(
            state,
            "get_phase_performance",
            lambda: cricket.get_phase_performance(state.match_id, losing_innings, repository),
        ),
        "partnerships": _call_tool(
            state,
            "get_partnerships",
            lambda: cricket.get_partnerships(state.match_id, losing_innings, repository),
        ),
        "matchups": _call_tool(
            state,
            "get_bowling_matchups",
            lambda: cricket.get_bowling_matchups(state.match_id, losing_innings, repository),
        ),
        "extras": _call_tool(
            state,
            "get_extras_summary",
            lambda: cricket.get_extras_summary(state.match_id, losing_innings, repository),
        ),
        "pivots": _call_tool(
            state,
            "get_pivot_candidates",
            lambda: cricket.get_pivot_candidates(state.match_id, repository),
        ),
    }

    evidence = _normalize_evidence(state, tool_results, state.losing_team)
    state.evidence_ledger.extend(evidence)
    _append_log(
        state,
        phase="evidence",
        entry_type="phase_complete",
        summary=f"Evidence phase complete. {len(evidence)} evidence row(s) normalized.",
    )
    _save()

    # --- Judge phase ---
    _append_log(
        state, phase="judge", entry_type="phase_start", summary="Starting hypothesis judgments."
    )
    state.hypotheses.extend(_build_hypothesis_judgments(hypotheses, evidence))
    for judgment in state.hypotheses:
        _append_event(
            state,
            phase="judge",
            reasoning_type="causal_analysis",
            event_type="model_output",
            summary=f"{judgment.hypothesis}: {judgment.status} at {judgment.confidence:.0%}.",
            evidence_id=judgment.evidence_ids[0] if judgment.evidence_ids else None,
        )
    _append_log(state, phase="judge", entry_type="phase_complete", summary="Judge phase complete.")
    _save()

    # --- Pivot phase ---
    _append_log(state, phase="pivot", entry_type="phase_start", summary="Starting pivot analysis.")
    state.pivot_moments.extend(_build_pivots(tool_results["pivots"], evidence))
    for pivot in state.pivot_moments:
        _append_event(
            state,
            phase="pivot",
            reasoning_type="causal_analysis",
            event_type="model_output",
            summary=f"Reviewed pivot at {pivot.over_or_ball}: {pivot.event}",
            evidence_id=pivot.evidence_ids[0] if pivot.evidence_ids else None,
        )
    _append_log(state, phase="pivot", entry_type="phase_complete", summary="Pivot phase complete.")
    _save()

    # --- Counterfactual phase ---
    _append_log(
        state,
        phase="counterfactual",
        entry_type="phase_start",
        summary="Starting counterfactual estimates.",
    )
    state.counterfactuals.extend(_build_counterfactuals(state.losing_team, evidence))
    for counterfactual in state.counterfactuals:
        _append_event(
            state,
            phase="counterfactual",
            reasoning_type="counterfactual",
            event_type="model_output",
            summary=counterfactual.scenario,
            evidence_id=counterfactual.evidence_ids[0] if counterfactual.evidence_ids else None,
        )
    _append_log(
        state,
        phase="counterfactual",
        entry_type="phase_complete",
        summary="Counterfactual phase complete.",
    )
    _save()

    # --- Attribution phase ---
    _append_log(
        state,
        phase="attribution",
        entry_type="phase_start",
        summary="Starting factor attribution.",
    )
    state.factor_attribution = _build_attribution(state.hypotheses)
    _append_event(
        state,
        phase="attribution",
        reasoning_type="arithmetic",
        event_type="model_output",
        summary="Assigned supported factors to a 100% attribution total.",
    )
    _append_log(
        state,
        phase="attribution",
        entry_type="phase_complete",
        summary="Attribution phase complete.",
    )
    _save()

    # --- Verdict phase ---
    _append_log(
        state, phase="verdict", entry_type="phase_start", summary="Starting verdict synthesis."
    )
    state.final_verdict = _build_verdict(state, evidence)
    _mark_verdict_evidence(state)
    _append_event(
        state,
        phase="verdict",
        reasoning_type="synthesis",
        event_type="model_output",
        summary=state.final_verdict.headline,
        evidence_id=state.final_verdict.evidence_ids[0],
    )
    _append_log(
        state, phase="verdict", entry_type="phase_complete", summary="Verdict phase complete."
    )
    _save()

    # --- Self-check phase ---
    _append_log(
        state, phase="self_check", entry_type="phase_start", summary="Starting self-check."
    )
    state.self_check = _build_self_check(state)
    _append_event(
        state,
        phase="self_check",
        reasoning_type="verification",
        event_type="model_output",
        summary="Self-check completed for evidence citations and attribution totals.",
    )
    _append_log(
        state, phase="self_check", entry_type="phase_complete", summary="Self-check complete."
    )
    _save()


def _derive_losing_innings(
    match_id: str,
    losing_team: str,
    repository: CricketDataRepository,
) -> int:
    summary = repository.get_match_summary(match_id)
    if summary is None:
        return 2
    if summary.team_1 == losing_team:
        return 1
    if summary.team_2 == losing_team:
        return 2
    return 2


def _call_tool(
    state: AnalysisState,
    tool_name: str,
    call: Callable[[], dict[str, Any]],
) -> dict[str, Any]:
    _append_event(
        state,
        phase="evidence",
        reasoning_type="lookup",
        event_type="tool_request",
        summary=f"Calling {tool_name} for {state.losing_team}.",
        tool_name=tool_name,
    )
    _append_log(
        state,
        phase="evidence",
        entry_type="tool_call",
        summary=f"Calling {tool_name}.",
        tool_name=tool_name,
        tool_args={"match_id": state.match_id, "losing_team": state.losing_team},
    )
    result = call()
    if "error" in result:
        _append_event(
            state,
            phase="evidence",
            reasoning_type="fallback",
            event_type="fallback",
            summary=f"{tool_name} returned unavailable data: {result['error']}",
            tool_name=tool_name,
        )
        _append_log(
            state,
            phase="evidence",
            entry_type="error",
            summary=f"{tool_name} error: {result['error']}",
            tool_name=tool_name,
        )
        return result

    row_count = len(result.get("rows", []))
    _append_event(
        state,
        phase="evidence",
        reasoning_type="lookup",
        event_type="tool_result",
        summary=f"{tool_name} returned {row_count} row(s).",
        tool_name=tool_name,
    )
    _append_log(
        state,
        phase="evidence",
        entry_type="tool_result",
        summary=f"{tool_name} returned {row_count} row(s).",
        tool_name=tool_name,
    )
    return result


def _normalize_evidence(
    state: AnalysisState,
    tool_results: dict[str, dict[str, Any]],
    losing_team: str,
) -> list[EvidenceObject]:
    rows: list[EvidenceObject] = []

    phase_rows = tool_results["phase"].get("rows", [])
    if phase_rows:
        powerplay = _find_row(phase_rows, "phase", "powerplay") or phase_rows[0]
        rows.append(
            _evidence(
                rows,
                "get_phase_performance",
                f"{losing_team} lost ground in the powerplay.",
                (
                    f"{powerplay['runs']}/{powerplay['wickets']} in overs "
                    f"{powerplay['overs']}, run rate {powerplay['run_rate']}."
                ),
                "Powerplay collapse",
            )
        )
        middle = _find_row(phase_rows, "phase", "middle")
        if middle is not None:
            rows.append(
                _evidence(
                    rows,
                    "get_phase_performance",
                    f"{losing_team} could not fully repair the chase in the middle overs.",
                    (
                        f"{middle['runs']}/{middle['wickets']} in overs "
                        f"{middle['overs']}, dot-ball rate {middle['dot_ball_pct']}%."
                    ),
                    "Middle-over squeeze",
                )
            )

    partnership_rows = tool_results["partnerships"].get("rows", [])
    if partnership_rows:
        first = partnership_rows[0]
        rows.append(
            _evidence(
                rows,
                "get_partnerships",
                f"{losing_team} lacked a stabilizing early partnership.",
                (
                    f"{first['batter_1']} and {first['batter_2']} added "
                    f"{first['runs']} from {first['balls']} balls for "
                    f"wicket {first['wicket_number']}."
                ),
                "Partnership breakdown",
            )
        )

    matchup_rows = tool_results["matchups"].get("rows", [])
    if matchup_rows:
        matchup = matchup_rows[0]
        rows.append(
            _evidence(
                rows,
                "get_bowling_matchups",
                "A bowling matchup created measurable pressure.",
                (
                    f"{matchup['bowler']} to {matchup['batter']}: "
                    f"{matchup['balls']} balls, {matchup['runs_conceded']} runs, "
                    f"{matchup['wickets']} wickets, {matchup['dot_balls']} dots."
                ),
                "Bowling matchup dominance",
            )
        )

    extras_rows = tool_results["extras"].get("rows", [])
    if extras_rows:
        extras = extras_rows[0]
        rows.append(
            _evidence(
                rows,
                "get_extras_summary",
                f"{losing_team}'s extras profile added avoidable pressure.",
                (
                    f"{extras['total_extras']} total extras: {extras['wides']} wides, "
                    f"{extras['no_balls']} no-balls, {extras['byes']} byes, "
                    f"{extras['leg_byes']} leg-byes."
                ),
                "Extras cost",
            )
        )

    pivot_rows = tool_results["pivots"].get("rows", [])
    if pivot_rows:
        pivot = pivot_rows[0]
        rows.append(
            _evidence(
                rows,
                "get_pivot_candidates",
                "A precomputed pivot sharply changed match control.",
                (
                    f"{pivot['over_or_ball']}: {pivot['actual_event']} "
                    f"Control swing {pivot['match_control_swing']}, "
                    f"severity {pivot['pivot_severity']}."
                ),
                "Death-over failure",
            )
        )

    if not rows:
        _append_event(
            state,
            phase="evidence",
            reasoning_type="fallback",
            event_type="fallback",
            summary="No successful tool rows were available for normalized evidence.",
        )
    return rows


def _evidence(
    existing: list[EvidenceObject],
    source_tool: str,
    claim: str,
    data_summary: str,
    hypothesis: str,
) -> EvidenceObject:
    return EvidenceObject(
        evidence_id=f"EVID-{len(existing) + 1:03d}",
        source_tool=source_tool,
        claim=claim,
        data_summary=data_summary,
        confidence="high",
        hypothesis=hypothesis,
    )


def _build_hypothesis_judgments(
    hypotheses: list[str],
    evidence: list[EvidenceObject],
) -> list[HypothesisJudgment]:
    judgments = []
    for hypothesis in hypotheses:
        matches = [item.evidence_id for item in evidence if item.hypothesis == hypothesis]
        judgments.append(
            HypothesisJudgment(
                hypothesis=hypothesis,
                status="supported" if matches else "unknown",
                confidence=0.82 if matches else 0.25,
                evidence_ids=matches,
                explanation=(
                    f"{hypothesis} is supported by normalized evidence {', '.join(matches)}."
                    if matches
                    else (
                        f"{hypothesis} remains uncertain because no direct tool row was available."
                    )
                ),
            )
        )
    return judgments


def _build_pivots(
    pivot_result: dict[str, Any],
    evidence: list[EvidenceObject],
) -> list[PivotMoment]:
    pivot_evidence = [
        item.evidence_id for item in evidence if item.source_tool == "get_pivot_candidates"
    ]
    moments = []
    for pivot in pivot_result.get("rows", [])[:3]:
        moments.append(
            PivotMoment(
                event=pivot["actual_event"],
                innings_number=pivot["innings_number"],
                over_or_ball=pivot["over_or_ball"],
                metric_name="match_control_swing",
                metric_value=pivot["match_control_swing"],
                explanation=pivot["why_it_mattered"],
                evidence_ids=pivot_evidence,
            )
        )
    return moments


def _build_counterfactuals(
    losing_team: str,
    evidence: list[EvidenceObject],
) -> list[CounterfactualEstimate]:
    evidence_ids = [item.evidence_id for item in evidence[:2]]
    return [
        CounterfactualEstimate(
            scenario=f"If {losing_team} had reduced the biggest pressure phase.",
            estimate="The chase would likely have stayed alive deeper into the final phase.",
            evidence_ids=evidence_ids,
        ),
        CounterfactualEstimate(
            scenario=f"If {losing_team} had neutralized the key matchup.",
            estimate="The margin for error would have improved, but the estimate is bounded.",
            evidence_ids=[item.evidence_id for item in evidence[2:4]] or evidence_ids,
        ),
    ]


def _build_attribution(judgments: list[HypothesisJudgment]) -> FactorAttributionOutput:
    supported = [judgment for judgment in judgments if judgment.status == "supported"]
    if not supported:
        supported = judgments[:1]
    base = 100 // len(supported)
    remainder = 100 - (base * len(supported))
    factors = [
        AttributionFactor(
            name=judgment.hypothesis,
            percentage=base + (remainder if index == 0 else 0),
            evidence_ids=judgment.evidence_ids,
        )
        for index, judgment in enumerate(supported)
    ]
    return FactorAttributionOutput(factors=factors, total_pct=100)


def _build_verdict(
    state: AnalysisState,
    evidence: list[EvidenceObject],
) -> FinalVerdict:
    cited_ids = [item.evidence_id for item in evidence[:5]]
    main_cause = (
        state.factor_attribution.factors[0].name if state.factor_attribution else "Unknown"
    )
    secondary = [
        factor.name
        for factor in (state.factor_attribution.factors[1:] if state.factor_attribution else [])
    ]
    pivot_summary = (
        state.pivot_moments[0].explanation
        if state.pivot_moments
        else "No precomputed pivot was available."
    )
    return FinalVerdict(
        headline=f"{state.losing_team}'s loss traces to {main_cause.lower()}.",
        short_verdict=(
            f"The deterministic mock analysis found {main_cause.lower()} as the leading "
            f"explanation, backed by curated tool evidence."
        ),
        detailed_explanation=(
            "The verdict uses only normalized evidence IDs from successful cricket tools: "
            f"{', '.join(cited_ids)}."
        ),
        main_cause=main_cause,
        secondary_causes=secondary,
        pivot_summary=pivot_summary,
        confidence="high" if len(cited_ids) >= 3 else "medium",
        evidence_ids=cited_ids,
    )


def _build_self_check(state: AnalysisState) -> SelfCheckOutput:
    checks = [
        SelfCheckItem(
            name="Evidence separation",
            status="pass",
            detail="Raw tool requests/results are trace events; ledger rows are normalized.",
        ),
        SelfCheckItem(
            name="Attribution total",
            status=(
                "pass"
                if state.factor_attribution and state.factor_attribution.total_pct == 100
                else "fail"
            ),
            detail="Factor attribution sums to 100.",
        ),
        SelfCheckItem(
            name="Verdict citations",
            status="pass" if state.final_verdict and state.final_verdict.evidence_ids else "fail",
            detail="Final verdict cites evidence IDs.",
        ),
    ]
    issues = [check.detail for check in checks if check.status == "fail"]
    return SelfCheckOutput(checks=checks, all_passed=not issues, issues_found=issues)


def _mark_verdict_evidence(state: AnalysisState) -> None:
    if state.final_verdict is None:
        return
    verdict_ids = set(state.final_verdict.evidence_ids)
    state.evidence_ledger = [
        item.model_copy(update={"used_in_verdict": item.evidence_id in verdict_ids})
        for item in state.evidence_ledger
    ]


def _append_event(
    state: AnalysisState,
    *,
    phase: str,
    reasoning_type: str,
    event_type: str,
    summary: str,
    evidence_id: str | None = None,
    tool_name: str | None = None,
) -> None:
    state.trace_events.append(
        AgentEvent(
            sequence=len(state.trace_events) + 1,
            phase=phase,  # type: ignore[arg-type]
            reasoning_type=reasoning_type,  # type: ignore[arg-type]
            event_type=event_type,  # type: ignore[arg-type]
            summary=summary,
            evidence_id=evidence_id,
            tool_name=tool_name,
        )
    )


def _append_log(
    state: AnalysisState,
    *,
    phase: str,
    entry_type: LogEntryType,
    summary: str,
    detail: str | None = None,
    tool_name: str | None = None,
    tool_args: dict[str, Any] | None = None,
    turn_number: int | None = None,
) -> None:
    state.interaction_log.append(
        LogEntry(
            sequence=len(state.interaction_log) + 1,
            timestamp=datetime.now(UTC).isoformat(),
            phase=phase,  # type: ignore[arg-type]
            entry_type=entry_type,
            summary=summary,
            detail=detail[:1000] if detail else None,
            tool_name=tool_name,
            tool_args=tool_args,
            turn_number=turn_number,
        )
    )


def _find_row(rows: list[dict[str, Any]], key: str, value: Any) -> dict[str, Any] | None:
    return next((row for row in rows if row.get(key) == value), None)
