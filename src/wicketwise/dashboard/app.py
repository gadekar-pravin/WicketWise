from __future__ import annotations

from prefab_ui.app import PrefabApp
from prefab_ui.components import (
    H1,
    H2,
    H3,
    Badge,
    Button,
    Card,
    CardContent,
    CardDescription,
    CardHeader,
    CardTitle,
    Column,
    Grid,
    Lead,
    Muted,
    P,
    Row,
    Select,
    SelectOption,
    Slot,
    Text,
)

DASHBOARD_SLOT_KEYS = (
    "match_summary_slot",
    "progression_slot",
    "trace_slot",
    "evidence_slot",
    "hypotheses_slot",
    "pivots_slot",
    "counterfactuals_slot",
    "attribution_slot",
    "verdict_slot",
    "self_check_slot",
)


def build_dashboard() -> PrefabApp:
    """Build the Phase 1 WicketWise shell with real Prefab components."""
    with Column(gap=6, css_class="min-h-screen p-6") as view:
        _build_header()
        _build_match_controls()

        with Grid(columns={"default": 1, "lg": 2}, gap=6):
            _build_slot_card(
                "Match Summary",
                "match_summary_slot",
                "Select a curated T20 match to load metadata in Phase 2.",
            )
            _build_slot_card(
                "Innings Progression",
                "progression_slot",
                "Progression chart data will appear here after match data is wired.",
            )

        with Grid(columns={"default": 1, "lg": 2}, gap=6):
            _build_trace_panel()

            with Column(gap=6):
                _build_slot_card(
                    "Hypotheses",
                    "hypotheses_slot",
                    "Agent-generated candidate causes will appear here.",
                )
                _build_slot_card(
                    "Evidence Ledger",
                    "evidence_slot",
                    "Normalized evidence rows will appear here.",
                )
                _build_slot_card(
                    "Factor Attribution",
                    "attribution_slot",
                    "Supported factors will be ranked here.",
                )

        with Grid(columns={"default": 1, "lg": 2}, gap=6):
            _build_slot_card(
                "Pivot Moments",
                "pivots_slot",
                "Key match-control swings will appear here.",
            )
            _build_slot_card(
                "Counterfactuals",
                "counterfactuals_slot",
                "Bounded estimate cards will appear here.",
            )

        with Grid(columns={"default": 1, "lg": 2}, gap=6):
            _build_slot_card(
                "Final Verdict",
                "verdict_slot",
                "The cited post-match verdict will appear here.",
            )
            _build_slot_card(
                "Self Check",
                "self_check_slot",
                "Verification results will appear here.",
            )

    return PrefabApp(
        title="WicketWise",
        view=view,
        state={
            "matches": [],
            "selected_match_id": "",
            "selected_match": None,
            "analysis_id": "",
            "analysis_status": "idle",
            "error": None,
            **{slot_key: None for slot_key in DASHBOARD_SLOT_KEYS},
        },
    )


def _build_header() -> None:
    with Row(gap=3, align="center", css_class="justify-between"):
        with Column(gap=2):
            with Row(gap=3, align="center"):
                H1("WicketWise")
                Badge("Phase 1 shell", variant="secondary")
            Lead("The AI does not merely answer. It investigates.")
        Badge("Idle", variant="info")


def _build_match_controls() -> None:
    with Card():
        with CardHeader():
            CardTitle("Match Investigation")
            CardDescription("Select a match and start the analysis once data is available.")
        with CardContent():
            with Row(gap=3, align="end"):
                with Column(gap=2, css_class="grow"):
                    Text("Match Selector")
                    with Select(
                        placeholder="Curated T20 matches load in Phase 2",
                        name="selected_match_id",
                        disabled=True,
                    ):
                        SelectOption(
                            value="phase-2-placeholder",
                            label="Match library not connected yet",
                            disabled=True,
                        )
                Button("Analyze", icon="play", disabled=True)


def _build_trace_panel() -> None:
    with Card():
        with CardHeader():
            CardTitle("Reasoning Trace")
            CardDescription("Auditable summaries will show the investigation path.")
        with CardContent():
            with Slot("trace_slot"):
                with Column(gap=3):
                    _build_trace_event("plan", "Planning hypothesis taxonomy.")
                    _build_trace_event("evidence", "Tool requests will appear as safe summaries.")
                    _build_trace_event(
                        "verdict",
                        "A cited verdict will appear after analysis completes.",
                    )


def _build_trace_event(phase: str, summary: str) -> None:
    with Row(gap=3, align="start"):
        Badge(phase, variant="outline")
        P(summary)


def _build_slot_card(title: str, slot_name: str, fallback: str) -> None:
    with Card():
        with CardHeader():
            H2(title) if title == "Final Verdict" else H3(title)
        with CardContent():
            with Slot(slot_name):
                Muted(fallback)
