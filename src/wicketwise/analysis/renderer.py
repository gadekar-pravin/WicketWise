from __future__ import annotations

from typing import Any

from prefab_ui.components import (
    H2,
    H3,
    Accordion,
    AccordionItem,
    Alert,
    AlertDescription,
    AlertTitle,
    Badge,
    Card,
    CardContent,
    CardDescription,
    CardHeader,
    CardTitle,
    Code,
    Column,
    DataTable,
    DataTableColumn,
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
    with Column(gap=3) as root:
        _render_failure_notice(state)
        if not state.trace_events:
            Muted("Analysis trace will appear once the investigation starts.")
        for event in state.trace_events:
            with Row(gap=3, align="start"):
                Badge(event.phase, variant=_phase_variant(event.phase))
                with Column(gap=1):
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
                    )
    return root


def _render_evidence(state: AnalysisState) -> Column:
    with Column(gap=3) as root:
        _render_failure_notice(state)
        if state.evidence_ledger:
            DataTable(
                columns=[
                    DataTableColumn(key="evidence_id", header="ID"),
                    DataTableColumn(key="source_tool", header="Source"),
                    DataTableColumn(key="claim", header="Claim"),
                    DataTableColumn(key="hypothesis", header="Hypothesis"),
                    DataTableColumn(key="data_summary", header="Data Summary"),
                    DataTableColumn(key="confidence", header="Confidence"),
                    DataTableColumn(key="used_in_verdict", header="Verdict"),
                ],
                rows=[item.model_dump(mode="json") for item in state.evidence_ledger],
                paginated=True,
                pageSize=8,
            )
        else:
            Muted("Normalized evidence rows will appear after tool results are reviewed.")
    return root


def _render_hypotheses(state: AnalysisState) -> Column:
    with Column(gap=3) as root:
        _render_failure_notice(state)
        if not state.hypotheses:
            Muted("Hypothesis judgments will appear after evidence collection.")
        for hypothesis in state.hypotheses:
            border_cls = (
                "border-l-2 border-l-[#2c5a3f]"
                if hypothesis.status == "supported"
                else "border-l-2 border-l-[#d8d1bd]"
            )
            with Card(css_class=border_cls):
                with CardHeader():
                    with Row(gap=2, align="center"):
                        CardTitle(hypothesis.hypothesis)
                        Badge(hypothesis.status, variant=_status_variant(hypothesis.status))
                    CardDescription(", ".join(hypothesis.evidence_ids) or "No direct evidence")
                with CardContent():
                    Progress(value=round(hypothesis.confidence * 100), max=100)
                    P(hypothesis.explanation)
    return root


def _render_pivots(state: AnalysisState) -> Column:
    with Column(gap=3) as root:
        _render_failure_notice(state)
        if not state.pivot_moments:
            Muted("Pivot cards will appear when precomputed moments are available.")
        for pivot in state.pivot_moments:
            with Card():
                with CardHeader():
                    with Row(gap=2, align="center"):
                        CardTitle(pivot.over_or_ball)
                        Badge(f"Innings {pivot.innings_number}", variant="outline")
                    CardDescription(f"{pivot.metric_name}: {pivot.metric_value}")
                with CardContent():
                    Text(pivot.event)
                    P(pivot.explanation)
                    Muted(", ".join(pivot.evidence_ids))
    return root


def _render_counterfactuals(state: AnalysisState) -> Column:
    with Column(gap=3) as root:
        _render_failure_notice(state)
        if not state.counterfactuals:
            Muted("Counterfactual estimates will appear after pivot analysis.")
        for counterfactual in state.counterfactuals:
            with Card(css_class="border-l-2 border-l-[#b88419]"):
                with CardHeader():
                    with Row(gap=2, align="center"):
                        CardTitle(counterfactual.scenario)
                        Badge("Estimate", variant="warning")
                with CardContent():
                    P(counterfactual.estimate)
                    Muted(counterfactual.caveat)
                    Muted(", ".join(counterfactual.evidence_ids))
    return root


def _render_attribution(state: AnalysisState) -> Column:
    with Column(gap=3) as root:
        _render_failure_notice(state)
        if state.factor_attribution is None:
            Muted("Supported factors will be attributed after judgments complete.")
        else:
            for factor in state.factor_attribution.factors:
                with Column(gap=1):
                    with Row(gap=3, align="center"):
                        Text(factor.name)
                        Badge(f"{factor.percentage}%", variant="info")
                    Progress(value=factor.percentage, max=100)
                    Muted(", ".join(factor.evidence_ids))
            Muted(f"Total: {state.factor_attribution.total_pct}%")
    return root


def _render_verdict(state: AnalysisState) -> Column:
    with Column(gap=3) as root:
        _render_failure_notice(state)
        if state.final_verdict is None:
            Muted("The cited final verdict will appear when analysis completes.")
        else:
            H2(state.final_verdict.headline, css_class="text-2xl")
            Lead(state.final_verdict.short_verdict)
            P(state.final_verdict.detailed_explanation)
            with Row(gap=2, align="center"):
                Badge(state.final_verdict.confidence, variant="success")
                Badge(state.final_verdict.main_cause, variant="outline")
            if state.final_verdict.secondary_causes:
                Muted("Secondary: " + ", ".join(state.final_verdict.secondary_causes))
            Muted("Evidence: " + ", ".join(state.final_verdict.evidence_ids))
    return root


def _render_self_check(state: AnalysisState) -> Column:
    with Column(gap=3) as root:
        _render_failure_notice(state)
        if state.self_check is None:
            Muted("Self-check results will appear after the verdict.")
        else:
            with Row(gap=2, align="center"):
                H3("Verification")
                Badge(
                    "pass" if state.self_check.all_passed else "issues",
                    variant="success" if state.self_check.all_passed else "warning",
                )
            for check in state.self_check.checks:
                with Row(gap=3, align="start"):
                    Badge(check.status, variant=_check_variant(check.status))
                    with Column(gap=1):
                        Text(check.name)
                        Muted(check.detail)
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
    return "outline"


def _status_variant(status: str) -> str:
    return {
        "supported": "success",
        "partially_supported": "warning",
        "refuted": "destructive",
        "unknown": "secondary",
    }.get(status, "secondary")


def _check_variant(status: str) -> str:
    return {
        "pass": "success",
        "warning": "warning",
        "fail": "destructive",
    }.get(status, "secondary")


def _render_interaction_log(state: AnalysisState) -> Column:
    with Column(gap=2) as root:
        _render_failure_notice(state)
        if not state.interaction_log:
            Muted("Interaction logs will appear once analysis starts.")
        else:
            with Accordion(collapsible=True):
                for entry in state.interaction_log:
                    title = f"[{entry.phase}] {entry.summary}"
                    with AccordionItem(title=title, value=f"log-{entry.sequence}"):
                        with Column(gap=2):
                            with Row(gap=2, align="center"):
                                Badge(entry.phase, variant=_phase_variant(entry.phase))
                                Badge(
                                    entry.entry_type,
                                    variant=_log_type_variant(entry.entry_type),
                                )
                                Muted(entry.timestamp)
                                if entry.turn_number is not None:
                                    Muted(f"Turn {entry.turn_number}")
                            if entry.tool_name:
                                Muted(f"Tool: {entry.tool_name}")
                            if entry.tool_args:
                                Code(str(entry.tool_args))
                            if entry.detail:
                                Code(entry.detail)
    return root


def _log_type_variant(entry_type: str) -> str:
    return {
        "phase_start": "outline",
        "llm_request": "info",
        "llm_response": "info",
        "tool_call": "secondary",
        "tool_result": "success",
        "phase_complete": "success",
        "error": "destructive",
    }.get(entry_type, "secondary")
