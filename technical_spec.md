# Technical Specification: WicketWise

## 1. System Architecture

WicketWise is a three-layer system:

```
┌─────────────────────────────────────────────────────────────┐
│  Browser                                                     │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │  Prefab UI React Renderer                               │ │
│  │  (JSON component tree → React → HTML)                   │ │
│  │                                                         │ │
│  │  State: {{ analysis_status }}, {{ trace_events }}, ...  │ │
│  │  Actions: SetState, Fetch.get/post, SetInterval         │ │
│  └────────────────────┬────────────────────────────────────┘ │
└───────────────────────┼──────────────────────────────────────┘
                        │ HTTP (Fetch actions)
┌───────────────────────┼──────────────────────────────────────┐
│  FastAPI Server        │                                      │
│  ┌────────────────────▼────────────────────────────────────┐ │
│  │  Routes                                                 │ │
│  │  GET  /              → Prefab UI dashboard HTML         │ │
│  │  GET  /api/matches   → curated match library            │ │
│  │  GET  /api/match-data/{id} → match summary + innings    │ │
│  │  POST /api/analyze   → start analysis, return id        │ │
│  │  GET  /api/status/{id} → poll progress (Prefab trees)   │ │
│  └────────────────────┬────────────────────────────────────┘ │
│  ┌────────────────────▼────────────────────────────────────┐ │
│  │  Agent Loop (background task)                           │ │
│  │  Plan → Evidence → Judge → Pivot → Counterfactual       │ │
│  │  → Attribution → Verdict → Self-Check                   │ │
│  └────────────────────┬────────────────────────────────────┘ │
│  ┌────────────────────▼────────────────────────────────────┐ │
│  │  Tools (read local JSON)                                │ │
│  │  get_match_summary, get_innings_progression,            │ │
│  │  get_phase_performance, get_partnerships,               │ │
│  │  get_bowling_matchups, get_extras_summary               │ │
│  └─────────────────────────────────────────────────────────┘ │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │  Gemini API (google-genai)                              │ │
│  │  Multi-turn conversation with tool use                  │ │
│  └─────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────┘
                        │
┌───────────────────────┼──────────────────────────────────────┐
│  Data Layer            │                                      │
│  ┌────────────────────▼────────────────────────────────────┐ │
│  │  data/matches/                                          │ │
│  │  ├── match_library.json     (curated match index)       │ │
│  │  ├── {match_id}/                                        │ │
│  │  │   ├── metadata.json      (match info)                │ │
│  │  │   ├── innings_1.json     (ball-by-ball, 1st innings) │ │
│  │  │   ├── innings_2.json     (ball-by-ball, 2nd innings) │ │
│  │  │   └── summary.json       (precomputed aggregates)    │ │
│  └─────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────┘
```

### Component Boundaries

| Component | Responsibility | Depends On |
|-----------|---------------|------------|
| Dashboard (Prefab UI) | Render UI, manage client state, poll for updates | FastAPI routes |
| API (FastAPI) | Serve HTML, expose REST endpoints, run background tasks | Agent loop, Data layer |
| Agent Loop | Drive multi-turn Gemini conversation through reasoning phases | Gemini API, Tools |
| Tools | Execute data queries, return structured results | Data layer |
| Data Layer | Load and parse local JSON match data | Filesystem |

### Data Flow

```
User clicks "Analyze" →
  Browser: Fetch.post("/api/analyze", {match_id, losing_team}) →
  Server: creates analysis_id, starts BackgroundTask(run_agent_loop) →
  Server: returns {analysis_id} →
  Browser: SetInterval(2000) starts polling GET /api/status/{analysis_id} →
  Server: returns current analysis state as Prefab component trees →
  Browser: SetState injects component trees into Slots →
  Browser: UI updates incrementally as analysis progresses →
  Server: agent loop completes, sets status="complete" →
  Browser: SetInterval stops (while_ condition fails)
```

---

## 2. Project Structure

```
WicketWise/
├── pyproject.toml
├── product_spec.md
├── technical_spec.md
├── data/
│   └── matches/
│       ├── match_library.json
│       ├── match_001/
│       │   ├── metadata.json
│       │   ├── innings_1.json
│       │   ├── innings_2.json
│       │   └── summary.json
│       ├── match_002/
│       │   └── ...
│       └── ...
├── src/
│   └── wicketwise/
│       ├── __init__.py
│       ├── main.py                  # FastAPI app, routes, entry point
│       ├── config.py                # Environment config, constants
│       ├── agent/
│       │   ├── __init__.py
│       │   ├── loop.py              # Agent loop (generator-based)
│       │   ├── prompts.py           # System prompt, phase instructions
│       │   └── schemas.py           # Pydantic models for agent output phases
│       ├── tools/
│       │   ├── __init__.py
│       │   ├── declarations.py      # TOOL_DECLARATIONS, TOOL_REGISTRY
│       │   └── cricket.py           # Tool implementation functions
│       ├── data/
│       │   ├── __init__.py
│       │   ├── loader.py            # Load JSON files, return typed dicts
│       │   ├── models.py            # Pydantic models for match data
│       │   └── library.py           # Curated match library index
│       ├── analysis/
│       │   ├── __init__.py
│       │   ├── state.py             # AnalysisState dataclass, in-memory store
│       │   └── renderer.py          # Convert analysis state → Prefab component trees
│       └── dashboard/
│           ├── __init__.py
│           └── app.py               # PrefabApp definition, full dashboard layout
```

### Module Responsibilities

| Module | Role |
|--------|------|
| `main.py` | FastAPI application with all route definitions; serves Prefab UI HTML at `/`; starts background analysis tasks |
| `config.py` | Reads environment variables (`GEMINI_API_KEY`, `GEMINI_MODEL`, etc.); provides `get_config()` accessor |
| `agent/loop.py` | Generator function that drives multi-turn Gemini conversation; yields structured `AgentEvent` objects per reasoning phase |
| `agent/prompts.py` | System prompt text, phase-specific instructions, JSON output format specifications |
| `agent/schemas.py` | Pydantic models for each agent output phase (plan, evidence, judgment, pivot, counterfactual, attribution, verdict, self-check) |
| `tools/declarations.py` | Gemini `FunctionDeclaration` schemas; `TOOL_DECLARATIONS` list; `TOOL_REGISTRY` name→function dict |
| `tools/cricket.py` | Python functions implementing each tool; each reads from local JSON via `data.loader` |
| `data/loader.py` | File I/O utilities: `load_match_metadata()`, `load_innings()`, `load_summary()`; designed for future BigQuery swap |
| `data/models.py` | Pydantic models: `BallEvent`, `InningsData`, `MatchMetadata`, `MatchSummary`, `PhaseStats` |
| `data/library.py` | Loads `match_library.json`; returns list of curated matches with storyline tags |
| `analysis/state.py` | `AnalysisState` dataclass tracking all agent outputs; in-memory `dict[str, AnalysisState]` store |
| `analysis/renderer.py` | Functions that convert `AnalysisState` fields into serialized Prefab UI component trees (JSON dicts) |
| `dashboard/app.py` | Builds the full `PrefabApp` with Grid layout, match selector, polling, Slot placeholders |

---

## 3. Data Layer (Mock/Local)

### Design Principle

The data layer uses precomputed local JSON files for the MVP. All data access goes through functions in `data/loader.py`, which return typed Pydantic models. This creates a clean interface boundary: to swap in BigQuery later, only `loader.py` changes.

### File Structure

```
data/matches/
├── match_library.json         # Index of all curated matches
├── match_001/
│   ├── metadata.json          # Match-level info
│   ├── innings_1.json         # Ball-by-ball for innings 1
│   ├── innings_2.json         # Ball-by-ball for innings 2
│   └── summary.json           # Precomputed aggregates
├── match_002/
│   └── ...
```

### Schema Definitions (Pydantic Models)

```python
# data/models.py

from pydantic import BaseModel

class MatchInfo(BaseModel):
    """Entry in the curated match library index."""
    match_id: str
    team_1: str
    team_2: str
    date: str                     # "2024-11-15"
    venue: str
    match_type: str               # "T20I", "IPL", etc.
    winner: str
    loser: str
    winning_margin: str           # "12 runs", "5 wickets"
    toss_winner: str
    toss_decision: str            # "bat", "field"
    player_of_match: str | None
    storyline_tags: list[str]     # ["powerplay_collapse", "death_overs_thriller"]
    description: str              # One-line storyline summary


class BallEvent(BaseModel):
    """Single delivery in ball-by-ball data."""
    over: int                     # 0-indexed over number
    ball: int                     # Ball within over (1-6, extras may extend)
    batter: str
    bowler: str
    non_striker: str
    runs_batter: int
    runs_extras: int
    runs_total: int
    extras_type: str | None       # "wide", "noball", "bye", "legbye", None
    wicket: bool
    wicket_type: str | None       # "bowled", "caught", "lbw", "run out", etc.
    wicket_fielder: str | None
    cumulative_runs: int          # Running total for innings
    cumulative_wickets: int       # Running total for innings
    phase: str                    # "powerplay", "middle", "death"


class InningsData(BaseModel):
    """Full ball-by-ball data for one innings."""
    innings_number: int           # 1 or 2
    batting_team: str
    bowling_team: str
    total_runs: int
    total_wickets: int
    total_overs: float            # e.g. 19.4
    run_rate: float
    balls: list[BallEvent]


class PhaseStats(BaseModel):
    """Aggregated stats for a phase (powerplay/middle/death)."""
    phase: str
    overs: str                    # "1-6", "7-15", "16-20"
    runs: int
    wickets: int
    run_rate: float
    boundaries: int               # 4s
    sixes: int
    dot_ball_pct: float


class PartnershipRecord(BaseModel):
    """A batting partnership."""
    wicket_number: int
    batter_1: str
    batter_2: str
    runs: int
    balls: int
    run_rate: float
    contribution_pct: float       # Percentage of innings total


class BowlingMatchup(BaseModel):
    """Performance of a bowler against a specific batter."""
    bowler: str
    batter: str
    balls: int
    runs_conceded: int
    wickets: int
    dot_balls: int
    economy: float


class ExtrasBreakdown(BaseModel):
    """Extras summary for an innings."""
    total_extras: int
    wides: int
    no_balls: int
    byes: int
    leg_byes: int
    penalty: int


class MatchSummary(BaseModel):
    """Precomputed aggregates for quick tool responses."""
    match_id: str
    team_1: str
    team_2: str
    winner: str
    loser: str
    winning_margin: str
    innings_1_total: str          # "186/4 (20 overs)"
    innings_2_total: str          # "174/8 (20 overs)"
    innings_1_phases: list[PhaseStats]
    innings_2_phases: list[PhaseStats]
    innings_1_partnerships: list[PartnershipRecord]
    innings_2_partnerships: list[PartnershipRecord]
    innings_1_bowling_matchups: list[BowlingMatchup]
    innings_2_bowling_matchups: list[BowlingMatchup]
    innings_1_extras: ExtrasBreakdown
    innings_2_extras: ExtrasBreakdown
    innings_1_progression: list[dict]  # [{over, runs, cumulative, wickets}]
    innings_2_progression: list[dict]
```

### Data Loader Interface

```python
# data/loader.py

from pathlib import Path
from .models import MatchInfo, InningsData, MatchSummary

DATA_DIR = Path(__file__).resolve().parent.parent.parent.parent / "data" / "matches"

def load_match_library() -> list[MatchInfo]:
    """Return all curated matches from match_library.json."""
    ...

def load_match_metadata(match_id: str) -> MatchInfo:
    """Return metadata for a single match."""
    ...

def load_innings(match_id: str, innings_number: int) -> InningsData:
    """Return ball-by-ball data for one innings."""
    ...

def load_summary(match_id: str) -> MatchSummary:
    """Return precomputed aggregates for a match."""
    ...
```

The loader functions read JSON from disk and parse into Pydantic models. To swap to BigQuery in the future, replace these function bodies with SQL queries returning the same model types.

### Curated Match Library

The MVP should include 8-12 T20 matches selected for rich analytical storylines.

**Selection criteria:**

- Complete ball-by-ball data available
- Both innings present
- Meaningful phase-level dynamics (powerplay collapse, death-overs drama, etc.)
- Detectable pivot moments
- Interesting final explanation

**Storyline diversity (target at least one match per tag):**

| Tag | Example Scenario |
|-----|-----------------|
| `powerplay_collapse` | Batting team lost 3+ wickets in overs 1-6 |
| `middle_over_squeeze` | Run rate dropped significantly in overs 7-15 |
| `death_over_failure` | Team collapsed or failed to accelerate in overs 16-20 |
| `top_order_failure` | Top 3 batters scored below 40 combined |
| `finisher_heroics` | Late lower-order innings nearly won/lost the match |
| `bowling_matchup_dominance` | One bowler's spell was decisive |
| `extras_cost` | Extras exceeded 15 runs, affecting the margin |
| `partnership_breakdown` | No partnership exceeded 30 runs |
| `close_chase` | Match decided by fewer than 10 runs |
| `toss_factor` | Conditions clearly favored one side |

Each match entry in `match_library.json` includes `storyline_tags` and a `description` to help the user understand what makes the match interesting before analysis.

---

## 4. Tool Definitions

Tools follow the Gemini `FunctionDeclaration` pattern from the gift_whisperer reference. Each tool has:

1. A Python function in `tools/cricket.py` that reads local JSON
2. A `FunctionDeclaration` schema in `tools/declarations.py`
3. A registry entry mapping name → function

### Tool Schemas

```python
# tools/declarations.py

from google.genai import types

TOOL_DECLARATIONS = [
    types.FunctionDeclaration(
        name="get_match_summary",
        description=(
            "Get a high-level summary of the match including teams, scores, "
            "winner, winning margin, toss result, and player of the match. "
            "Call this first to understand the match context."
        ),
        parameters=types.Schema(
            type="OBJECT",
            properties={
                "match_id": types.Schema(
                    type="STRING",
                    description="The unique match identifier.",
                ),
            },
            required=["match_id"],
        ),
    ),

    types.FunctionDeclaration(
        name="get_innings_progression",
        description=(
            "Get the over-by-over run progression and wicket timeline for "
            "a specific innings. Returns cumulative runs, wickets per over, "
            "and run rate. Use this for worm chart data and to identify "
            "scoring patterns across the innings."
        ),
        parameters=types.Schema(
            type="OBJECT",
            properties={
                "match_id": types.Schema(
                    type="STRING",
                    description="The unique match identifier.",
                ),
                "innings_number": types.Schema(
                    type="INTEGER",
                    description="Innings number: 1 for first innings, 2 for second innings.",
                ),
            },
            required=["match_id", "innings_number"],
        ),
    ),

    types.FunctionDeclaration(
        name="get_phase_performance",
        description=(
            "Get aggregated batting and bowling stats broken down by match "
            "phase: powerplay (overs 1-6), middle overs (7-15), and death "
            "overs (16-20). Returns runs, wickets, run rate, boundaries, "
            "sixes, and dot ball percentage per phase. Use this to test "
            "hypotheses about phase-specific performance."
        ),
        parameters=types.Schema(
            type="OBJECT",
            properties={
                "match_id": types.Schema(
                    type="STRING",
                    description="The unique match identifier.",
                ),
                "innings_number": types.Schema(
                    type="INTEGER",
                    description="Innings number: 1 or 2.",
                ),
            },
            required=["match_id", "innings_number"],
        ),
    ),

    types.FunctionDeclaration(
        name="get_partnerships",
        description=(
            "Get the batting partnership breakdown for an innings. Returns "
            "each partnership's runs, balls faced, run rate, and contribution "
            "percentage. Use this to evaluate top-order vs middle/lower-order "
            "performance and identify partnership failures."
        ),
        parameters=types.Schema(
            type="OBJECT",
            properties={
                "match_id": types.Schema(
                    type="STRING",
                    description="The unique match identifier.",
                ),
                "innings_number": types.Schema(
                    type="INTEGER",
                    description="Innings number: 1 or 2.",
                ),
            },
            required=["match_id", "innings_number"],
        ),
    ),

    types.FunctionDeclaration(
        name="get_bowling_matchups",
        description=(
            "Get bowler-vs-batter matchup statistics for an innings. Returns "
            "balls bowled, runs conceded, wickets taken, dot balls, and economy "
            "rate for each bowler-batter pair. Use this to identify decisive "
            "bowling spells or exploited matchups."
        ),
        parameters=types.Schema(
            type="OBJECT",
            properties={
                "match_id": types.Schema(
                    type="STRING",
                    description="The unique match identifier.",
                ),
                "innings_number": types.Schema(
                    type="INTEGER",
                    description="Innings number: 1 or 2.",
                ),
            },
            required=["match_id", "innings_number"],
        ),
    ),

    types.FunctionDeclaration(
        name="get_extras_summary",
        description=(
            "Get the extras breakdown for an innings: wides, no-balls, byes, "
            "leg byes, and penalty runs. Use this to evaluate whether extras "
            "materially affected the match margin."
        ),
        parameters=types.Schema(
            type="OBJECT",
            properties={
                "match_id": types.Schema(
                    type="STRING",
                    description="The unique match identifier.",
                ),
                "innings_number": types.Schema(
                    type="INTEGER",
                    description="Innings number: 1 or 2.",
                ),
            },
            required=["match_id", "innings_number"],
        ),
    ),
]

TOOL_REGISTRY: dict[str, callable] = {
    "get_match_summary": cricket.get_match_summary,
    "get_innings_progression": cricket.get_innings_progression,
    "get_phase_performance": cricket.get_phase_performance,
    "get_partnerships": cricket.get_partnerships,
    "get_bowling_matchups": cricket.get_bowling_matchups,
    "get_extras_summary": cricket.get_extras_summary,
}
```

### Tool Implementations

```python
# tools/cricket.py

from wicketwise.data.loader import load_summary, load_innings

def get_match_summary(match_id: str) -> dict:
    """Return high-level match summary."""
    try:
        summary = load_summary(match_id)
        return {
            "match_id": summary.match_id,
            "team_1": summary.team_1,
            "team_2": summary.team_2,
            "winner": summary.winner,
            "loser": summary.loser,
            "winning_margin": summary.winning_margin,
            "innings_1_total": summary.innings_1_total,
            "innings_2_total": summary.innings_2_total,
        }
    except FileNotFoundError:
        return {"error": f"Match {match_id} not found."}


def get_innings_progression(match_id: str, innings_number: int) -> dict:
    """Return over-by-over progression for an innings."""
    try:
        summary = load_summary(match_id)
        progression = (
            summary.innings_1_progression
            if innings_number == 1
            else summary.innings_2_progression
        )
        return {
            "match_id": match_id,
            "innings_number": innings_number,
            "overs": progression,
        }
    except FileNotFoundError:
        return {"error": f"Match {match_id} not found."}


def get_phase_performance(match_id: str, innings_number: int) -> dict:
    """Return phase-level aggregates (powerplay, middle, death)."""
    try:
        summary = load_summary(match_id)
        phases = (
            summary.innings_1_phases
            if innings_number == 1
            else summary.innings_2_phases
        )
        return {
            "match_id": match_id,
            "innings_number": innings_number,
            "phases": [p.model_dump() for p in phases],
        }
    except FileNotFoundError:
        return {"error": f"Match {match_id} not found."}


def get_partnerships(match_id: str, innings_number: int) -> dict:
    """Return partnership breakdown for an innings."""
    try:
        summary = load_summary(match_id)
        partnerships = (
            summary.innings_1_partnerships
            if innings_number == 1
            else summary.innings_2_partnerships
        )
        return {
            "match_id": match_id,
            "innings_number": innings_number,
            "partnerships": [p.model_dump() for p in partnerships],
        }
    except FileNotFoundError:
        return {"error": f"Match {match_id} not found."}


def get_bowling_matchups(match_id: str, innings_number: int) -> dict:
    """Return bowler-vs-batter matchup stats."""
    try:
        summary = load_summary(match_id)
        matchups = (
            summary.innings_1_bowling_matchups
            if innings_number == 1
            else summary.innings_2_bowling_matchups
        )
        return {
            "match_id": match_id,
            "innings_number": innings_number,
            "matchups": [m.model_dump() for m in matchups],
        }
    except FileNotFoundError:
        return {"error": f"Match {match_id} not found."}


def get_extras_summary(match_id: str, innings_number: int) -> dict:
    """Return extras breakdown for an innings."""
    try:
        summary = load_summary(match_id)
        extras = (
            summary.innings_1_extras
            if innings_number == 1
            else summary.innings_2_extras
        )
        return {
            "match_id": match_id,
            "innings_number": innings_number,
            "extras": extras.model_dump(),
        }
    except FileNotFoundError:
        return {"error": f"Match {match_id} not found."}
```

### Gemini Client Setup

```python
# tools/declarations.py (client section)

import os
import google.genai as genai
from google.genai.errors import ServerError, ClientError
import tenacity

def create_genai_client() -> genai.Client:
    """Create a Gemini client using AI Studio."""
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable must be set.")
    return genai.Client(api_key=api_key)


def _is_retryable(exc: BaseException) -> bool:
    if isinstance(exc, ServerError):
        return True
    if isinstance(exc, ClientError) and exc.code == 429:
        return True
    return False


_retryer = tenacity.Retrying(
    retry=tenacity.retry_if_exception(_is_retryable),
    wait=tenacity.wait_exponential(multiplier=2, min=4, max=60)
    + tenacity.wait_random(0, 2),
    stop=tenacity.stop_after_attempt(6),
    reraise=True,
)


def gemini_generate_with_retry(client, *, model, contents, config):
    """Call Gemini with exponential backoff on transient errors."""
    def _call():
        return client.models.generate_content(
            model=model, contents=contents, config=config
        )
    return _retryer(_call)
```

---

## 5. Agent Loop Design

### Overview

The agent loop drives a multi-turn Gemini conversation through structured reasoning phases. It is implemented as a Python generator that yields `AgentEvent` objects, allowing the caller to consume events incrementally and update the analysis state.

### Reasoning Phases

```
Plan → Evidence (1..N tool calls) → Judge → Pivot → Counterfactual
→ Attribution → Verdict → Self-Check
```

Each phase produces structured JSON output tagged with a `reasoning_type`.

### Phase Output Schemas

```python
# agent/schemas.py

from pydantic import BaseModel
from typing import Literal

class PlanOutput(BaseModel):
    reasoning_type: Literal["planning"]
    hypotheses: list[str]           # From fixed taxonomy
    investigation_order: list[str]  # Prioritized hypothesis list
    planned_tools: list[str]        # Tools the agent intends to call
    rationale: str


class EvidenceOutput(BaseModel):
    reasoning_type: Literal["lookup"]
    evidence_id: str                # e.g. "EVID-001"
    source_tool: str
    data_summary: str
    supported_claim: str
    confidence: Literal["high", "medium", "low"]
    related_hypothesis: str


class JudgmentOutput(BaseModel):
    reasoning_type: Literal["causal_analysis"]
    hypothesis: str
    status: Literal["supported", "partially_supported", "refuted", "unknown"]
    confidence: float               # 0.0 to 1.0
    evidence_ids: list[str]
    explanation: str


class PivotMoment(BaseModel):
    reasoning_type: Literal["comparison"]
    over_or_ball: str               # e.g. "Over 14.3"
    actual_event: str
    state_before: str
    state_after: str
    win_probability_swing: str      # e.g. "-22%"
    why_it_mattered: str
    evidence_ids: list[str]


class CounterfactualOutput(BaseModel):
    reasoning_type: Literal["counterfactual"]
    actual_event: str
    counterfactual_assumption: str
    estimated_effect: str
    confidence: Literal["high", "medium", "low"]
    evidence_ids: list[str]
    caveat: str                     # Must be present


class FactorAttribution(BaseModel):
    reasoning_type: Literal["arithmetic"]
    factors: list[dict]             # [{name, percentage, evidence_ids}]
    total_pct: int                  # Must equal 100


class VerdictOutput(BaseModel):
    reasoning_type: Literal["synthesis"]
    headline: str
    short_verdict: str
    detailed_explanation: str
    main_cause: str
    secondary_causes: list[str]
    pivot_summary: str
    confidence: Literal["high", "medium", "low"]
    evidence_ids: list[str]


class SelfCheckOutput(BaseModel):
    reasoning_type: Literal["verification"]
    checks: list[dict]              # [{check, passed, detail}]
    all_passed: bool
    issues_found: list[str]
```

### Agent Event Model

```python
# agent/loop.py

from dataclasses import dataclass
from typing import Any, Literal

@dataclass
class AgentEvent:
    """A single event emitted by the agent loop."""
    phase: str                       # "plan", "evidence", "judge", etc.
    reasoning_type: str              # Tag for display
    summary: str                     # Human-readable one-line summary
    data: dict[str, Any]             # Structured output (parsed from Gemini JSON)
    tool_name: str | None = None     # If this event involved a tool call
    tool_args: dict | None = None    # Tool call arguments
    tool_result: dict | None = None  # Tool call result
```

### Generator-Based Loop

```python
# agent/loop.py (sketch)

from typing import Generator
from google.genai import types
from wicketwise.tools.declarations import (
    TOOL_DECLARATIONS, TOOL_REGISTRY, create_genai_client,
    gemini_generate_with_retry,
)
from wicketwise.agent.prompts import build_system_prompt
from wicketwise.config import get_config

def run_agent_loop(
    match_id: str,
    losing_team: str,
    match_context: dict,
) -> Generator[AgentEvent, None, None]:
    """
    Drive a multi-turn Gemini conversation through the reasoning phases.

    Yields AgentEvent objects as the analysis progresses.
    The caller is responsible for updating AnalysisState with each event.
    """
    config = get_config()
    client = create_genai_client()

    system_prompt = build_system_prompt(
        match_id=match_id,
        losing_team=losing_team,
        match_context=match_context,
    )

    contents: list[types.Content] = []
    gen_config = types.GenerateContentConfig(
        system_instruction=system_prompt,
        tools=[types.Tool(function_declarations=TOOL_DECLARATIONS)],
        temperature=0.2,
        response_mime_type="application/json",
    )

    # Initial user message to start investigation
    contents.append(
        types.Content(
            role="user",
            parts=[types.Part(text=(
                f"Investigate why {losing_team} lost match {match_id}. "
                "Begin with the Plan phase."
            ))],
        )
    )

    max_turns = 20  # Safety limit
    for turn in range(max_turns):
        response = gemini_generate_with_retry(
            client,
            model=config["gemini_model"],
            contents=contents,
            config=gen_config,
        )

        candidate = response.candidates[0]

        # Process each part in the response
        for part in candidate.content.parts:
            # Handle tool calls
            if part.function_call:
                fc = part.function_call
                tool_fn = TOOL_REGISTRY.get(fc.name)
                if tool_fn is None:
                    tool_result = {"error": f"Unknown tool: {fc.name}"}
                else:
                    tool_result = tool_fn(**fc.args)

                yield AgentEvent(
                    phase="evidence",
                    reasoning_type="lookup",
                    summary=f"Called {fc.name}",
                    data=tool_result,
                    tool_name=fc.name,
                    tool_args=dict(fc.args),
                    tool_result=tool_result,
                )

                # Add tool call and result to conversation
                contents.append(candidate.content)
                contents.append(
                    types.Content(
                        role="user",
                        parts=[types.Part(
                            function_response=types.FunctionResponse(
                                name=fc.name,
                                response=tool_result,
                            )
                        )],
                    )
                )

            # Handle text (JSON) responses
            elif part.text:
                parsed = _parse_phase_output(part.text)
                yield AgentEvent(
                    phase=parsed.get("phase", "unknown"),
                    reasoning_type=parsed.get("reasoning_type", "unknown"),
                    summary=_summarize(parsed),
                    data=parsed,
                )

                # Add assistant response to history
                contents.append(candidate.content)

                # Check for completion
                if parsed.get("phase") == "self_check":
                    return

                # Prompt next phase
                contents.append(
                    types.Content(
                        role="user",
                        parts=[types.Part(text="Continue to the next phase.")],
                    )
                )
```

### System Prompt Structure

```python
# agent/prompts.py (outline)

SYSTEM_PROMPT_TEMPLATE = """
You are WicketWise, an expert cricket match analyst. You investigate why
a team lost a T20 match using structured reasoning and data tools.

## Your reasoning process

You MUST follow these phases in order:

### Phase 1: Plan (reasoning_type: "planning")
- Select 5-7 hypotheses from the fixed taxonomy below.
- Prioritize by likely relevance given the match context.
- List the tools you plan to call.
- Output JSON with schema: {plan_schema}

### Phase 2: Evidence (reasoning_type: "lookup")
- Call tools to gather data for each hypothesis.
- After receiving tool results, create evidence objects.
- Each evidence object has an ID (EVID-001, EVID-002, ...).
- Output JSON with schema: {evidence_schema}

### Phase 3: Judge (reasoning_type: "causal_analysis")
- Evaluate each hypothesis against collected evidence.
- Assign status: supported, partially_supported, refuted, or unknown.
- Assign confidence score (0.0-1.0).
- Cite specific evidence IDs.
- Output JSON with schema: {judgment_schema}

### Phase 4: Pivot Moments (reasoning_type: "comparison")
- Identify 2-3 decisive moments where the match shifted.
- Include over/ball, what happened, state before/after, win probability swing.
- Output JSON with schema: {pivot_schema}

### Phase 5: Counterfactuals (reasoning_type: "counterfactual")
- For each pivot moment, estimate what might have changed under a limited
  alternate assumption.
- ALWAYS label these as estimates, not facts.
- Include a caveat on every counterfactual.
- Output JSON with schema: {counterfactual_schema}

### Phase 6: Attribution (reasoning_type: "arithmetic")
- Assign percentage weights to confirmed causal factors.
- Factors MUST sum to exactly 100%.
- Only include factors with supporting evidence.
- Output JSON with schema: {attribution_schema}

### Phase 7: Verdict (reasoning_type: "synthesis")
- Write a professional post-match verdict.
- Include headline, main cause, secondary causes, pivot summary.
- Every claim must reference evidence IDs.
- Output JSON with schema: {verdict_schema}

### Phase 8: Self-Check (reasoning_type: "verification")
- Verify: all numerical claims cited, all causal claims cited,
  factors sum to 100%, unsupported claims removed, counterfactuals
  labeled as estimates.
- Output JSON with schema: {self_check_schema}

## Fixed Hypothesis Taxonomy

Select from these hypotheses only:
1. Powerplay collapse
2. Middle-over slowdown
3. Death-overs failure
4. Top-order failure
5. Finisher failure
6. Bowling matchup failure
7. Fielding or extras cost
8. Toss or conditions factor
9. Partnership breakdown
10. Opponent outlier performance

## Rules

- NEVER invent statistics. All numbers must come from tool results.
- ALWAYS output valid JSON matching the specified schema.
- ALWAYS include reasoning_type in every output.
- If a tool fails, note the failure and proceed with available data.
- Do not expose raw chain-of-thought. Output structured analysis only.

## Match Context

Match ID: {match_id}
Losing team: {losing_team}
{match_context_block}
"""
```

### Error Handling and Fallback

- **Tool failure**: If a tool returns `{"error": ...}`, the agent notes the failure in the evidence phase and proceeds with remaining tools.
- **Parse failure**: If Gemini returns non-JSON text, the loop attempts to extract JSON from the response. If extraction fails, it prompts Gemini to re-output in JSON format (max 2 retries per phase).
- **Max turns**: The loop hard-stops after 20 turns to prevent runaway conversations.
- **Gemini API failure**: The retry wrapper handles transient errors. If all retries fail, the analysis state is set to `"failed"` with the error message.

---

## 6. Backend API (FastAPI)

### Route Definitions

```python
# main.py

from fastapi import FastAPI, BackgroundTasks
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import uuid

from wicketwise.dashboard.app import build_dashboard
from wicketwise.data.library import load_match_library
from wicketwise.data.loader import load_summary
from wicketwise.analysis.state import AnalysisState, analysis_store
from wicketwise.analysis.renderer import render_status_response

app = FastAPI(title="WicketWise")


# --- Models ---

class AnalyzeRequest(BaseModel):
    match_id: str
    losing_team: str


class AnalyzeResponse(BaseModel):
    analysis_id: str


# --- Routes ---

@app.get("/", response_class=HTMLResponse)
def dashboard():
    """Serve the Prefab UI dashboard as a self-contained HTML page."""
    return HTMLResponse(build_dashboard().html())


@app.get("/api/matches")
def list_matches():
    """Return the curated match library."""
    matches = load_match_library()
    return [m.model_dump() for m in matches]


@app.get("/api/match-data/{match_id}")
def get_match_data(match_id: str):
    """Return match summary and innings progression data."""
    summary = load_summary(match_id)
    return summary.model_dump()


@app.post("/api/analyze")
def start_analysis(
    request: AnalyzeRequest,
    background_tasks: BackgroundTasks,
):
    """Start a background analysis and return an analysis_id."""
    analysis_id = str(uuid.uuid4())
    state = AnalysisState(
        analysis_id=analysis_id,
        match_id=request.match_id,
        losing_team=request.losing_team,
        status="running",
    )
    analysis_store[analysis_id] = state
    background_tasks.add_task(
        _run_analysis_background, analysis_id, request.match_id, request.losing_team
    )
    return AnalyzeResponse(analysis_id=analysis_id)


@app.get("/api/status/{analysis_id}")
def get_status(analysis_id: str):
    """
    Poll for analysis progress.

    Returns the current analysis status and Prefab UI component trees
    for each dashboard slot that has been updated.
    """
    state = analysis_store.get(analysis_id)
    if state is None:
        return {"error": "Analysis not found."}
    return render_status_response(state)
```

### Background Task Runner

```python
# main.py (continued)

from wicketwise.agent.loop import run_agent_loop
from wicketwise.data.loader import load_match_metadata

def _run_analysis_background(
    analysis_id: str, match_id: str, losing_team: str
):
    """Run the agent loop and update analysis state as events arrive."""
    state = analysis_store[analysis_id]
    try:
        metadata = load_match_metadata(match_id)
        match_context = metadata.model_dump()

        for event in run_agent_loop(match_id, losing_team, match_context):
            _update_state(state, event)

        state.status = "complete"
    except Exception as e:
        state.status = "failed"
        state.error = str(e)


def _update_state(state: AnalysisState, event):
    """Apply an agent event to the analysis state."""
    state.trace_events.append({
        "phase": event.phase,
        "reasoning_type": event.reasoning_type,
        "summary": event.summary,
    })

    if event.phase == "plan":
        state.plan = event.data
    elif event.phase == "evidence":
        state.evidence_ledger.append(event.data)
    elif event.phase == "judge":
        state.hypotheses.append(event.data)
    elif event.phase == "pivot":
        state.pivot_moments.append(event.data)
    elif event.phase == "counterfactual":
        state.counterfactuals.append(event.data)
    elif event.phase == "attribution":
        state.factor_attribution = event.data
    elif event.phase == "verdict":
        state.final_verdict = event.data
    elif event.phase == "self_check":
        state.self_check = event.data
```

### In-Memory Analysis State Store

```python
# analysis/state.py

from dataclasses import dataclass, field
from typing import Any

@dataclass
class AnalysisState:
    analysis_id: str
    match_id: str
    losing_team: str
    status: str = "idle"              # idle | running | complete | failed
    error: str | None = None
    plan: dict | None = None
    trace_events: list[dict] = field(default_factory=list)
    evidence_ledger: list[dict] = field(default_factory=list)
    hypotheses: list[dict] = field(default_factory=list)
    pivot_moments: list[dict] = field(default_factory=list)
    counterfactuals: list[dict] = field(default_factory=list)
    factor_attribution: dict | None = None
    final_verdict: dict | None = None
    self_check: dict | None = None

# Global in-memory store (single-process MVP)
analysis_store: dict[str, AnalysisState] = {}
```

---

## 7. Dashboard UI (Prefab UI)

### Architecture

The dashboard is a single `PrefabApp` served as HTML from `GET /`. It uses:

- **Slots** for dynamic content injection (server builds Prefab component trees, client renders them)
- **SetInterval** for polling analysis progress
- **Fetch** for API calls from the browser
- **Rx** expressions for reactive state bindings
- **ForEach** for rendering lists (trace events, evidence rows, hypothesis cards)
- **If/Else** for conditional rendering based on analysis status

### Full Dashboard Layout

```python
# dashboard/app.py

from prefab_ui.app import PrefabApp
from prefab_ui.components import *
from prefab_ui.actions import Fetch, SetState, SetInterval, ShowToast
from prefab_ui.rx import Rx, RESULT, ERROR, EVENT

def build_dashboard() -> PrefabApp:

    status = Rx("analysis_status")
    match_id = Rx("selected_match_id")

    with Column(gap=6, css_class="max-w-7xl mx-auto p-6") as view:

        # ── Top Area ─────────────────────────────────
        _build_header(match_id, status)

        # ── Match Summary (shown after match selection) ──
        with If(f"{match_id} != ''"):
            Slot("match_summary_slot")

        # ── Main Dashboard (shown during/after analysis) ──
        with If(f"{status} == 'running' || {status} == 'complete'"):

            # Worm chart + Reasoning trace side by side
            with Grid(columns={"default": 1, "lg": [3, 2]}, gap=4):
                Slot("worm_chart_slot")
                Slot("trace_slot")

            # Hypothesis cards + Evidence ledger
            with Grid(columns={"default": 1, "lg": 2}, gap=4):
                Slot("hypotheses_slot")
                Slot("evidence_slot")

            # Factor attribution
            Slot("attribution_slot")

            # Pivot + Counterfactual cards
            with Grid(columns={"default": 1, "md": 2}, gap=4):
                Slot("pivots_slot")
                Slot("counterfactuals_slot")

            # Verdict + Self-check
            Slot("verdict_slot")
            Slot("self_check_slot")

    return PrefabApp(
        title="WicketWise",
        view=view,
        state={
            "selected_match_id": "",
            "selected_match": None,
            "matches": [],
            "analysis_status": "idle",
            "analysis_id": "",
            # Slot content (populated by server during polling)
            "match_summary_slot": None,
            "worm_chart_slot": None,
            "trace_slot": None,
            "hypotheses_slot": None,
            "evidence_slot": None,
            "attribution_slot": None,
            "pivots_slot": None,
            "counterfactuals_slot": None,
            "verdict_slot": None,
            "self_check_slot": None,
        },
        on_mount=Fetch.get(
            "/api/matches",
            on_success=SetState("matches", RESULT),
        ),
    )
```

### Header Component

```python
def _build_header(match_id, status):
    with Card():
        with CardHeader():
            CardTitle("WicketWise")
            CardDescription(
                "Watch an AI analyst investigate the match, not just summarize it."
            )

        with CardContent():
            with Row(gap=4, align="end"):
                # Match selector dropdown
                with Select(
                    name="selected_match_id",
                    placeholder="Select a match...",
                ):
                    with ForEach("matches") as match:
                        SelectOption(
                            value=match.match_id,
                            label=f"{match.team_1} vs {match.team_2} — {match.date}",
                        )

                # Load match data when selected
                Button(
                    "Load Match",
                    variant="secondary",
                    on_click=Fetch.get(
                        f"/api/match-data/{match_id}",
                        on_success=[
                            SetState("selected_match", RESULT),
                            # Server will render match summary component tree
                            # but for MVP, we can build it client-side
                        ],
                    ),
                    disabled=(match_id == "").then("true", "false"),
                )

                # Analyze button
                Button(
                    f"Analyze why {Rx('selected_match.loser')} lost",
                    variant="default",
                    on_click=[
                        SetState("analysis_status", "running"),
                        Fetch.post(
                            "/api/analyze",
                            body={
                                "match_id": f"{match_id}",
                                "losing_team": "{{ selected_match.loser }}",
                            },
                            on_success=[
                                SetState("analysis_id", RESULT.analysis_id),
                                # Start polling
                                SetInterval(
                                    2000,
                                    while_="{{ analysis_status == 'running' }}",
                                    on_tick=Fetch.get(
                                        "/api/status/{{ analysis_id }}",
                                        on_success=_apply_status_updates(),
                                    ),
                                ),
                            ],
                            on_error=[
                                SetState("analysis_status", "failed"),
                                ShowToast(ERROR, variant="error"),
                            ],
                        ),
                    ],
                    disabled=(status == "running").then("true", "false"),
                )

        # Progress indicator
        with If("{{ analysis_status == 'running' }}"):
            with CardFooter():
                Loader(size="sm")
                Text("Analysis in progress...")

        with If("{{ analysis_status == 'complete' }}"):
            with CardFooter():
                Badge("Analysis Complete", variant="success")


def _apply_status_updates():
    """Return actions to apply polling response to slot states."""
    return [
        SetState("analysis_status", RESULT.status),
        SetState("match_summary_slot", RESULT.match_summary_slot),
        SetState("worm_chart_slot", RESULT.worm_chart_slot),
        SetState("trace_slot", RESULT.trace_slot),
        SetState("hypotheses_slot", RESULT.hypotheses_slot),
        SetState("evidence_slot", RESULT.evidence_slot),
        SetState("attribution_slot", RESULT.attribution_slot),
        SetState("pivots_slot", RESULT.pivots_slot),
        SetState("counterfactuals_slot", RESULT.counterfactuals_slot),
        SetState("verdict_slot", RESULT.verdict_slot),
        SetState("self_check_slot", RESULT.self_check_slot),
    ]
```

### Component Mapping Table

| Product Feature (Spec Section) | Prefab UI Components |
|-------------------------------|---------------------|
| **9.1 Match Selector** | `Select` + `SelectOption` via `ForEach("matches")`, `Button` for load/analyze |
| **9.2 Match Summary Header** | `Card` + `CardHeader` + `Grid` of `Metric` components (teams, scores, venue, toss, margin) + `Badge` for result |
| **9.3 Auditable Reasoning Trace** | `Card` containing `ForEach` over trace events → `Row` with `Badge` (reasoning type) + `Text` (summary) + `Muted` (sequence number) |
| **9.4 Evidence Ledger** | `DataTable` with columns: Evidence ID, Source Tool, Claim, Confidence (`Badge`), Related Hypothesis, Used in Verdict |
| **9.5 Hypothesis Cards** | `ForEach` → `Card` with `CardTitle` (hypothesis), `Badge` (status, variant mapped to status), `Progress` (confidence), `Text` (explanation), evidence ID references |
| **9.6 Worm Graph** | `LineChart` with two `ChartSeries` (innings 1 progression, innings 2 progression), `x_axis="over"` |
| **9.7 Pivot Moment Cards** | `ForEach` → `Card` with `Badge("Pivot")`, over/ball, actual event, state before/after, win probability swing, `Muted` (evidence IDs) |
| **9.8 Counterfactual Cards** | `ForEach` → `Card` with `Badge("Estimate", variant="warning")`, actual vs counterfactual, estimated effect, caveat in `Muted` |
| **9.9 Factor Attribution** | `BarChart(horizontal=True)` with single series showing percentage per factor, or `ForEach` → `Row` with `Text` (factor name) + `Progress` (percentage) |
| **9.10 Final Verdict** | Large `Card` with `H2` (headline), `Badge` (confidence), `Lead` (short verdict), `P` (detailed explanation), `Muted` (evidence references) |
| **9.11 Self-Check Panel** | `Card` with `ForEach` over checks → `Row` with `Badge` (pass/warning/fail variant) + `Text` (check name) + `Muted` (detail) |

---

## 8. State Model

### Client-Side State (Prefab UI)

Initial state set in `PrefabApp`:

```json
{
  "selected_match_id": "",
  "selected_match": null,
  "matches": [],
  "analysis_status": "idle",
  "analysis_id": "",
  "match_summary_slot": null,
  "worm_chart_slot": null,
  "trace_slot": null,
  "hypotheses_slot": null,
  "evidence_slot": null,
  "attribution_slot": null,
  "pivots_slot": null,
  "counterfactuals_slot": null,
  "verdict_slot": null,
  "self_check_slot": null
}
```

**State field roles:**

| Field | Type | Purpose |
|-------|------|---------|
| `selected_match_id` | `string` | Currently selected match in the dropdown |
| `selected_match` | `object \| null` | Full match summary data for display |
| `matches` | `array` | List of curated matches from `/api/matches` |
| `analysis_status` | `string` | Controls UI visibility: `"idle"`, `"running"`, `"complete"`, `"failed"` |
| `analysis_id` | `string` | UUID returned by `/api/analyze`, used in polling URL |
| `*_slot` | `object \| null` | Prefab component trees injected by the server via polling |

### Server-Side Analysis State

The `AnalysisState` dataclass (defined in Section 6) tracks all agent outputs. The renderer (Section 8.1 below) converts this state into Prefab component trees that the client injects via Slots.

### Slot-Based Rendering Flow

```
1. Agent loop yields AgentEvent
2. Background task updates AnalysisState fields
3. Client polls GET /api/status/{analysis_id}
4. Server calls render_status_response(state):
   - For each AnalysisState field that has data:
     - Build Prefab component tree (Python objects)
     - Serialize to JSON dict (via .model_dump())
   - Return JSON with slot keys + status
5. Client applies SetState for each slot
6. Prefab UI Slot components re-render with new trees
```

### Renderer (Analysis State → Prefab Component Trees)

```python
# analysis/renderer.py

from prefab_ui.components import *

def render_status_response(state) -> dict:
    """Convert AnalysisState to a dict of Prefab component trees for each slot."""
    response = {
        "status": state.status,
        "match_summary_slot": None,
        "worm_chart_slot": None,
        "trace_slot": None,
        "hypotheses_slot": None,
        "evidence_slot": None,
        "attribution_slot": None,
        "pivots_slot": None,
        "counterfactuals_slot": None,
        "verdict_slot": None,
        "self_check_slot": None,
    }

    # Build component trees for populated fields
    if state.trace_events:
        response["trace_slot"] = _render_trace(state.trace_events)

    if state.evidence_ledger:
        response["evidence_slot"] = _render_evidence(state.evidence_ledger)

    if state.hypotheses:
        response["hypotheses_slot"] = _render_hypotheses(state.hypotheses)

    if state.pivot_moments:
        response["pivots_slot"] = _render_pivots(state.pivot_moments)

    if state.counterfactuals:
        response["counterfactuals_slot"] = _render_counterfactuals(
            state.counterfactuals
        )

    if state.factor_attribution:
        response["attribution_slot"] = _render_attribution(
            state.factor_attribution
        )

    if state.final_verdict:
        response["verdict_slot"] = _render_verdict(state.final_verdict)

    if state.self_check:
        response["self_check_slot"] = _render_self_check(state.self_check)

    if state.error:
        response["error"] = state.error

    return response
```

Each `_render_*` function constructs Prefab UI components in Python (using the context manager DSL) and serializes them to JSON dicts suitable for Slot injection. For example:

```python
def _render_trace(trace_events: list[dict]) -> dict:
    """Build a scrollable trace card from accumulated events."""
    # Approach: build a static component tree with all current events
    # (not ForEach, since this is server-rendered, not state-bound)
    with Card() as card:
        with CardHeader():
            CardTitle("Auditable Reasoning Trace")
            Badge(f"{len(trace_events)} events", variant="secondary")
        with CardContent():
            with Column(gap=2, css_class="max-h-96 overflow-y-auto"):
                for i, event in enumerate(trace_events):
                    _status_variant = {
                        "planning": "default",
                        "lookup": "secondary",
                        "causal_analysis": "success",
                        "comparison": "warning",
                        "counterfactual": "warning",
                        "synthesis": "success",
                        "verification": "default",
                    }.get(event["reasoning_type"], "default")
                    with Row(gap=2, align="center"):
                        Muted(f"#{i + 1}")
                        Badge(
                            event["reasoning_type"],
                            variant=_status_variant,
                        )
                        Text(event["summary"])
    return card.model_dump()
```

---

## 9. Real-Time Updates

### Polling Mechanism

The dashboard uses Prefab UI's `SetInterval` with a `while_` condition to poll for analysis progress.

**Trigger**: When the user clicks "Analyze", the `on_success` handler of the `Fetch.post("/api/analyze")` call starts a polling interval:

```python
SetInterval(
    2000,                                          # Poll every 2 seconds
    while_="{{ analysis_status == 'running' }}",   # Stop when status changes
    on_tick=Fetch.get(
        "/api/status/{{ analysis_id }}",
        on_success=[
            SetState("analysis_status", RESULT.status),
            SetState("trace_slot", RESULT.trace_slot),
            SetState("hypotheses_slot", RESULT.hypotheses_slot),
            SetState("evidence_slot", RESULT.evidence_slot),
            SetState("worm_chart_slot", RESULT.worm_chart_slot),
            SetState("attribution_slot", RESULT.attribution_slot),
            SetState("pivots_slot", RESULT.pivots_slot),
            SetState("counterfactuals_slot", RESULT.counterfactuals_slot),
            SetState("verdict_slot", RESULT.verdict_slot),
            SetState("self_check_slot", RESULT.self_check_slot),
        ],
    ),
)
```

### Auto-Stop Conditions

The polling interval stops automatically when:

1. **Analysis completes**: Server returns `status: "complete"` → client sets `analysis_status = "complete"` → `while_` condition fails → interval stops.
2. **Analysis fails**: Server returns `status: "failed"` → same mechanism.
3. **SetInterval termination**: Prefab UI's `SetInterval` re-evaluates `while_` each tick. When it evaluates to falsy, the interval is cleared.

### Update Sequence (User-Visible)

```
t=0s   User clicks "Analyze" → status = "running", loader appears
t=2s   Poll: trace has 2 planning events → trace slot updates
t=4s   Poll: trace has 5 events, 2 evidence rows → trace + evidence update
t=6s   Poll: 3 hypotheses judged → hypothesis cards appear
t=8s   Poll: worm chart data available → chart renders
t=10s  Poll: pivot moments identified → pivot cards appear
t=12s  Poll: counterfactuals computed → counterfactual cards appear
t=14s  Poll: factor attribution ready → bar chart renders
t=16s  Poll: verdict generated → verdict panel appears
t=18s  Poll: self-check complete, status="complete" → self-check renders,
       polling stops, "Analysis Complete" badge appears
```

---

## 10. Configuration & Dependencies

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GEMINI_API_KEY` | Yes | — | Google AI Studio API key |
| `GEMINI_MODEL` | No | `gemini-2.0-flash-lite` | Gemini model identifier |
| `HOST` | No | `0.0.0.0` | FastAPI server host |
| `PORT` | No | `8000` | FastAPI server port |

### Configuration Module

```python
# config.py

import os

_DEFAULTS = {
    "gemini_model": "gemini-2.0-flash-lite",
    "host": "0.0.0.0",
    "port": "8000",
}

def get_config() -> dict[str, str]:
    return {
        "gemini_api_key": os.environ["GEMINI_API_KEY"],
        "gemini_model": os.environ.get("GEMINI_MODEL", _DEFAULTS["gemini_model"]),
        "host": os.environ.get("HOST", _DEFAULTS["host"]),
        "port": os.environ.get("PORT", _DEFAULTS["port"]),
    }
```

### pyproject.toml

```toml
[project]
name = "wicketwise"
version = "0.1.0"
description = "AI cricket match analyst — structured reasoning demo"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.30.0",
    "google-genai>=1.0.0",
    "prefab-ui>=0.1.0",
    "pydantic>=2.0.0",
    "tenacity>=9.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "httpx>=0.27.0",
    "ruff>=0.7.0",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/wicketwise"]

[tool.ruff]
line-length = 99
target-version = "py311"

[tool.pytest.ini_options]
testpaths = ["tests"]
```

### Setup Instructions

```bash
# Clone / enter project directory
cd WicketWise

# Install dependencies
uv sync

# Set environment variable
export GEMINI_API_KEY="your-api-key-here"

# Run the server
uv run uvicorn wicketwise.main:app --host 0.0.0.0 --port 8000

# Open browser
open http://localhost:8000
```

---

## 11. Implementation Sequence

### Phase 1: Foundation

1. **Project scaffolding**: Create `pyproject.toml`, `src/wicketwise/` module structure, empty `__init__.py` files.
2. **Data models**: Implement `data/models.py` with all Pydantic models.
3. **Mock data**: Create `data/matches/` with 2-3 curated match JSON files for development.
4. **Data loader**: Implement `data/loader.py` and `data/library.py`.
5. **Configuration**: Implement `config.py`.

### Phase 2: Tools & Agent

6. **Tool implementations**: Implement `tools/cricket.py` — all 6 tool functions reading from local JSON.
7. **Tool declarations**: Implement `tools/declarations.py` — `TOOL_DECLARATIONS`, `TOOL_REGISTRY`, Gemini client setup, retry wrapper.
8. **Agent schemas**: Implement `agent/schemas.py` — Pydantic models for each phase output.
9. **System prompt**: Implement `agent/prompts.py` — full prompt template with phase instructions and JSON schemas.
10. **Agent loop**: Implement `agent/loop.py` — generator-based multi-turn conversation.

### Phase 3: API & State

11. **Analysis state**: Implement `analysis/state.py` — `AnalysisState` dataclass and in-memory store.
12. **FastAPI routes**: Implement `main.py` — all endpoints, background task runner.
13. **Verify agent loop**: Run end-to-end with a test match, confirm events flow correctly.

### Phase 4: Dashboard

14. **Dashboard skeleton**: Implement `dashboard/app.py` — `PrefabApp` with Grid layout, Slots, match selector, polling setup.
15. **Renderer**: Implement `analysis/renderer.py` — convert `AnalysisState` → Prefab component trees for each slot.
16. **Integration test**: Verify polling loop works: select match → analyze → watch slots populate.

### Phase 5: Polish

17. **Expand match library**: Add remaining curated matches (target 8-12 total).
18. **Worm chart**: Wire up `LineChart` with innings progression data.
19. **Visual refinement**: Adjust card layouts, badge variants, spacing, responsive breakpoints.
20. **Error handling**: Add user-facing error messages for failed analyses, missing matches.
21. **Demo validation**: Run full demo script (product spec Section 14) end-to-end with 3+ matches.

---

## 12. Verification Checklist

### Product Feature Coverage

| Product Spec Section | Technical Design Location | Status |
|---------------------|--------------------------|--------|
| 9.1 Match Selector | Section 7: `Select` + `ForEach` + `Button` | Covered |
| 9.2 Match Summary Header | Section 7: `Card` + `Metric` components in `match_summary_slot` | Covered |
| 9.3 Auditable Reasoning Trace | Section 7 & 8: `trace_slot` with `ForEach` over trace events | Covered |
| 9.4 Evidence Ledger | Section 7: `DataTable` in `evidence_slot` | Covered |
| 9.5 Hypothesis Cards | Section 7: `ForEach` → `Card` with `Badge` + `Progress` in `hypotheses_slot` | Covered |
| 9.6 Worm Graph | Section 7: `LineChart` with two series in `worm_chart_slot` | Covered |
| 9.7 Pivot Moment Cards | Section 7: `ForEach` → `Card` in `pivots_slot` | Covered |
| 9.8 Counterfactual Cards | Section 7: `ForEach` → `Card` with `Badge("Estimate")` in `counterfactuals_slot` | Covered |
| 9.9 Factor Attribution | Section 7: `BarChart(horizontal=True)` or `Progress` bars in `attribution_slot` | Covered |
| 9.10 Final Verdict | Section 7: Large `Card` with `H2`, `Badge`, `Lead`, `P` in `verdict_slot` | Covered |
| 9.11 Self-Check Panel | Section 7: `ForEach` over checks → `Badge` (pass/fail) in `self_check_slot` | Covered |

### Prefab UI Component Verification

All referenced Prefab UI components exist in the framework:

| Component | Verified In |
|-----------|------------|
| `PrefabApp`, `Slot` | `prefab_ui/app.py`, `prefab_ui/components/slot.py` |
| `Grid`, `GridItem`, `Row`, `Column` | `prefab_ui/components/grid.py`, layout modules |
| `Card`, `CardHeader`, `CardTitle`, `CardDescription`, `CardContent`, `CardFooter` | `prefab_ui/components/card.py` |
| `Select`, `SelectOption` | `prefab_ui/components/select.py` |
| `Button`, `Badge`, `Text`, `Muted`, `H2`, `Lead`, `P` | Typography and display modules |
| `DataTable`, `DataTableColumn` | `prefab_ui/components/data_table.py` |
| `LineChart`, `BarChart`, `ChartSeries` | `prefab_ui/components/charts/` |
| `Progress`, `Metric`, `Loader` | Data display modules |
| `ForEach`, `If`, `Else` | `prefab_ui/components/control_flow/` |
| `Fetch`, `SetState`, `SetInterval`, `ShowToast` | `prefab_ui/actions/` |
| `Rx`, `RESULT`, `ERROR`, `EVENT` | `prefab_ui/rx/` |

### Data Consistency

| Concern | Verification |
|---------|-------------|
| State model ↔ API responses | `/api/status` returns keys matching client state slot names |
| API responses ↔ Component bindings | Renderer builds component trees from `AnalysisState` fields; Slots inject by key |
| Tool outputs ↔ Agent schemas | Tool functions return dicts matching expected evidence/data structures |
| Agent schemas ↔ Renderer inputs | `AnalysisState` fields match agent phase outputs; renderer reads these fields |

### Mock Data → BigQuery Swap Path

The data layer is designed for clean replacement:

1. **Interface boundary**: Only `data/loader.py` functions touch the filesystem. All consumers import from `data.loader`.
2. **Type contract**: Functions return Pydantic models (`MatchInfo`, `InningsData`, `MatchSummary`). BigQuery adapter returns the same types.
3. **Swap procedure**: Replace `load_*` function bodies with BigQuery SQL queries + result parsing. No changes needed in tools, agent, API, or dashboard.
4. **No file path leakage**: Tool functions call `load_summary(match_id)`, not `open("data/matches/...")`.
