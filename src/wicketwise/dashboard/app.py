from __future__ import annotations

from typing import TYPE_CHECKING

from prefab_ui.actions import Fetch, SetInterval, SetState
from prefab_ui.app import PrefabApp
from prefab_ui.components import (
    H1,
    H2,
    H3,
    RESULT,
    Alert,
    AlertDescription,
    AlertTitle,
    Badge,
    Button,
    Card,
    CardContent,
    CardDescription,
    CardHeader,
    CardTitle,
    Column,
    DataTable,
    DataTableColumn,
    Else,
    ForEach,
    Grid,
    If,
    Lead,
    Loader,
    Metric,
    Muted,
    P,
    Row,
    Rx,
    Select,
    SelectOption,
    Separator,
    Slot,
    Text,
)
from prefab_ui.components.charts import ChartSeries, LineChart

from wicketwise.dashboard.theme import WICKETWISE_THEME

if TYPE_CHECKING:
    from wicketwise.data.schemas import MatchLibraryRow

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
    "interaction_log_slot",
)


def build_dashboard(matches: list[MatchLibraryRow] | None = None) -> PrefabApp:
    """Build the WicketWise dashboard with Phase 6 demo-ready polish."""
    with Column(gap=6, css_class="min-h-screen p-6 lg:p-10") as view:
        _build_header()
        _build_match_controls(matches or [])
        _build_status_panel()

        _section_label("01", "Match Context")
        with Grid(columns={"default": 1, "lg": 2}, gap=8):
            _build_match_summary_slot()
            _build_progression_slot()

        _section_label("02", "Reasoning")
        with Grid(columns={"default": 1, "lg": 2}, gap=8):
            _build_trace_panel()
            _build_interaction_log_panel()

        _section_label("03", "Evidence & Hypotheses")
        with Grid(columns={"default": 1, "lg": 2}, gap=8):
            with Column(gap=6):
                _build_slot_card(
                    "Hypotheses",
                    "hypotheses_slot",
                    "Candidate causes and evidence-backed judgments will appear here.",
                )
                _build_evidence_preview_slot()
                _build_slot_card(
                    "Factor Attribution",
                    "attribution_slot",
                    "Supported factors will be ranked here.",
                )

        _section_label("04", "Pivots & Counterfactuals")
        with Grid(columns={"default": 1, "lg": 2}, gap=8):
            _build_pivot_preview_slot()
            _build_slot_card(
                "Counterfactuals",
                "counterfactuals_slot",
                "Bounded estimate cards will appear here.",
            )

        _section_label("05", "Verdict & Verification")
        with Grid(columns={"default": 1, "lg": 2}, gap=8):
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
        theme=WICKETWISE_THEME,
        state={
            "selected_match_id": "",
            "selected_match": None,
            "match_loading": "",
            "analysis_id": "",
            "analysis_status": "idle",
            "error": None,
            **{slot_key: None for slot_key in DASHBOARD_SLOT_KEYS},
        },
    )


def _section_label(number: str, title: str) -> None:
    Text(
        f"\u00a7 {number}  {title}",
        css_class="text-xs uppercase tracking-[.14em] text-[#8b8472] mt-4",
    )


def _build_header() -> None:
    with Row(gap=3, align="center", css_class="justify-between"):
        with Column(gap=2):
            with Row(gap=3, align="center"):
                H1("WicketWise", css_class="text-4xl tracking-tight")
                Badge("Phase 6", variant="outline")
            Lead(
                "The AI does not merely answer. It investigates.",
                css_class="text-sm tracking-wide",
            )
        with Row(gap=2, align="center"):
            Badge("Prefab UI", variant="outline")
            Badge("{{ analysis_status }}", variant="default")


def _build_match_controls(matches: list[MatchLibraryRow]) -> None:
    with Card():
        with CardHeader():
            CardTitle("Match Investigation")
            CardDescription("Select a curated match, load context, then start the analysis.")
        with CardContent():
            with Row(gap=3, align="end"):
                with Column(gap=2, css_class="grow"):
                    Text("Match Selector")
                    with Select(
                        placeholder="Select a curated T20 match",
                        name="selected_match_id",
                        on_change=[
                            SetState("selected_match_id", Rx("$event")),
                            SetState("selected_match", ""),
                            SetState("analysis_id", ""),
                            SetState("analysis_status", "idle"),
                            SetState("error", ""),
                            *_clear_slot_actions(),
                        ],
                    ):
                        for match in matches:
                            SelectOption(
                                value=match.match_id,
                                label=f"{match.team_1} vs {match.team_2} - {match.date}",
                            )
                Button(
                    "Load Match",
                    icon="download",
                    variant="secondary",
                    disabled=Rx("match_loading || !selected_match_id"),
                    on_click=[
                        SetState("match_loading", "true"),
                        Fetch.get(
                            "/api/match-data/{{ selected_match_id }}",
                            on_success=[
                                SetState("match_loading", ""),
                                SetState("selected_match", RESULT),
                                SetState("analysis_id", ""),
                                SetState("analysis_status", "idle"),
                                SetState("error", ""),
                                *_clear_slot_actions(),
                            ],
                            on_error=[
                                SetState("match_loading", ""),
                                SetState("selected_match", ""),
                                SetState("analysis_id", ""),
                                SetState("analysis_status", "failed"),
                                SetState("error", "Unable to load selected match."),
                                *_clear_slot_actions(),
                            ],
                        ),
                    ],
                )
                Button(
                    "Analyze",
                    icon="play",
                    disabled=Rx(
                        "match_loading || !selected_match || analysis_status == 'running'"
                    ),
                    on_click=[
                        Fetch.post(
                            "/api/analyze",
                            body={"match_id": "{{ selected_match_id }}"},
                            on_success=[
                                SetState("analysis_id", Rx("$result.analysis_id")),
                                SetState("analysis_status", Rx("$result.status")),
                                SetState("error", ""),
                                *_clear_slot_actions(),
                            ],
                            on_error=[
                                SetState("analysis_id", ""),
                                SetState("analysis_status", "failed"),
                                SetState("error", "Unable to start analysis."),
                                *_clear_slot_actions(),
                            ],
                        ),
                        _poll_status_action(),
                    ],
                )


def _build_status_panel() -> None:
    with Column(gap=3):
        with If("match_loading"):
            with Alert(variant="info", icon="loader"):
                with Row(gap=3, align="center"):
                    Loader(variant="dots", size="sm")
                    with Column(gap=1):
                        AlertTitle("Loading match")
                        AlertDescription(
                            "Fetching match context and evidence preview\u2026"
                        )
        with If("analysis_status == 'idle' && !error"):
            with Alert(variant="info", icon="circle"):
                AlertTitle("Idle")
                AlertDescription("Load a curated match, then start an investigation.")
        with If("analysis_status == 'idle' && error"):
            with Alert(variant="destructive", icon="triangle-alert"):
                AlertTitle("Load error")
                AlertDescription("{{ error }}")
        with If("analysis_status == 'running'"):
            with Alert(variant="info", icon="loader"):
                with Row(gap=3, align="center"):
                    Loader(variant="dots", size="sm")
                    with Column(gap=1):
                        AlertTitle("Analysis running")
                        AlertDescription(
                            "Polling for reasoning trace, evidence, verdict, and self-check."
                        )
        with If("analysis_status == 'failed'"):
            with Alert(variant="destructive", icon="triangle-alert"):
                AlertTitle("Analysis failed")
                AlertDescription("{{ error || 'The investigation could not complete.' }}")
        with If("analysis_status == 'complete'"):
            with Alert(variant="success", icon="check-circle"):
                AlertTitle("Analysis complete")
                AlertDescription("Review the cited verdict and self-check panels below.")


def _clear_slot_actions() -> list[SetState]:
    return [SetState(slot_key, "") for slot_key in DASHBOARD_SLOT_KEYS]


def _status_update_actions() -> list[SetState]:
    return [
        SetState("analysis_status", Rx("$result.status")),
        SetState("error", Rx("$result.error")),
        SetState("trace_slot", Rx("$result.trace_slot")),
        SetState("evidence_slot", Rx("$result.evidence_slot")),
        SetState("hypotheses_slot", Rx("$result.hypotheses_slot")),
        SetState("pivots_slot", Rx("$result.pivots_slot")),
        SetState("counterfactuals_slot", Rx("$result.counterfactuals_slot")),
        SetState("attribution_slot", Rx("$result.attribution_slot")),
        SetState("verdict_slot", Rx("$result.verdict_slot")),
        SetState("self_check_slot", Rx("$result.self_check_slot")),
        SetState("interaction_log_slot", Rx("$result.interaction_log_slot")),
    ]


def _poll_status_action() -> SetInterval:
    return SetInterval(
        2000,
        while_="analysis_status == 'running'",
        onTick=Fetch.get(
            "/api/status/{{ analysis_id }}",
            on_success=_status_update_actions(),
            on_error=[
                SetState("analysis_status", "failed"),
                SetState("error", "Unable to poll analysis status."),
            ],
        ),
    )


def _build_match_summary_slot() -> None:
    with Card():
        with CardHeader():
            H3("Match Summary")
            CardDescription("Result, innings context, venue, toss, and player signal.")
        with CardContent():
            with Slot("match_summary_slot"):
                with If("selected_match"):
                    with Column(gap=4):
                        with Row(gap=3, align="center"):
                            Lead(
                                "{{ selected_match.summary.team_1 }} vs "
                                "{{ selected_match.summary.team_2 }}"
                            )
                            Badge("{{ selected_match.summary.winning_margin }}", variant="success")
                        with Grid(columns={"default": 1, "md": 2}, gap=3):
                            Metric(
                                label="Winner",
                                value="{{ selected_match.summary.winner }}",
                                description="{{ selected_match.summary.winning_margin }}",
                            )
                            Metric(
                                label="Losing Side",
                                value="{{ selected_match.summary.loser }}",
                                description="Investigation target",
                            )
                            Metric(
                                label="Innings 1",
                                value="{{ selected_match.summary.innings_1_total }}",
                                description="{{ selected_match.summary.team_1 }}",
                            )
                            Metric(
                                label="Innings 2",
                                value="{{ selected_match.summary.innings_2_total }}",
                                description="{{ selected_match.summary.team_2 }}",
                            )
                        Separator(spacing=2)
                        with Grid(columns={"default": 1, "md": 2}, gap=3):
                            _build_summary_field("Venue", "{{ selected_match.summary.venue }}")
                            _build_summary_field("Date", "{{ selected_match.summary.date }}")
                            _build_summary_field("Toss", "{{ selected_match.summary.toss }}")
                            _build_summary_field(
                                "Player of the Match",
                                "{{ selected_match.summary.player_of_match || 'Not recorded' }}",
                            )
                with Else():
                    Muted("Select and load a curated T20 match to see summary context.")


def _build_progression_slot() -> None:
    with Card():
        with CardHeader():
            H3("Innings Progression")
            CardDescription("Cumulative scoreline first, with ball-by-ball context underneath.")
        with CardContent():
            with Slot("progression_slot"):
                with If("selected_match"):
                    with Column(gap=4):
                        LineChart(
                            data=Rx("selected_match.progression_chart"),
                            series=[
                                ChartSeries(
                                    dataKey="innings_1",
                                    label="Innings 1",
                                    color="#2c5a3f",
                                ),
                                ChartSeries(
                                    dataKey="innings_2",
                                    label="Innings 2",
                                    color="#a83626",
                                ),
                            ],
                            xAxis="over",
                            height=260,
                            showDots=True,
                        )
                        DataTable(
                            columns=[
                                DataTableColumn(key="innings_number", header="Innings"),
                                DataTableColumn(key="over", header="Over"),
                                DataTableColumn(key="runs", header="Runs"),
                                DataTableColumn(key="cumulative", header="Total"),
                                DataTableColumn(key="wickets", header="Wickets"),
                                DataTableColumn(key="run_rate", header="Run Rate"),
                            ],
                            rows=Rx("selected_match.progression"),
                            paginated=True,
                            pageSize=10,
                        )
                with Else():
                    Muted("Load a match to see basic progression data.")


def _build_summary_field(label: str, value: str) -> None:
    with Column(gap=1):
        Muted(label)
        Text(value)


def _build_trace_panel() -> None:
    with Card():
        with CardHeader():
            CardTitle("Reasoning Trace")
            CardDescription("Auditable phase summaries show how the conclusion was reached.")
        with CardContent():
            with Slot("trace_slot"):
                with Column(gap=3):
                    _build_trace_event("plan", "Planning hypothesis taxonomy.")
                    _build_trace_event(
                        "evidence",
                        "Deterministic cricket tools now preview the raw evidence surface.",
                    )
                    _build_trace_event(
                        "verdict",
                        "A cited verdict will appear after analysis completes.",
                    )


def _build_trace_event(phase: str, summary: str) -> None:
    with Row(gap=3, align="start"):
        Badge(phase, variant="outline")
        P(summary)


def _build_interaction_log_panel() -> None:
    with Card():
        with CardHeader():
            CardTitle("LLM Interaction Log")
            CardDescription("Real-time inputs and outputs from the analysis agent.")
        with CardContent():
            with Slot("interaction_log_slot"):
                Muted("Interaction logs will appear once analysis starts.")


def _build_slot_card(title: str, slot_name: str, fallback: str) -> None:
    with Card():
        with CardHeader():
            H2(title) if title == "Final Verdict" else H3(title)
        with CardContent():
            with Slot(slot_name):
                Muted(fallback)


def _build_evidence_preview_slot() -> None:
    with Card():
        with CardHeader():
            H3("Evidence Ledger")
            CardDescription("Normalized evidence after analysis, with tool previews before it.")
        with CardContent():
            with Slot("evidence_slot"):
                with If("selected_match.evidence_preview"):
                    with Column(gap=5):
                        with ForEach("selected_match.evidence_preview.innings") as innings:
                            with Column(gap=3):
                                with Row(gap=2, align="center"):
                                    Badge(
                                        f"Innings {innings['innings_number']}",
                                        variant="outline",
                                    )
                                    Muted("Tool-backed rows")
                                Text("Phase Performance")
                                DataTable(
                                    columns=[
                                        DataTableColumn(key="phase", header="Phase"),
                                        DataTableColumn(key="overs", header="Overs"),
                                        DataTableColumn(key="runs", header="Runs"),
                                        DataTableColumn(key="wickets", header="Wickets"),
                                        DataTableColumn(key="run_rate", header="Run Rate"),
                                        DataTableColumn(
                                            key="dot_ball_pct",
                                            header="Dot Ball %",
                                        ),
                                    ],
                                    rows=innings["phase_performance"]["rows"],
                                    paginated=False,
                                )
                                Text("Bowling Matchups")
                                DataTable(
                                    columns=[
                                        DataTableColumn(key="bowler", header="Bowler"),
                                        DataTableColumn(key="batter", header="Batter"),
                                        DataTableColumn(key="balls", header="Balls"),
                                        DataTableColumn(
                                            key="runs_conceded",
                                            header="Runs",
                                        ),
                                        DataTableColumn(key="wickets", header="Wickets"),
                                        DataTableColumn(key="economy", header="Economy"),
                                    ],
                                    rows=innings["bowling_matchups"]["rows"],
                                    paginated=True,
                                    pageSize=5,
                                )
                with Else():
                    Muted("Load a match to preview deterministic tool-backed evidence.")


def _build_pivot_preview_slot() -> None:
    with Card():
        with CardHeader():
            H3("Pivot Moments")
            CardDescription("Precomputed match-control swings from the cricket tools.")
        with CardContent():
            with Slot("pivots_slot"):
                with If("selected_match.evidence_preview"):
                    DataTable(
                        columns=[
                            DataTableColumn(key="over_or_ball", header="Over/Ball"),
                            DataTableColumn(key="innings_number", header="Innings"),
                            DataTableColumn(key="actual_event", header="Event"),
                            DataTableColumn(
                                key="match_control_swing",
                                header="Control Swing",
                            ),
                            DataTableColumn(key="pivot_severity", header="Severity"),
                            DataTableColumn(
                                key="score_pressure_change",
                                header="Pressure Change",
                            ),
                        ],
                        rows=Rx("selected_match.evidence_preview.pivot_candidates.rows"),
                        paginated=True,
                        pageSize=5,
                    )
                with Else():
                    Muted("Load a match to preview precomputed pivot candidates.")
