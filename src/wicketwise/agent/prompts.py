from __future__ import annotations

import json
from typing import Any

from wicketwise.agent.loop import HYPOTHESIS_LABELS, HYPOTHESIS_TAXONOMY
from wicketwise.agent.schemas import AnalysisPhase, AnalysisState

PHASE_ORDER = [
    "plan",
    "evidence",
    "judge",
    "pivot",
    "counterfactual",
    "attribution",
    "verdict",
    "self_check",
]


def build_system_instruction() -> str:
    """Return the standing Gemini instructions for auditable cricket analysis."""
    taxonomy = [HYPOTHESIS_LABELS[key] for key in HYPOTHESIS_TAXONOMY]
    return "\n".join(
        [
            "You are WicketWise, a cricket loss-analysis agent.",
            "Investigate the selected match through the fixed phase order only:",
            ", ".join(PHASE_ORDER) + ".",
            "Use this fixed hypothesis taxonomy:",
            json.dumps(taxonomy),
            "Return only JSON for each requested phase output.",
            "Every output must include phase and reasoning_type.",
            "Do not expose raw chain-of-thought. Provide concise audit summaries only.",
            "Keep raw tool requests and raw tool results out of the evidence ledger.",
            "Cite only normalized evidence IDs from successful tool results.",
            "If evidence is missing, mark claims uncertain instead of inventing statistics.",
            "Do not invent win probability. Use precomputed pivot metrics only.",
            "Counterfactuals must be labeled as estimates.",
        ]
    )


def build_phase_prompt(phase: AnalysisPhase, state: AnalysisState) -> str:
    """Build the phase-specific user prompt with the current public analysis state."""
    return "\n".join(
        [
            f"Produce the JSON output for phase: {phase}.",
            f"Match ID: {state.match_id}",
            f"Losing team: {state.losing_team}",
            "Current analysis state JSON:",
            json.dumps(_state_context(state), default=str),
            _phase_instruction(phase),
        ]
    )


def build_repair_prompt(phase: AnalysisPhase, invalid_output: str, error: str) -> str:
    """Build a bounded JSON repair prompt."""
    return "\n".join(
        [
            f"Repair the JSON output for phase: {phase}.",
            "Return only valid JSON matching the requested phase schema.",
            "Do not add markdown fences or commentary.",
            f"Validation error: {error}",
            "Invalid output:",
            invalid_output,
        ]
    )


def _state_context(state: AnalysisState) -> dict[str, Any]:
    return {
        "match_id": state.match_id,
        "losing_team": state.losing_team,
        "evidence_ledger": [item.model_dump(mode="json") for item in state.evidence_ledger],
        "hypotheses": [item.model_dump(mode="json") for item in state.hypotheses],
        "pivot_moments": [item.model_dump(mode="json") for item in state.pivot_moments],
        "counterfactuals": [item.model_dump(mode="json") for item in state.counterfactuals],
        "factor_attribution": (
            state.factor_attribution.model_dump(mode="json")
            if state.factor_attribution is not None
            else None
        ),
        "final_verdict": (
            state.final_verdict.model_dump(mode="json")
            if state.final_verdict is not None
            else None
        ),
    }


def _phase_instruction(phase: AnalysisPhase) -> str:
    return {
        "plan": (
            "Choose at least five hypotheses from the taxonomy and list the cricket tools "
            "needed to test them."
        ),
        "evidence": (
            "Call cricket tools as needed. Then summarize whether enough successful tool "
            "results exist for normalized evidence."
        ),
        "judge": (
            "Return judgments for at least five hypotheses using only existing evidence IDs. "
            "Use unknown when direct evidence is unavailable."
        ),
        "pivot": "Return pivot moments supported by existing evidence IDs.",
        "counterfactual": (
            "Return counterfactual estimates supported by evidence IDs and keep caveats clear."
        ),
        "attribution": "Return factors whose percentages sum exactly to 100.",
        "verdict": "Return a final verdict that cites at least one existing evidence ID.",
        "self_check": (
            "Verify evidence separation, verdict citations, attribution total, and unsupported "
            "numerical claims."
        ),
    }[phase]
