from __future__ import annotations

TOOL_DECLARATIONS: list[dict[str, object]] = [
    {
        "name": "get_match_summary",
        "description": "Return top-level match metadata and result context for a curated match.",
        "parameters": {
            "type": "object",
            "properties": {"match_id": {"type": "string"}},
            "required": ["match_id"],
        },
    },
    {
        "name": "get_innings_progression",
        "description": "Return over-by-over progression rows for one innings.",
        "parameters": {
            "type": "object",
            "properties": {
                "match_id": {"type": "string"},
                "innings_number": {"type": "integer", "enum": [1, 2]},
            },
            "required": ["match_id", "innings_number"],
        },
    },
    {
        "name": "get_phase_performance",
        "description": "Return powerplay, middle-over, and death-over aggregates for one innings.",
        "parameters": {
            "type": "object",
            "properties": {
                "match_id": {"type": "string"},
                "innings_number": {"type": "integer", "enum": [1, 2]},
            },
            "required": ["match_id", "innings_number"],
        },
    },
    {
        "name": "get_partnerships",
        "description": "Return batting partnership records for one innings.",
        "parameters": {
            "type": "object",
            "properties": {
                "match_id": {"type": "string"},
                "innings_number": {"type": "integer", "enum": [1, 2]},
            },
            "required": ["match_id", "innings_number"],
        },
    },
    {
        "name": "get_bowling_matchups",
        "description": "Return bowler-vs-batter aggregate rows for one innings.",
        "parameters": {
            "type": "object",
            "properties": {
                "match_id": {"type": "string"},
                "innings_number": {"type": "integer", "enum": [1, 2]},
            },
            "required": ["match_id", "innings_number"],
        },
    },
    {
        "name": "get_extras_summary",
        "description": "Return extras breakdown for one innings.",
        "parameters": {
            "type": "object",
            "properties": {
                "match_id": {"type": "string"},
                "innings_number": {"type": "integer", "enum": [1, 2]},
            },
            "required": ["match_id", "innings_number"],
        },
    },
    {
        "name": "get_pivot_candidates",
        "description": "Return precomputed pivot moments and match-control swings for a match.",
        "parameters": {
            "type": "object",
            "properties": {"match_id": {"type": "string"}},
            "required": ["match_id"],
        },
    },
]
