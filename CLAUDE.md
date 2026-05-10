# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Build / test / lint

- `uv run pytest` (pythonpath=["src"])
- `uv run ruff check src/ tests/` and `uv run ruff format src/ tests/`
- `uv run uvicorn wicketwise.main:app --reload` to run locally
- Always use `uv`, never `pip`

## Architecture

- Three layers: Browser (Prefab UI) ← FastAPI ← Gemini API + Tools ← BigQuery
- Prefab UI source: `/Users/pravingadekar/Documents/EAG3/prefab` (renderer, Python SDK, tests)
- Polling-based updates (2s interval), no SSE/WebSocket
- Slot-based rendering: agent populates Prefab Slots via SetState
- Repository pattern for data access; tools must not issue raw SQL
- Generator-based agent loop yielding AgentEvent objects

## Design specs are authoritative

- product_spec.md, technical_spec.md, technical_spec_v2.md define requirements and architecture
- Read relevant spec sections before making architectural decisions

## Evidence grounding

- Every numerical/causal claim must trace to tool output
- No hallucinated or fabricated cricket statistics
- Self-check validation before final output

## Code conventions

- Python 3.12+, ruff (line-length=99, double quotes, select E/F/I/W/UP)
- Type hints throughout (`from __future__ import annotations`)
- Pydantic v2 with ConfigDict, model_validate
- Protocol-based DI (e.g. QueryClient); test mocking via app.dependency_overrides
- Lazy imports for heavy clients (google-cloud-bigquery)

## Git

- Conventional commits (feat:, fix:, chore:, etc.)

## Environment variables

See config.py for full list. Key ones:
- GOOGLE_CLOUD_PROJECT, BIGQUERY_DATASET (required at runtime)
- GEMINI_API_KEY, GEMINI_MODEL (required for live Gemini mode)
- ANALYSIS_MODE: "gemini" or "mock"

Live BigQuery setup:
- Project: `wicketwise-demo`, Dataset: `cricket`, Location: US
- Run with: `set -a && source .env && set +a && uv run uvicorn wicketwise.main:app --reload`
- Or inline: `GOOGLE_CLOUD_PROJECT=wicketwise-demo BIGQUERY_DATASET=cricket uv run uvicorn wicketwise.main:app --reload`

## BigQuery data layer

- 7 tables in `wicketwise-demo.cricket`: matches, innings_progression, phase_stats, partnerships, bowling_matchups, extras, pivot_candidates
- 10 curated T20 matches (806 total rows) covering all 10 storyline tags
- Scripts in `scripts/`:
  - `gcp_setup.sh` — GCP project + dataset creation (interactive)
  - `schema.sql` — DDL for all 7 tables
  - `seed_bq.py` — create tables + load seed data (idempotent via WRITE_TRUNCATE)
  - `verify_bq.py` — 25 read-only checks (table existence, tag coverage, consistency)
  - `seed_data/*.json` — 7 fixture files
- Re-seed anytime: `GOOGLE_CLOUD_PROJECT=wicketwise-demo BIGQUERY_DATASET=cricket uv run python scripts/seed_bq.py`

## Cricket data tools (Phase 3)

- 7 tool functions in `tools/cricket.py`: get_match_summary, get_innings_progression, get_phase_performance, get_partnerships, get_bowling_matchups, get_extras_summary, get_pivot_candidates
- Gemini FunctionDeclarations in `tools/declarations.py`
- Tools return plain dicts; errors return `{"error": ..., "match_id": ..., "tool": ...}`
- `build_evidence_preview()` wires tool outputs into `/api/match-data/{match_id}` response
- `CricketDataRepository` Protocol in `tools/cricket.py` for DI

## Agent loop & analysis state (Phase 4)

- Pydantic schemas in `agent/schemas.py`: AnalysisState, AgentEvent, EvidenceObject, PlanOutput, HypothesisJudgment, FactorAttributionOutput, FinalVerdict, SelfCheckOutput
- 8 ordered phases: plan → evidence → judge → pivot → counterfactual → attribution → verdict → self_check
- 9 reasoning types: planning, lookup, comparison, causal_analysis, counterfactual, arithmetic, synthesis, verification, fallback
- `AnalysisStore` in `analysis/state.py`: thread-safe in-memory store (RLock)
- Deterministic mock loop in `agent/loop.py` using fixture/tool data
- Slot renderers in `analysis/renderer.py` for trace, evidence, hypotheses, pivots, counterfactuals, attribution, verdict, self-check
- API routes: `POST /api/analyze` (starts background analysis), `GET /api/status/{analysis_id}` (returns slot trees)
- `ANALYSIS_MODE=mock` runs deterministic loop; no Gemini dependency needed

## Dashboard polish (Phase 6)

- LineChart for innings progression (cumulative by over, both innings), backed by `progression_chart` in MatchDataResponse
- Metric components for match summary (winner, loser, innings 1/2 totals)
- Status panel with Alert/Loader for idle, running, failed, complete states
- Failure notices (`_render_failure_notice`) in all renderer slots when `status == "failed"`
- Evidence DataTable includes Claim column; self-check badge uses warning variant on issues
- Renderers use `component.to_json()` for serialization
- `build_progression_chart()` in main.py pivots progression rows into chart-ready format
- Three-match mock end-to-end test validates full analysis pipeline

## Current status

- Phases 1–6 complete: app shell, data layer, cricket tools, mock agent loop, Gemini agent, dashboard polish
- BigQuery infrastructure deployed: project, dataset, 7 tables seeded and verified (25/25 checks pass)
- Full mock and live analysis demo works end-to-end
- Phase 7 next: demo readiness (setup docs, demo script, smoke tests)
