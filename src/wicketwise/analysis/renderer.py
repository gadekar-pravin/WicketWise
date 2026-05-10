from __future__ import annotations

from typing import Any

from prefab_ui.components import (
    H2,
    H3,
    Alert,
    AlertDescription,
    AlertTitle,
    Badge,
    Code,
    Column,
    DataTable,
    DataTableColumn,
    Div,
    Grid,
    Lead,
    Muted,
    P,
    Progress,
    Row,
    Text,
)

from wicketwise.agent.schemas import AnalysisState

PHASE_4_SLOT_KEYS = (
    "trace_slot",
    "evidence_slot",
    "hypotheses_slot",
    "pivots_slot",
    "counterfactuals_slot",
    "attribution_slot",
    "verdict_slot",
    "self_check_slot",
)


def render_status_slots(state: AnalysisState) -> dict[str, Any]:
    return {
        "trace_slot": _component_tree(_render_trace, state),
        "evidence_slot": _component_tree(_render_evidence, state),
        "hypotheses_slot": _component_tree(_render_hypotheses, state),
        "pivots_slot": _component_tree(_render_pivots, state),
        "counterfactuals_slot": _component_tree(_render_counterfactuals, state),
        "attribution_slot": _component_tree(_render_attribution, state),
        "verdict_slot": _component_tree(_render_verdict, state),
        "self_check_slot": _component_tree(_render_self_check, state),
        "interaction_log_slot": _component_tree(_render_interaction_log, state),
    }


def _component_tree(render: Any, state: AnalysisState) -> dict[str, Any]:
    component = render(state)
    return component.to_json()


def _render_trace(state: AnalysisState) -> Column:
    with Column(gap=0) as root:
        _render_failure_notice(state)
        if not state.trace_events:
            with Div(css_class="ww-empty"):
                Muted("Analysis trace will appear once the investigation starts.")
        for event in state.trace_events:
            with Div(css_class="ww-trace-row"):
                Badge(event.phase, variant=_phase_variant(event.phase))
                with Column(gap=1, css_class="ww-trace-body"):
                    Text(event.summary)
                    Muted(
                        " / ".join(
                            item
                            for item in [
                                event.event_type,
                                event.reasoning_type,
                                event.tool_name,
                                event.evidence_id,
                            ]
                            if item
                        )
                        or "model_output"
                    )
    return root


def _render_evidence(state: AnalysisState) -> Column:
    with Column(gap=3) as root:
        _render_failure_notice(state)
        if state.evidence_ledger:
            Text("Normalized Evidence", css_class="ww-card-title")
            DataTable(
                columns=[
                    DataTableColumn(key="evidence_id", header="ID"),
                    DataTableColumn(key="source_tool", header="Source"),
                    DataTableColumn(key="claim", header="Claim"),
                    DataTableColumn(key="hypothesis", header="Hypothesis"),
                    DataTableColumn(key="confidence", header="Confidence"),
                    DataTableColumn(key="used_in_verdict", header="Verdict"),
                ],
                rows=[item.model_dump(mode="json") for item in state.evidence_ledger],
                paginated=True,
                pageSize=8,
            )
        else:
            with Div(css_class="ww-empty"):
                Muted("Normalized evidence rows will appear after tool results are reviewed.")
    return root


def _render_hypotheses(state: AnalysisState) -> Column:
    with Column(gap=3) as root:
        _render_failure_notice(state)
        if not state.hypotheses:
            with Div(css_class="ww-empty"):
                Muted("Hypothesis judgments will appear after evidence collection.")
        if state.hypotheses:
            with Grid(columns={"default": 1, "lg": 2}, gap=4):
                for hypothesis in state.hypotheses:
                    confidence_pct = round(hypothesis.confidence * 100)
                    with Div(css_class="ww-hyp-card"):
                        with Row(gap=2, align="center", css_class="justify-between"):
                            Text(hypothesis.hypothesis, css_class="ww-hyp-title")
                            Badge(
                                f"{hypothesis.status} / {confidence_pct}%",
                                variant=_status_variant(hypothesis.status),
                            )
                        Muted(", ".join(hypothesis.evidence_ids) or "No direct evidence")
                        P(hypothesis.explanation, css_class="ww-hyp-desc")
                        with Div(css_class="ww-progress-row"):
                            Progress(value=confidence_pct, max=100)
                            Text(f"{confidence_pct}%", css_class="ww-smallcap")
    return root


def _render_pivots(state: AnalysisState) -> Column:
    with Column(gap=3) as root:
        _render_failure_notice(state)
        if not state.pivot_moments:
            with Div(css_class="ww-empty"):
                Muted("Pivot cards will appear when precomputed moments are available.")
        for pivot in state.pivot_moments:
            with Div(css_class="ww-pivot-card"):
                with Div(css_class="ww-pivot-clock"):
                    Text(pivot.over_or_ball, css_class="ww-over")
                    Text(f"Innings {pivot.innings_number}", css_class="ww-smallcap")
                    Muted(f"{pivot.metric_name}: {pivot.metric_value}")
                with Column(gap=2):
                    Text(pivot.event, css_class="ww-card-title")
                    P(pivot.explanation)
                    Muted("Evidence: " + ", ".join(pivot.evidence_ids))
    return root


def _render_counterfactuals(state: AnalysisState) -> Column:
    with Column(gap=3) as root:
        _render_failure_notice(state)
        if not state.counterfactuals:
            with Div(css_class="ww-empty"):
                Muted("Counterfactual estimates will appear after pivot analysis.")
        for counterfactual in state.counterfactuals:
            with Div(css_class="ww-cf-card"):
                with Row(gap=2, align="center", css_class="justify-between"):
                    Text(counterfactual.scenario, css_class="ww-card-title")
                    Badge("Estimate", variant="warning")
                P(counterfactual.estimate)
                Muted(counterfactual.caveat)
                Muted("Evidence: " + ", ".join(counterfactual.evidence_ids))
    return root


def _render_attribution(state: AnalysisState) -> Column:
    with Column(gap=4) as root:
        _render_failure_notice(state)
        if state.factor_attribution is None:
            with Div(css_class="ww-empty"):
                Muted("Supported factors will be attributed after judgments complete.")
        else:
            with Div(css_class="ww-attribution-bar"):
                for factor in state.factor_attribution.factors:
                    with Div(css_class="ww-factor-item", style={"flex": str(factor.percentage)}):
                        Text(f"{factor.percentage}%", css_class="ww-factor-pct")
                        Text(factor.name, css_class="ww-factor-name")
            with Grid(columns={"default": 1, "md": 2}, gap=3):
                for factor in state.factor_attribution.factors:
                    with Row(gap=2, align="center"):
                        Badge(f"{factor.percentage}%", variant="info")
                        Text(factor.name)
                        Muted(", ".join(factor.evidence_ids))
            Muted(f"Total: {state.factor_attribution.total_pct}%")
    return root


def _render_verdict(state: AnalysisState) -> Column:
    with Column(gap=4) as root:
        _render_failure_notice(state)
        if state.final_verdict is None:
            with Div(css_class="ww-empty"):
                Muted("The cited final verdict will appear when analysis completes.")
        else:
            with Row(gap=2, align="center"):
                Badge(state.final_verdict.confidence, variant="success")
                Badge(state.final_verdict.main_cause, variant="outline")
            H2(state.final_verdict.headline, css_class="ww-final-title")
            Lead(state.final_verdict.short_verdict)
            P(state.final_verdict.detailed_explanation)
            if state.final_verdict.secondary_causes:
                Muted("Secondary: " + ", ".join(state.final_verdict.secondary_causes))
            Muted("Pivot: " + state.final_verdict.pivot_summary)
            Muted("Evidence: " + ", ".join(state.final_verdict.evidence_ids))
    return root


def _render_self_check(state: AnalysisState) -> Column:
    with Column(gap=3) as root:
        _render_failure_notice(state)
        if state.self_check is None:
            with Div(css_class="ww-empty"):
                Muted("Self-check results will appear after the verdict.")
        else:
            with Row(gap=2, align="center", css_class="justify-between"):
                H3("Verification")
                Badge(
                    "all pass" if state.self_check.all_passed else "issues",
                    variant="success" if state.self_check.all_passed else "warning",
                )
            for check in state.self_check.checks:
                with Div(css_class="ww-check-row"):
                    Text(check.status, css_class="ww-stamp")
                    with Column(gap=1):
                        Text(check.name)
                        Muted(check.detail)
            if state.self_check.issues_found:
                Muted("Issues: " + ", ".join(state.self_check.issues_found))
    return root


def _render_interaction_log(state: AnalysisState) -> Column:
    with Column(gap=0) as root:
        _render_failure_notice(state)
        if not state.interaction_log:
            with Div(css_class="ww-empty"):
                Muted("Interaction logs will appear once analysis starts.")
        else:
            for entry in state.interaction_log:
                with Div(css_class="ww-log-row"):
                    Badge(entry.phase, variant=_phase_variant(entry.phase))
                    with Column(gap=1):
                        Text(entry.summary)
                        Muted(
                            " / ".join(
                                item
                                for item in [
                                    entry.entry_type,
                                    entry.tool_name,
                                    f"turn {entry.turn_number}" if entry.turn_number else "",
                                ]
                                if item
                            )
                        )
                        if entry.tool_args:
                            Code(str(entry.tool_args))
                        if entry.detail:
                            Code(entry.detail)
                    Text(str(entry.sequence), css_class="ww-smallcap")
    return root


def _render_failure_notice(state: AnalysisState) -> None:
    if state.status != "failed":
        return
    with Alert(variant="destructive", icon="triangle-alert"):
        AlertTitle("Analysis failed")
        AlertDescription(state.error or "The investigation could not complete.")


def _phase_variant(phase: str) -> str:
    if phase in {"verdict", "self_check"}:
        return "success"
    if phase in {"evidence", "judge"}:
        return "info"
    if phase in {"counterfactual", "attribution"}:
        return "warning"
    return "outline"


def _status_variant(status: str) -> str:
    return {
        "supported": "success",
        "partially_supported": "warning",
        "refuted": "destructive",
        "unknown": "secondary",
    }.get(status, "secondary")
