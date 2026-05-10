from __future__ import annotations

import json
from typing import Any

from prefab_ui.app import PrefabApp

from wicketwise.dashboard.app import DASHBOARD_SLOT_KEYS, build_dashboard
from wicketwise.data.schemas import MatchLibraryRow

_SAMPLE_MATCHES = [
    MatchLibraryRow(
        match_id="m1",
        team_1="India",
        team_2="Australia",
        date="2024-06-24",
        venue="Test Ground",
        match_type="T20I",
        winner="India",
        loser="Australia",
        winning_margin="24 runs",
        toss_winner="India",
        toss_decision="bat",
        player_of_match="Player A",
        storyline_tags=["tag1"],
        description="Test match",
    ),
    MatchLibraryRow(
        match_id="m2",
        team_1="England",
        team_2="Pakistan",
        date="2024-06-20",
        venue="Test Ground 2",
        match_type="T20I",
        winner="England",
        loser="Pakistan",
        winning_margin="5 wickets",
        toss_winner="England",
        toss_decision="field",
        player_of_match="Player B",
        storyline_tags=["tag2"],
        description="Test match 2",
    ),
]


def find_components(data: Any, component_type: str) -> list[dict[str, Any]]:
    results = []
    if isinstance(data, dict):
        if data.get("type") == component_type:
            results.append(data)
        for value in data.values():
            results.extend(find_components(value, component_type))
    elif isinstance(data, list):
        for item in data:
            results.extend(find_components(item, component_type))
    return results


def find_actions(data: Any, action_type: str) -> list[dict[str, Any]]:
    results = []
    if isinstance(data, dict):
        if data.get("action") == action_type:
            results.append(data)
        for value in data.values():
            results.extend(find_actions(value, action_type))
    elif isinstance(data, list):
        for item in data:
            results.extend(find_actions(item, action_type))
    return results


def test_build_dashboard_returns_prefab_app():
    result = build_dashboard()

    assert isinstance(result, PrefabApp)
    assert result.title == "WicketWise"


def test_build_dashboard_contains_editorial_shell_markers():
    tree = build_dashboard().to_json()
    tree_str = json.dumps(tree)

    assert "WicketWise" in tree_str
    assert "ww-masthead" in tree_str
    assert "Curated T20 evidence dossier" in tree_str
    assert "Match Selector" in tree_str
    assert "Match Summary & Innings Progression" in tree_str
    assert "Reasoning Trace" in tree_str
    assert "Investigative analysis" in tree_str
    assert "Final Verdict & Self-Check" in tree_str
    assert "Self-Check Verification" in tree_str
    assert "The AI does not merely answer. It investigates." in tree_str
    assert "Analysis running" in tree_str
    assert "Analysis complete" in tree_str


def test_build_dashboard_contains_core_slots():
    tree = build_dashboard().to_json()
    slots = find_components(tree, "Slot")
    slot_names = {slot["name"] for slot in slots}

    for slot_key in DASHBOARD_SLOT_KEYS:
        assert slot_key in slot_names


def test_build_dashboard_initial_state_matches_phase_2_contract():
    state = build_dashboard().to_json()["state"]

    assert state["selected_match_id"] == ""
    assert state["selected_match"] is None
    assert state["match_loading"] == ""
    assert state["analysis_status"] == "idle"
    for slot_key in DASHBOARD_SLOT_KEYS:
        assert state[slot_key] is None


def test_build_dashboard_populates_selector_from_matches():
    tree = build_dashboard(_SAMPLE_MATCHES).to_json()
    selects = find_components(tree, "Select")
    select_options = find_components(tree, "SelectOption")

    assert selects[0]["disabled"] is False
    assert len(select_options) == 2
    assert select_options[0]["value"] == "m1"
    assert select_options[0]["label"] == "India vs Australia - 2024-06-24"
    assert select_options[1]["value"] == "m2"
    assert select_options[1]["label"] == "England vs Pakistan - 2024-06-20"


def test_build_dashboard_no_matches_produces_empty_selector():
    tree = build_dashboard().to_json()
    selects = find_components(tree, "Select")
    select_options = find_components(tree, "SelectOption")

    assert selects[0]["disabled"] is False
    assert len(select_options) == 0


def test_build_dashboard_load_button_fetches_selected_match_data():
    tree = build_dashboard().to_json()
    buttons = find_components(tree, "Button")
    load_button = next(button for button in buttons if button["label"] == "Load Match")

    assert load_button["disabled"] == "{{ match_loading || !selected_match_id }}"
    on_click = load_button["onClick"]
    assert isinstance(on_click, list)
    assert on_click[0]["action"] == "setState"
    assert on_click[0]["key"] == "match_loading"
    assert on_click[1]["action"] == "fetch"
    assert on_click[1]["url"] == "/api/match-data/{{ selected_match_id }}"


def test_build_dashboard_analyze_button_posts_selected_match():
    tree = build_dashboard().to_json()
    buttons = find_components(tree, "Button")
    analyze_button = next(button for button in buttons if button["label"] == "Analyze")

    expected = "{{ match_loading || !selected_match || analysis_status == 'running' }}"
    assert analyze_button["disabled"] == expected
    # onClick is a list [Fetch.post(...), SetInterval(...)]
    on_click = analyze_button["onClick"]
    fetch_action = on_click[0] if isinstance(on_click, list) else on_click
    assert fetch_action["method"] == "POST"
    assert fetch_action["url"] == "/api/analyze"
    assert fetch_action["body"] == {"match_id": "{{ selected_match_id }}"}


def test_build_dashboard_polling_updates_phase_6_slots():
    tree = build_dashboard().to_json()
    intervals = find_actions(tree, "setInterval")
    poller = intervals[0]
    poll_fetch = poller["onTick"]
    set_states = find_actions(poll_fetch, "setState")
    updated_keys = {action["key"] for action in set_states}

    assert poller["duration"] == 2000
    assert poller["while"] == "analysis_status == 'running'"
    assert poll_fetch["url"] == "/api/status/{{ analysis_id }}"
    assert {
        "analysis_status",
        "trace_slot",
        "evidence_slot",
        "hypotheses_slot",
        "pivots_slot",
        "counterfactuals_slot",
        "attribution_slot",
        "verdict_slot",
        "self_check_slot",
        "interaction_log_slot",
    }.issubset(updated_keys)


def test_build_dashboard_contains_phase_3_tool_preview_regions():
    tree = build_dashboard().to_json()
    tree_str = json.dumps(tree)

    assert "Evidence Ledger" in tree_str
    assert "Phase Performance" in tree_str
    assert "Bowling Matchups" in tree_str
    assert "selected_match.evidence_preview.pivot_candidates.rows" in tree_str


def test_build_dashboard_contains_interaction_log_panel():
    tree = build_dashboard().to_json()
    tree_str = json.dumps(tree)

    assert "LLM Interaction Log" in tree_str
    assert "interaction_log_slot" in tree_str


def test_build_dashboard_contains_editorial_visual_components():
    tree = build_dashboard().to_json()
    tree_str = json.dumps(tree)

    line_charts = find_components(tree, "LineChart")
    alerts = find_components(tree, "Alert")
    loaders = find_components(tree, "Loader")

    assert line_charts[0]["data"] == "{{ selected_match.progression_chart }}"
    assert line_charts[0]["series"][0]["dataKey"] == "innings_1"
    assert line_charts[0]["series"][1]["dataKey"] == "innings_2"
    assert {alert["variant"] for alert in alerts} >= {"info", "destructive", "success"}
    assert loaders[0]["variant"] == "dots"
    assert "ww-team-grid" in tree_str
    assert "ww-status-banner" in tree_str
    assert "ww-verdict-card" in tree_str
    assert "Final Verdict" in tree_str
    assert "Self-Check Verification" in tree_str
