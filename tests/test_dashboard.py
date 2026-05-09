from __future__ import annotations

import json
from typing import Any

from prefab_ui.app import PrefabApp

from wicketwise.dashboard.app import DASHBOARD_SLOT_KEYS, build_dashboard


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


def test_build_dashboard_contains_phase_6_shell_markers():
    tree = build_dashboard().to_json()
    tree_str = json.dumps(tree)

    assert "WicketWise" in tree_str
    assert "Match Selector" in tree_str
    assert "Reasoning Trace" in tree_str
    assert "Phase 6 dashboard" in tree_str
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

    assert state["matches"] == []
    assert state["selected_match_id"] == ""
    assert state["selected_match"] is None
    assert state["analysis_status"] == "idle"
    for slot_key in DASHBOARD_SLOT_KEYS:
        assert state[slot_key] is None


def test_build_dashboard_fetches_matches_on_mount():
    tree = build_dashboard().to_json()
    fetch_actions = find_actions(tree, "fetch")

    assert any(action["url"] == "/api/matches" for action in fetch_actions)


def test_build_dashboard_populates_selector_from_matches_state():
    tree = build_dashboard().to_json()
    selects = find_components(tree, "Select")
    select_options = find_components(tree, "SelectOption")
    loops = find_components(tree, "ForEach")

    assert selects[0]["disabled"] is False
    assert any(loop["key"] == "matches" for loop in loops)
    assert select_options[0]["value"].endswith(".match_id }}")
    assert "team_1" in select_options[0]["label"]
    assert "team_2" in select_options[0]["label"]


def test_build_dashboard_load_button_fetches_selected_match_data():
    tree = build_dashboard().to_json()
    buttons = find_components(tree, "Button")
    load_button = next(button for button in buttons if button["label"] == "Load Match")

    assert load_button["disabled"] == "{{ !selected_match_id }}"
    assert load_button["onClick"]["url"] == "/api/match-data/{{ selected_match_id }}"


def test_build_dashboard_analyze_button_posts_selected_match():
    tree = build_dashboard().to_json()
    buttons = find_components(tree, "Button")
    analyze_button = next(button for button in buttons if button["label"] == "Analyze")

    assert analyze_button["disabled"] == "{{ !selected_match || analysis_status == 'running' }}"
    assert analyze_button["onClick"]["method"] == "POST"
    assert analyze_button["onClick"]["url"] == "/api/analyze"
    assert analyze_button["onClick"]["body"] == {"match_id": "{{ selected_match_id }}"}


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
    }.issubset(updated_keys)


def test_build_dashboard_contains_phase_3_tool_preview_regions():
    tree = build_dashboard().to_json()
    tree_str = json.dumps(tree)

    assert "Evidence Ledger" in tree_str
    assert "Phase Performance" in tree_str
    assert "Bowling Matchups" in tree_str
    assert "selected_match.evidence_preview.pivot_candidates.rows" in tree_str


def test_build_dashboard_contains_phase_6_visual_components():
    tree = build_dashboard().to_json()
    tree_str = json.dumps(tree)

    line_charts = find_components(tree, "LineChart")
    metrics = find_components(tree, "Metric")
    alerts = find_components(tree, "Alert")
    loaders = find_components(tree, "Loader")

    assert line_charts[0]["data"] == "{{ selected_match.progression_chart }}"
    assert line_charts[0]["series"][0]["dataKey"] == "innings_1"
    assert line_charts[0]["series"][1]["dataKey"] == "innings_2"
    assert {metric["label"] for metric in metrics} >= {
        "Winner",
        "Losing Side",
        "Innings 1",
        "Innings 2",
    }
    assert {alert["variant"] for alert in alerts} >= {"info", "destructive", "success"}
    assert loaders[0]["variant"] == "dots"
    assert "Final Verdict" in tree_str
    assert "Self Check" in tree_str
