from __future__ import annotations

from prefab_ui.actions import Fetch, SetInterval, SetState
from prefab_ui.app import PrefabApp
from prefab_ui.components import (
    H1,
    H2,
    H3,
    RESULT,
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
    Muted,
    P,
    Row,
    Rx,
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
    """Build the WicketWise dashboard with Phase 2 match-library wiring."""
    with Column(gap=6, css_class="min-h-screen p-6") as view:
        _build_header()
        _build_match_controls()

        with Grid(columns={"default": 1, "lg": 2}, gap=6):
            _build_match_summary_slot()
            _build_progression_slot()

        with Grid(columns={"default": 1, "lg": 2}, gap=6):
            _build_trace_panel()

            with Column(gap=6):
                _build_slot_card(
                    "Hypotheses",
                    "hypotheses_slot",
                    "Agent-generated candidate causes will appear here.",
                )
                _build_evidence_preview_slot()
                _build_slot_card(
                    "Factor Attribution",
                    "attribution_slot",
                    "Supported factors will be ranked here.",
                )

        with Grid(columns={"default": 1, "lg": 2}, gap=6):
            _build_pivot_preview_slot()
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
        on_mount=Fetch.get(
            "/api/matches",
            on_success=[
                SetState("matches", RESULT),
                SetState("error", ""),
            ],
            on_error=SetState("error", "Unable to load curated matches."),
        ),
    )


def _build_header() -> None:
    with Row(gap=3, align="center", css_class="justify-between"):
        with Column(gap=2):
            with Row(gap=3, align="center"):
                H1("WicketWise")
                Badge("Phase 4 mock agent", variant="secondary")
            Lead("The AI does not merely answer. It investigates.")
        Badge("{{ analysis_status }}", variant="info")


def _build_match_controls() -> None:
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
                            SetState("selected_match", ""),
                            SetState("analysis_id", ""),
                            SetState("analysis_status", "idle"),
                            SetState("error", ""),
                            *_clear_slot_actions(),
                        ],
                    ):
                        with ForEach("matches") as match:
                            SelectOption(
                                value=match["match_id"],
                                label=(
                                    f"{match['team_1']} vs {match['team_2']}"
                                    f" - {match['date']}"
                                ),
                            )
                Button(
                    "Load Match",
                    icon="download",
                    variant="secondary",
                    disabled=Rx("!selected_match_id"),
                    on_click=Fetch.get(
                        "/api/match-data/{{ selected_match_id }}",
                        on_success=[
                            SetState("selected_match", RESULT),
                            SetState("analysis_id", ""),
                            SetState("analysis_status", "idle"),
                            SetState("error", ""),
                            *_clear_slot_actions(),
                        ],
                        on_error=[
                            SetState("selected_match", ""),
                            SetState("analysis_id", ""),
                            SetState("analysis_status", "failed"),
                            SetState("error", "Unable to load selected match."),
                            *_clear_slot_actions(),
                        ],
                    ),
                )
                Button(
                    "Analyze",
                    icon="play",
                    disabled=Rx("!selected_match || analysis_status == 'running'"),
                    on_click=Fetch.post(
                        "/api/analyze",
                        body={"match_id": "{{ selected_match_id }}"},
                        on_success=[
                            SetState("analysis_id", Rx("$result.analysis_id")),
                            SetState("analysis_status", Rx("$result.status")),
                            SetState("error", ""),
                            *_clear_slot_actions(),
                            _poll_status_action(),
                        ],
                        on_error=[
                            SetState("analysis_id", ""),
                            SetState("analysis_status", "failed"),
                            SetState("error", "Unable to start analysis."),
                            *_clear_slot_actions(),
                        ],
                    ),
                )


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
                            _build_summary_field("Winner", "{{ selected_match.summary.winner }}")
                            _build_summary_field("Loser", "{{ selected_match.summary.loser }}")
                            _build_summary_field("Venue", "{{ selected_match.summary.venue }}")
                            _build_summary_field("Date", "{{ selected_match.summary.date }}")
                            _build_summary_field("Toss", "{{ selected_match.summary.toss }}")
                            _build_summary_field(
                                "Player of the Match",
                                "{{ selected_match.summary.player_of_match || 'Not recorded' }}",
                            )
                        with Row(gap=3):
                            Badge(
                                "{{ selected_match.summary.innings_1_total }}",
                                variant="outline",
                            )
                            Badge(
                                "{{ selected_match.summary.innings_2_total }}",
                                variant="outline",
                            )
                with Else():
                    Muted("Select and load a curated T20 match to see summary context.")


def _build_progression_slot() -> None:
    with Card():
        with CardHeader():
            H3("Innings Progression")
            CardDescription("Over-by-over runs, wickets, and run rate.")
        with CardContent():
            with Slot("progression_slot"):
                with If("selected_match"):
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
            CardDescription("Auditable summaries will show the investigation path.")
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
            H3("Evidence Preview")
            CardDescription("Raw deterministic tool outputs for phase and matchup evidence.")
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
