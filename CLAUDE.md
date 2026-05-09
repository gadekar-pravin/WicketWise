# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Build / test / lint

- `uv run pytest` (pythonpath=["src"])
- `uv run ruff check src/ tests/` and `uv run ruff format src/ tests/`
- `uv run uvicorn wicketwise.main:app --reload` to run locally
- Always use `uv`, never `pip`

## Architecture

- Three layers: Browser (Prefab UI) ← FastAPI ← Gemini API + Tools ← BigQuery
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
- Run with: `GOOGLE_CLOUD_PROJECT=wicketwise-demo BIGQUERY_DATASET=cricket uv run uvicorn wicketwise.main:app --reload`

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

## Current status

- Phase 2 complete: data layer, API routes, dashboard shell
- BigQuery infrastructure deployed: project, dataset, 7 tables seeded and verified (25/25 checks pass)
- Phase 3 next: agent loop, tools, analysis state, rendering
