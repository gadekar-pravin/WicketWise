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


def test_build_dashboard_returns_prefab_app():
    result = build_dashboard()

    assert isinstance(result, PrefabApp)
    assert result.title == "WicketWise"


def test_build_dashboard_contains_phase_1_shell_markers():
    tree = build_dashboard().to_json()
    tree_str = json.dumps(tree)

    assert "WicketWise" in tree_str
    assert "Match Selector" in tree_str
    assert "Reasoning Trace" in tree_str
    assert "The AI does not merely answer. It investigates." in tree_str


def test_build_dashboard_contains_core_slots():
    tree = build_dashboard().to_json()
    slots = find_components(tree, "Slot")
    slot_names = {slot["name"] for slot in slots}

    for slot_key in DASHBOARD_SLOT_KEYS:
        assert slot_key in slot_names


def test_build_dashboard_initial_state_matches_phase_1_contract():
    state = build_dashboard().to_json()["state"]

    assert state["matches"] == []
    assert state["selected_match_id"] == ""
    assert state["analysis_status"] == "idle"
    for slot_key in DASHBOARD_SLOT_KEYS:
        assert state[slot_key] is None
