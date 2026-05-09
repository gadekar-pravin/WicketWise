# Technical Specification v2: WicketWise

## 1. Architecture

WicketWise is a standalone FastAPI web app with a Prefab UI dashboard, a BigQuery-backed cricket data layer, and a single Gemini-powered analysis loop.

The MVP must demonstrate the product promise:

> The AI does not merely answer. It investigates.

The UI must show the investigation as structured, auditable events without exposing raw private chain-of-thought.

### Runtime Shape

```
Browser
  PrefabApp.html()
  Fetch / SetState / SetInterval / Slot
    |
    | HTTP
    v
FastAPI
  GET  /                         -> Prefab UI app HTML
  GET  /api/matches              -> curated match library
  GET  /api/match-data/{match_id}-> match summary + chart data
  POST /api/analyze              -> start analysis for match_id
  GET  /api/status/{analysis_id} -> analysis state + slot component trees
    |
    v
Agent + Tools
  Gemini tool loop
  Cricket data tools
  Evidence normalization
    |
    v
BigQuery
  Curated T20 match data
  Ball-by-ball rows
  Precomputed aggregates and pivot candidates
```

### Key Decisions

- The MVP runtime data source is BigQuery.
- Local fixture data is allowed only for tests, mocked demos, and offline contract validation.
- The app target is a standalone FastAPI web app, not a FastMCP-hosted app.
- Prefab UI is the primary dashboard framework.
- The dashboard uses polling with `SetInterval`; do not claim true server streaming unless SSE is implemented later.
- Start analysis with only `match_id`; derive `losing_team` server-side from match metadata.
- Use `PrefabApp.to_json()` for component-tree tests.
- Keep the canonical analysis output as framework-independent JSON; Prefab renders that state.

### Project Structure

```
WicketWise/
+-- pyproject.toml
+-- product_spec.md
+-- technical_spec.md
+-- technical_spec_v2.md
+-- src/
|   +-- wicketwise/
|       +-- main.py
|       +-- config.py
|       +-- agent/
|       |   +-- loop.py
|       |   +-- prompts.py
|       |   +-- schemas.py
|       +-- analysis/
|       |   +-- state.py
|       |   +-- renderer.py
|       +-- dashboard/
|       |   +-- app.py
|       +-- data/
|       |   +-- bigquery_client.py
|       |   +-- repository.py
|       |   +-- schemas.py
|       +-- tools/
|           +-- cricket.py
|           +-- declarations.py
+-- tests/
    +-- fixtures/
    +-- ...
```

### Dependencies

Required runtime dependencies:

- `fastapi`
- `uvicorn[standard]`
- `prefab-ui`
- `google-cloud-bigquery`
- `google-genai`
- `pydantic`
- `tenacity`

Development dependencies:

- `pytest`
- `httpx`
- `ruff`

### Configuration

Environment variables:

| Variable | Required | Purpose |
| --- | --- | --- |
| `GOOGLE_CLOUD_PROJECT` | Yes | BigQuery project for curated cricket data. |
| `BIGQUERY_DATASET` | Yes | Dataset containing WicketWise tables or views. |
| `GEMINI_API_KEY` | Yes for live Gemini mode | Gemini API key. Not required for mock mode tests. |
| `GEMINI_MODEL` | No | Defaults to the product-approved Gemini 3.1 Flash-Lite model identifier. |
| `ANALYSIS_MODE` | No | `gemini` or `mock`; default `gemini` for runtime, `mock` in tests. |
| `HOST` | No | Default `0.0.0.0`. |
| `PORT` | No | Default `8000`. |

The code should keep the model identifier in config, not scattered through prompts or tests.

### GCP Project & Authentication Setup

> **Status: COMPLETE.** The GCP project, dataset, all 7 BigQuery tables, and seed data (10 matches, 806 rows) are deployed and verified (25/25 checks pass). No setup steps remain — the environment is ready for live development and demos.

The live BigQuery environment uses a dedicated GCP project.

| Setting | Value |
| --- | --- |
| Project ID | `wicketwise-demo` |
| Dataset | `cricket` |
| Location | `US` |
| Billing Account | Linked to active billing account |

#### Initial Setup (one-time)

The interactive setup script handles project creation, billing, API enablement, dataset creation, and ADC login:

```bash
bash scripts/gcp_setup.sh
```

Or run the steps manually:

```bash
# 1. Authenticate with personal Google account
gcloud auth login <your-email>

# 2. Create project
gcloud projects create wicketwise-demo --name="WicketWise Demo"

# 3. Link billing (use `gcloud billing accounts list` to find open account)
gcloud billing projects link wicketwise-demo --billing-account=<ACCOUNT_ID>

# 4. Enable BigQuery API
gcloud services enable bigquery.googleapis.com --project=wicketwise-demo

# 5. Create dataset
bq mk --location=US --dataset wicketwise-demo:cricket

# 6. Set up Application Default Credentials for local Python access
gcloud auth application-default login --project=wicketwise-demo
```

#### Authentication for Local Development

The Python `google-cloud-bigquery` client uses Application Default Credentials (ADC). After running `gcloud auth application-default login`, credentials are stored at `~/.config/gcloud/application_default_credentials.json` and picked up automatically — no service account key files needed for local dev.

#### Seeding Tables

Create tables and load seed data (idempotent — safe to re-run):

```bash
GOOGLE_CLOUD_PROJECT=wicketwise-demo BIGQUERY_DATASET=cricket uv run python scripts/seed_bq.py
```

Verify all tables and data integrity (read-only, 25 checks):

```bash
GOOGLE_CLOUD_PROJECT=wicketwise-demo BIGQUERY_DATASET=cricket uv run python scripts/verify_bq.py
```

#### Running the App Against Live BigQuery

```bash
GOOGLE_CLOUD_PROJECT=wicketwise-demo BIGQUERY_DATASET=cricket uv run uvicorn wicketwise.main:app --reload
```

## 2. Data Contracts

The BigQuery layer should expose repository functions. Tools and routes must not issue SQL directly.

### BigQuery Dataset

The MVP can use tables or views, but the repository must expose these logical data contracts:

- Curated match library
- Match summary
- Innings progression
- Phase performance
- Partnerships
- Bowling matchups
- Extras summary
- Pivot candidates

Recommended logical table/view names:

| Logical Name | Purpose |
| --- | --- |
| `matches` | Curated T20 match metadata and result. |
| `innings_progression` | Over-by-over score, wickets, and run rate. |
| `phase_stats` | Powerplay, middle-over, and death-over aggregates. |
| `partnerships` | Batting partnership records. |
| `bowling_matchups` | Bowler-vs-batter aggregate rows. |
| `extras` | Extras breakdown by innings. |
| `pivot_candidates` | Precomputed pivot moments and match-control swings. |

### Physical Table Schemas

All tables live in `wicketwise-demo.cricket`. DDL source: `scripts/schema.sql`.

#### `matches`

| Column | Type | Notes |
| --- | --- | --- |
| `match_id` | STRING | Primary key (e.g., `t20wc2024_final`) |
| `team_1` | STRING | Batting-first team |
| `team_2` | STRING | Batting-second team |
| `date` | DATE | Match date |
| `venue` | STRING | Ground and city |
| `match_type` | STRING | `T20I`, `IPL`, etc. |
| `winner` | STRING | |
| `loser` | STRING | |
| `winning_margin` | STRING | e.g., `7 runs`, `5 wickets`, `Super Over` |
| `toss_winner` | STRING | |
| `toss_decision` | STRING | `bat` or `field` |
| `player_of_match` | STRING | Nullable |
| `storyline_tags` | ARRAY\<STRING\> | From the 10-tag taxonomy |
| `description` | STRING | One-line match description |
| `innings_1_total` | STRING | e.g., `176/7 (20 ov)` |
| `innings_2_total` | STRING | e.g., `169/8 (20 ov)` |

Note: `toss` is a computed column — `CONCAT(toss_winner, ' chose to ', toss_decision)` — not stored.

#### `innings_progression`

| Column | Type | Notes |
| --- | --- | --- |
| `match_id` | STRING | FK to matches |
| `innings_number` | INT64 | 1 or 2 |
| `over` | INT64 | 1-indexed (1–20) |
| `runs` | INT64 | Runs scored in this over |
| `cumulative` | INT64 | Running total |
| `wickets` | INT64 | Cumulative wickets fallen |
| `run_rate` | FLOAT64 | Nullable; `cumulative / over` |

Shortened innings (all-out before 20 overs) have fewer rows.

#### `phase_stats`

| Column | Type | Notes |
| --- | --- | --- |
| `match_id` | STRING | FK to matches |
| `innings_number` | INT64 | 1 or 2 |
| `phase` | STRING | `powerplay`, `middle`, `death` |
| `overs` | STRING | `1-6`, `7-15`, `16-20` |
| `runs` | INT64 | |
| `wickets` | INT64 | |
| `run_rate` | FLOAT64 | |
| `boundaries` | INT64 | Fours hit |
| `sixes` | INT64 | |
| `dot_ball_pct` | FLOAT64 | Percentage of dot balls |

#### `partnerships`

| Column | Type | Notes |
| --- | --- | --- |
| `match_id` | STRING | FK to matches |
| `innings_number` | INT64 | 1 or 2 |
| `wicket_number` | INT64 | 1st wicket, 2nd wicket, etc. |
| `batter_1` | STRING | |
| `batter_2` | STRING | |
| `runs` | INT64 | Partnership total |
| `balls` | INT64 | Balls faced |
| `run_rate` | FLOAT64 | |
| `contribution_pct` | FLOAT64 | Percentage of innings total |

#### `bowling_matchups`

| Column | Type | Notes |
| --- | --- | --- |
| `match_id` | STRING | FK to matches |
| `innings_number` | INT64 | 1 or 2 |
| `bowler` | STRING | |
| `batter` | STRING | |
| `balls` | INT64 | |
| `runs_conceded` | INT64 | |
| `wickets` | INT64 | |
| `dot_balls` | INT64 | |
| `economy` | FLOAT64 | `(runs_conceded * 6) / balls` |

#### `extras`

| Column | Type | Notes |
| --- | --- | --- |
| `match_id` | STRING | FK to matches |
| `innings_number` | INT64 | 1 or 2 |
| `total_extras` | INT64 | Must equal sum of components |
| `wides` | INT64 | |
| `no_balls` | INT64 | |
| `byes` | INT64 | |
| `leg_byes` | INT64 | |
| `penalty` | INT64 | |

#### `pivot_candidates`

| Column | Type | Notes |
| --- | --- | --- |
| `match_id` | STRING | FK to matches |
| `pivot_id` | STRING | e.g., `t20wc2024_final_p1` |
| `over_or_ball` | STRING | e.g., `15.2`, `over 17` |
| `innings_number` | INT64 | 1 or 2 |
| `actual_event` | STRING | What happened |
| `state_before` | STRING | Match state before pivot |
| `state_after` | STRING | Match state after pivot |
| `match_control_swing` | FLOAT64 | |
| `pivot_severity` | FLOAT64 | 0.0–1.0 |
| `score_pressure_change` | STRING | Description of pressure shift |
| `why_it_mattered` | STRING | Editorial explanation |
| `evidence_indicators` | ARRAY\<STRING\> | Supporting data points |

### Seed Data

The dataset contains 10 curated T20 matches (806 total rows across 7 tables):

| # | Match ID | Match | Date | Result | Primary Tags |
| --- | --- | --- | --- | --- | --- |
| 1 | `t20wc2024_final` | India vs South Africa, T20 WC Final | 2024-06-29 | IND won by 7 runs | close_chase, death_over_failure, bowling_matchup_dominance |
| 2 | `t20wc2024_ind_aus` | India vs Australia, T20 WC Super 8 | 2024-06-24 | IND won by 24 runs | powerplay_collapse, top_order_failure |
| 3 | `t20wc2024_sf2` | India vs England, T20 WC Semi-Final | 2024-06-27 | IND won by 68 runs | middle_over_squeeze, partnership_breakdown |
| 4 | `t20wc2024_ind_pak` | India vs Pakistan, T20 WC | 2024-06-09 | IND won by 6 runs | close_chase, extras_cost, death_over_failure |
| 5 | `t20wc2024_afg_aus` | Afghanistan vs Australia, T20 WC | 2024-06-22 | AFG won by 21 runs | bowling_matchup_dominance, middle_over_squeeze |
| 6 | `t20wc2024_wi_eng` | West Indies vs England, T20 WC | 2024-06-19 | ENG won by 5 wickets | toss_factor, top_order_failure |
| 7 | `t20wc2024_usa_pak` | USA vs Pakistan, T20 WC | 2024-06-06 | USA won (Super Over) | close_chase, extras_cost |
| 8 | `ipl2023_final` | GT vs CSK, IPL 2023 Final | 2023-05-29 | CSK won by 5 wickets | finisher_heroics, toss_factor, close_chase |
| 9 | `ipl2024_srh_rcb` | SRH vs RCB, IPL 2024 | 2024-04-25 | SRH won by 63 runs | powerplay_collapse, finisher_heroics |
| 10 | `ipl2024_rcb_pbks` | RCB vs PBKS, IPL 2024 | 2024-05-09 | RCB won by 36 runs | top_order_failure, partnership_breakdown, extras_cost |

**Storyline tag taxonomy** (all 10 tags appear in at least 2 matches):

`close_chase`, `death_over_failure`, `bowling_matchup_dominance`, `powerplay_collapse`, `top_order_failure`, `middle_over_squeeze`, `partnership_breakdown`, `extras_cost`, `toss_factor`, `finisher_heroics`

**Data integrity invariants** (verified by `scripts/verify_bq.py`):
- `innings_progression` cumulative totals match `matches.innings_X_total`
- `phase_stats` runs sum to innings totals per match
- `partnerships.contribution_pct` sums to ~100% per innings
- `extras` components sum to `total_extras`
- `over` range is 1–20 (shortened for all-out innings)
- All 10 storyline tags present across the dataset

### Match Library Row

```json
{
  "match_id": "string",
  "team_1": "string",
  "team_2": "string",
  "date": "YYYY-MM-DD",
  "venue": "string",
  "match_type": "T20I | IPL | other",
  "winner": "string",
  "loser": "string",
  "winning_margin": "string",
  "toss_winner": "string",
  "toss_decision": "bat | field",
  "player_of_match": "string | null",
  "storyline_tags": ["string"],
  "description": "string"
}
```

### Match Summary

```json
{
  "match_id": "string",
  "team_1": "string",
  "team_2": "string",
  "winner": "string",
  "loser": "string",
  "winning_margin": "string",
  "innings_1_total": "string",
  "innings_2_total": "string",
  "venue": "string",
  "date": "YYYY-MM-DD",
  "toss": "string",
  "player_of_match": "string | null"
}
```

### Tool Output Rules

Tool functions return plain structured dicts that are easy for Gemini and tests to inspect. They must not return Prefab components.

Tool functions:

- `get_match_summary(match_id)`
- `get_innings_progression(match_id, innings_number)`
- `get_phase_performance(match_id, innings_number)`
- `get_partnerships(match_id, innings_number)`
- `get_bowling_matchups(match_id, innings_number)`
- `get_extras_summary(match_id, innings_number)`
- `get_pivot_candidates(match_id)`

If data is unavailable, tools return an explicit error object:

```json
{
  "error": "message",
  "match_id": "string",
  "tool": "tool_name"
}
```

The agent may cite only successful tool results as evidence. Tool failures should appear in the trace as fallback or uncertainty events.

### Evidence Object

Only normalized evidence objects belong in the evidence ledger.

```json
{
  "evidence_id": "EVID-001",
  "source_tool": "get_phase_performance",
  "claim": "The losing team underperformed in the powerplay.",
  "data_summary": "31/4 in overs 1-6, below the match phase target.",
  "confidence": "high | medium | low",
  "hypothesis": "Powerplay collapse",
  "used_in_verdict": false
}
```

Raw tool results and tool-call requests are trace events, not evidence ledger rows.

### Pivot Metrics

Do not invent win probability. Use `win_probability_swing` only when BigQuery has a precomputed field for it.

If win probability is not available, use one of:

- `match_control_swing`
- `pivot_severity`
- `score_pressure_change`

Counterfactuals must always be labeled as estimates.

## 3. Agent Loop

The agent loop drives one analysis from selected match to verified final verdict.

### Phases

The required phase order is:

1. `plan`
2. `evidence`
3. `judge`
4. `pivot`
5. `counterfactual`
6. `attribution`
7. `verdict`
8. `self_check`

Every model output must include both:

- `phase`
- `reasoning_type`

### Reasoning Type Values

Allowed `reasoning_type` values:

- `planning`
- `lookup`
- `comparison`
- `causal_analysis`
- `counterfactual`
- `arithmetic`
- `synthesis`
- `verification`
- `fallback`

### Event Model

Trace events show the investigation. They are safe summaries, not raw chain-of-thought.

```json
{
  "sequence": 1,
  "phase": "evidence",
  "reasoning_type": "lookup",
  "event_type": "tool_request | tool_result | model_output | fallback",
  "summary": "Checking powerplay performance for the losing team.",
  "evidence_id": "EVID-001 | null",
  "tool_name": "get_phase_performance | null"
}
```

### Analysis State

```json
{
  "analysis_id": "uuid",
  "match_id": "string",
  "losing_team": "string",
  "status": "idle | running | complete | failed",
  "error": "string | null",
  "trace_events": [],
  "evidence_ledger": [],
  "hypotheses": [],
  "pivot_moments": [],
  "counterfactuals": [],
  "factor_attribution": [],
  "final_verdict": null,
  "self_check": null
}
```

### Phase Output Contracts

Plan output:

```json
{
  "phase": "plan",
  "reasoning_type": "planning",
  "hypotheses": ["Powerplay collapse"],
  "investigation_order": ["Powerplay collapse"],
  "planned_tools": ["get_phase_performance"],
  "summary": "Selected five hypotheses from the fixed taxonomy."
}
```

Judgment output:

```json
{
  "phase": "judge",
  "reasoning_type": "causal_analysis",
  "hypothesis": "Powerplay collapse",
  "status": "supported | partially_supported | refuted | unknown",
  "confidence": 0.0,
  "evidence_ids": ["EVID-001"],
  "explanation": "Short cited explanation."
}
```

Factor attribution output:

```json
{
  "phase": "attribution",
  "reasoning_type": "arithmetic",
  "factors": [
    {
      "name": "Powerplay collapse",
      "percentage": 35,
      "evidence_ids": ["EVID-001"]
    }
  ],
  "total_pct": 100
}
```

Verdict output:

```json
{
  "phase": "verdict",
  "reasoning_type": "synthesis",
  "headline": "Short headline",
  "short_verdict": "One paragraph verdict.",
  "detailed_explanation": "Evidence-backed explanation.",
  "main_cause": "Powerplay collapse",
  "secondary_causes": ["Death-overs failure"],
  "pivot_summary": "Key turning points.",
  "confidence": "high | medium | low",
  "evidence_ids": ["EVID-001"]
}
```

Self-check output:

```json
{
  "phase": "self_check",
  "reasoning_type": "verification",
  "checks": [
    {
      "name": "All numerical claims cited",
      "status": "pass | warning | fail",
      "detail": "All numbers reference evidence IDs."
    }
  ],
  "all_passed": true,
  "issues_found": []
}
```

### Agent Rules

- Select at least five hypotheses from the fixed taxonomy.
- Never invent statistics. All numbers must come from tool results or provided match metadata.
- Tool-call requests and tool results are trace events.
- Evidence ledger rows are created only after tool results are normalized into evidence objects.
- Final verdict claims must cite evidence IDs.
- Factor attribution must sum to 100.
- Unsupported factors must not receive attribution.
- If a tool fails, continue with available evidence and show uncertainty.
- Keep deterministic mock mode available for tests and offline demos.

## 4. Prefab UI Design

The dashboard should feel like a live AI analysis workspace, built from standard Prefab UI components.

### Prefab Patterns

- Use `PrefabApp.html()` for the root HTML route.
- Use `Fetch.get` and `Fetch.post` for API calls.
- Use `SetState` to write results into client state.
- Use `SetInterval` to poll `/api/status/{analysis_id}` while analysis is running.
- Use `Slot` for server-rendered component fragments returned by status polling.
- Use `PrefabApp.to_json()` for tests that inspect component trees.

### Client State

```json
{
  "matches": [],
  "selected_match_id": "",
  "selected_match": null,
  "analysis_id": "",
  "analysis_status": "idle",
  "error": null,
  "match_summary_slot": null,
  "progression_slot": null,
  "trace_slot": null,
  "evidence_slot": null,
  "hypotheses_slot": null,
  "pivots_slot": null,
  "counterfactuals_slot": null,
  "attribution_slot": null,
  "verdict_slot": null,
  "self_check_slot": null
}
```

### UI Regions

Top region:

- Product title
- Match selector
- Match summary
- Analyze button
- Running/complete/failed status badge

Main region:

- Simplified innings progression `LineChart`
- Auditable reasoning trace

Middle region:

- Hypothesis cards
- Evidence `DataTable`
- Factor attribution progress bars or bar chart

Bottom region:

- Pivot cards
- Counterfactual cards
- Final verdict panel
- Self-check panel

### Component Choices

| Product Need | Prefab Component |
| --- | --- |
| Match selection | `Select`, `Button`, `Card` |
| Match summary | `Card`, `Metric`, `Badge` |
| Reasoning trace | `Card`, `Column`, `Row`, `Badge`, `Text`, `Muted` |
| Evidence ledger | `DataTable`, `DataTableColumn` |
| Hypotheses | `Card`, `Badge`, `Progress` |
| Progression chart | `LineChart`, `ChartSeries` |
| Pivot moments | `Card`, `Badge` |
| Counterfactuals | `Card`, warning `Badge` |
| Attribution | `Progress` rows or `BarChart` |
| Verdict | large `Card`, `H2`, `Lead`, `P` |
| Self-check | `Card`, checklist rows, pass/warning/fail badges |

Avoid custom React, D3, or bespoke charting in the MVP. If Prefab charting cannot display an interaction, use a simpler static chart and make the evidence visible elsewhere.

## 5. API Design

### `GET /`

Returns the Prefab UI dashboard HTML.

### `GET /api/matches`

Returns curated match library rows from BigQuery.

### `GET /api/match-data/{match_id}`

Returns match summary and progression data for selected match.

404 behavior:

```json
{
  "detail": "Match not found."
}
```

### `POST /api/analyze`

Request:

```json
{
  "match_id": "string"
}
```

Response:

```json
{
  "analysis_id": "uuid",
  "status": "running"
}
```

Server behavior:

- Validate `match_id`.
- Load match metadata from BigQuery.
- Derive `losing_team` from metadata.
- Create `AnalysisState`.
- Start background analysis task.

### `GET /api/status/{analysis_id}`

Returns status, error if present, and current slot component trees.

```json
{
  "status": "running",
  "error": null,
  "trace_slot": {},
  "evidence_slot": {},
  "hypotheses_slot": {},
  "verdict_slot": null
}
```

For unknown IDs, return 404.

## 6. Phase-Wise Implementation Plan

Each phase should produce a working app state that can be tested and shown as an incremental demo.

### Phase 1: App Shell + Prefab Spike ✅ COMPLETE

Goal: prove the app scaffold, FastAPI route, and Prefab rendering path.

Implementation:

- Create `pyproject.toml` and `src/wicketwise` package.
- Add FastAPI `GET /` route.
- Build `dashboard/app.py` with a real `PrefabApp`.
- Render a match selector placeholder, shell layout, static trace panel, and empty dashboard slots.
- Add minimal `config.py`.

Demo:

- Run `uv run uvicorn wicketwise.main:app --reload`.
- Open the browser and see WicketWise shell with real Prefab components.

Tests:

- App imports successfully.
- `GET /` returns HTML.
- `build_dashboard().to_json()` contains WicketWise title, selector area, trace slot, and core dashboard slots.

Acceptance:

- No BigQuery or Gemini dependency is needed in this phase.
- Existing `technical_spec.md` remains unchanged.

### Phase 2: BigQuery Match Library ✅ COMPLETE

Goal: load curated matches and match summaries from BigQuery-backed repository functions.

Implementation:

- Add BigQuery config and client wrapper.
- Add repository functions:
  - `list_matches()`
  - `get_match_summary(match_id)`
  - `get_match_progression(match_id)`
- Add `/api/matches` and `/api/match-data/{match_id}` routes.
- Wire match selector `on_mount` to `Fetch.get("/api/matches")`.
- Wire selected match loading to `Fetch.get("/api/match-data/{match_id}")`.
- Add local fixtures and fake repository/client for tests.

Demo:

- Match selector loads curated matches.
- Selecting a match displays match summary and basic progression data.

Tests:

- Mocked BigQuery rows parse into expected match objects.
- `/api/matches` returns curated rows.
- `/api/match-data/{match_id}` returns summary and progression.
- Unknown match ID returns 404.

Acceptance:

- Runtime path is BigQuery-backed.
- Tests do not require live BigQuery.

**Deployment status:** GCP project `wicketwise-demo` created, billing linked, BigQuery API enabled, dataset `cricket` created, all 7 tables seeded with 10 curated T20 matches (806 rows), and 25/25 verification checks pass. ADC configured for local development. Code and tests (16/16) pass. The BigQuery infrastructure is fully operational.

### Phase 3: Cricket Data Tools

Goal: implement all deterministic cricket data tools over the BigQuery repository.

Implementation:

- Add tool functions:
  - `get_match_summary`
  - `get_innings_progression`
  - `get_phase_performance`
  - `get_partnerships`
  - `get_bowling_matchups`
  - `get_extras_summary`
  - `get_pivot_candidates`
- Add tool declarations for Gemini function calling.
- Keep tool outputs as plain dicts.
- Add a simple evidence preview route or renderer section to show tool-backed data before the agent is live.

Demo:

- Selected match displays summary, progression chart data, and raw tool-backed evidence previews.

Tests:

- Each tool returns fixture-backed structured output.
- Invalid match ID returns explicit error object.
- Missing optional data is represented as unavailable, not fabricated.
- Pivot tools use `win_probability_swing` only if fixture/BigQuery data provides it.

Acceptance:

- Tools never return made-up defaults for missing statistics.
- Tool outputs are independent of Prefab UI.

### Phase 4: Agent Schemas + Mock Agent Loop

Goal: prove the full analysis state machine and dashboard flow without Gemini.

Implementation:

- Add Pydantic schemas for all phase outputs.
- Add `AnalysisState` and in-memory store.
- Add `AgentEvent` model.
- Implement deterministic mock loop using fixture/tool data.
- Add `/api/analyze` and `/api/status/{analysis_id}`.
- Implement renderers for trace, evidence, hypotheses, pivots, attribution, verdict, and self-check slots.

Demo:

- Clicking Analyze starts mock analysis.
- Polling fills the dashboard from trace through final self-check.

Tests:

- Phase schemas require `phase` and `reasoning_type`.
- Evidence ledger contains only normalized evidence objects.
- Tool requests and raw tool results appear only in trace events.
- Attribution percentages sum to 100.
- Polling transitions from `running` to `complete`.

Acceptance:

- The app can demo the full product flow offline in mock mode.
- No Gemini API call is required.

### Phase 5: Gemini Tool-Using Agent

Goal: replace mock reasoning with Gemini tool use while keeping mock mode available.

Implementation:

- Add Gemini client factory and retry wrapper.
- Add system prompt with:
  - fixed hypothesis taxonomy
  - ordered phases
  - JSON-only phase outputs
  - explicit tool/evidence separation
  - no raw chain-of-thought
  - fallback rules for missing evidence
- Implement tool-call handling.
- Normalize successful tool results into evidence objects.
- Add JSON parse/repair path with bounded retries.
- Enforce max-turn limit.
- Use `ANALYSIS_MODE=mock` to run deterministic loop.

Demo:

- Run live Gemini analysis on one curated match.
- UI shows tool requests, tool results, evidence IDs, judgments, verdict, and self-check.

Tests:

- Mocked Gemini function-call loop.
- JSON repair path.
- Tool failure path.
- Max-turn stop marks analysis failed with a useful error.
- Final verdict references evidence IDs.

Acceptance:

- Live mode demonstrates real tool use.
- Test suite remains offline and deterministic.

### Phase 6: Full Dashboard Polish

Goal: make the dashboard demo-ready while staying inside Prefab UI.

Implementation:

- Build polished components for:
  - match summary header
  - reasoning trace
  - evidence table
  - hypothesis cards
  - progression chart
  - pivot cards
  - counterfactual cards
  - factor attribution
  - final verdict
  - self-check panel
- Use laptop-first grid layout.
- Add loading, failed, and complete states.
- Keep charting pragmatic: LineChart first, no custom React/D3.

Demo:

- Full end-to-end analysis works for at least three curated matches.

Tests:

- Component-tree assertions via `PrefabApp.to_json()`.
- Route-level integration tests.
- Mocked end-to-end analysis test.
- UI status states render expected badges and slots.

Acceptance:

- Evaluator can understand the process from the dashboard alone.
- Evidence and self-check panels are visible as final payoff.

### Phase 7: Demo Readiness

Goal: make the MVP repeatable from a fresh checkout.

Implementation:

- Add setup instructions.
- Add BigQuery table/view expectations and required environment variables.
- Add curated metadata for 8-12 T20 matches.
- Add demo script with recommended three-match path.
- Add optional live smoke commands for BigQuery and Gemini.
- Document default test commands.

Demo:

- From fresh server start, select match and complete one-click analysis reliably.

Tests:

- Standard test suite runs without live BigQuery or live Gemini.
- Three-match mocked demo suite passes.
- Optional live smoke command verifies credentials and one real match.
- Lint and format checks are documented.

Acceptance:

- MVP is ready for a live demo.
- The README/setup path is clear enough for another developer to run.

## 7. Verification Strategy

### Standard Offline Checks

These checks should be required before each implementation phase is considered complete:

- Unit tests for new data, tool, agent, or renderer behavior.
- FastAPI route tests with `httpx` test client.
- Prefab component-tree tests using `to_json()`.
- Mocked BigQuery tests.
- Mocked Gemini tests where agent behavior is involved.

### Optional Live Checks

These checks are useful before demos but should not be required in normal CI:

- BigQuery credential smoke test.
- Gemini credential smoke test.
- One live end-to-end analysis on a curated match.

### Final MVP Acceptance

The MVP is complete when:

- A user can select a curated T20 match.
- The app derives the losing team server-side.
- The dashboard shows match context.
- The analysis visibly moves through plan, evidence, judgment, pivot, counterfactual, attribution, verdict, and self-check.
- The agent tests at least five hypotheses.
- Every hypothesis has status, confidence, and evidence references.
- Final verdict contains no unsupported numerical claims.
- Factor attribution sums to 100.
- Counterfactuals are clearly labeled as estimates.
- The dashboard is built with Prefab UI and does not require custom frontend build tooling.
- The demo can complete reliably from start to finish.

## 8. Non-Goals for MVP

- No open-ended match search.
- No live match analysis.
- No multiple agents.
- No user-uploaded scorecards.
- No betting recommendations.
- No custom React, D3, or Next.js frontend.
- No raw chain-of-thought display.
- No deep player career modeling.
- No public-scale deployment hardening.

## 9. Implementation Notes

- Keep BigQuery SQL in repository functions, not routes or tools.
- Keep tools deterministic and side-effect free.
- Keep dashboard rendering separate from analysis state.
- Keep mock mode first-class so demos and tests do not depend on quota.
- Use evidence IDs as the contract between data, reasoning, UI, verdict, and self-check.
- Prefer simple Prefab components over custom visualization work.
- Treat missing data as uncertainty, not as a reason to invent substitutes.
