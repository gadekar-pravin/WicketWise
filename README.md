# WicketWise

**AI-powered cricket match investigation dashboard.**

> The AI does not merely answer. It investigates.

WicketWise is an agentic AI application that analyses T20 cricket matches through a structured, multi-phase reasoning pipeline. Given a match, it plans an investigation, gathers evidence from curated BigQuery data, tests hypotheses, identifies pivot moments, runs counterfactual scenarios, attributes factors, and delivers a verdict with a self-check — all visible in a real-time dashboard.

## Quick Start

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) (Python package manager)
- [gcloud CLI](https://cloud.google.com/sdk/docs/install) (for BigQuery access)

### Install and Run

```bash
# Clone and install dependencies
cd WicketWise
uv sync

# Copy env template and customize
cp .env.example .env
# Edit .env — set GOOGLE_CLOUD_PROJECT, BIGQUERY_DATASET, and optionally GEMINI_API_KEY

# Run the app (sources all env vars from .env)
set -a && source .env && set +a && uv run uvicorn wicketwise.main:app --reload
```

Open http://localhost:8000 in your browser.

## BigQuery Setup

WicketWise reads match data from BigQuery in all modes (including mock).

```bash
# 1. Create GCP project and dataset (interactive)
bash scripts/gcp_setup.sh

# 2. Seed the 7 tables with curated match data (idempotent)
GOOGLE_CLOUD_PROJECT=wicketwise-demo \
BIGQUERY_DATASET=cricket \
uv run python scripts/seed_bq.py

# 3. Verify data integrity (25 read-only checks)
GOOGLE_CLOUD_PROJECT=wicketwise-demo \
BIGQUERY_DATASET=cricket \
uv run python scripts/verify_bq.py
```

The seed script loads 10 curated T20 matches (806 rows across 7 tables) and is safe to re-run.

## Running the App

### Using .env (recommended)

```bash
# Source .env and start the server
set -a && source .env && set +a && uv run uvicorn wicketwise.main:app --reload
```

Set `ANALYSIS_MODE=mock` in `.env` for deterministic mode (no Gemini key needed), or `ANALYSIS_MODE=gemini` for live AI (requires `GEMINI_API_KEY`).

### Inline (alternative)

```bash
# Mock mode — no Gemini needed
ANALYSIS_MODE=mock \
GOOGLE_CLOUD_PROJECT=wicketwise-demo \
BIGQUERY_DATASET=cricket \
uv run uvicorn wicketwise.main:app --reload

# Live mode — Gemini-powered
ANALYSIS_MODE=gemini \
GOOGLE_CLOUD_PROJECT=wicketwise-demo \
BIGQUERY_DATASET=cricket \
GEMINI_API_KEY=your-api-key-here \
uv run uvicorn wicketwise.main:app --reload
```

BigQuery is required in all modes for match data and charts. The Gemini agent calls cricket data tools, reasons through 8 phases, and populates the dashboard in real time.

## Environment Variables

| Variable | Required | Default | Purpose |
|----------|----------|---------|---------|
| `ANALYSIS_MODE` | No | `gemini` | `"mock"` for deterministic loop, `"gemini"` for live AI |
| `HOST` | No | `0.0.0.0` | Server bind address |
| `PORT` | No | `8000` | Server port |
| `GOOGLE_CLOUD_PROJECT` | Yes | — | GCP project ID for BigQuery |
| `BIGQUERY_DATASET` | Yes | — | BigQuery dataset name |
| `GEMINI_API_KEY` | When `gemini` | — | Google AI API key |
| `GEMINI_MODEL` | No | `gemini-3.1-flash-lite` | Gemini model identifier |

## Testing

All tests run fully offline — no BigQuery or Gemini credentials needed.

```bash
# Run the test suite (55 tests)
uv run pytest

# Lint
uv run ruff check src/ tests/

# Format check
uv run ruff format --check src/ tests/
```

## Live Smoke Test

Optional script to verify live credentials and end-to-end integration.

```bash
GOOGLE_CLOUD_PROJECT=wicketwise-demo \
BIGQUERY_DATASET=cricket \
uv run python scripts/smoke_test.py
```

Checks BigQuery connectivity, data integrity, and (if `GEMINI_API_KEY` is set) Gemini API reachability and a full live analysis run.

## Project Structure

```
WicketWise/
+-- pyproject.toml
+-- product_spec.md
+-- technical_spec.md
+-- technical_spec_v2.md
+-- src/
|   +-- wicketwise/
|       +-- main.py              # FastAPI routes, progression chart builder
|       +-- config.py            # Settings from env vars
|       +-- agent/
|       |   +-- loop.py          # Mock + live agent loops
|       |   +-- gemini.py        # Gemini tool-using agent
|       |   +-- prompts.py       # Phase prompts and system instruction
|       |   +-- schemas.py       # Pydantic models for all 8 phases
|       +-- analysis/
|       |   +-- state.py         # Thread-safe AnalysisStore
|       |   +-- renderer.py      # Slot renderers for dashboard
|       +-- dashboard/
|       |   +-- app.py           # PrefabApp with charts, metrics, status
|       |   +-- page.py          # Custom HTML page with footer nav bar
|       |   +-- theme.py         # Editorial investigation dossier theme
|       +-- data/
|       |   +-- bigquery_client.py
|       |   +-- repository.py   # BigQueryMatchRepository
|       |   +-- schemas.py      # Data layer Pydantic models
|       +-- tools/
|           +-- cricket.py       # 7 cricket data tool functions
|           +-- declarations.py  # Gemini FunctionDeclarations
+-- tests/
|   +-- fixtures/
|   +-- ...
+-- scripts/
    +-- gcp_setup.sh             # GCP project + dataset creation
    +-- schema.sql               # DDL for all 7 tables
    +-- seed_bq.py               # Create tables + load seed data
    +-- verify_bq.py             # 25 read-only verification checks
    +-- smoke_test.py            # Optional live credential check
    +-- seed_data/               # 7 JSON fixture files
```

## Curated Match Library

| Match ID | Teams | Date | Storyline Tags |
|----------|-------|------|---------------|
| `t20wc2024_final` | India vs South Africa | 2024-06-29 | close_chase, death_over_failure, bowling_matchup_dominance |
| `t20wc2024_ind_aus` | India vs Australia | 2024-06-24 | powerplay_collapse, top_order_failure |
| `t20wc2024_sf2` | India vs England | 2024-06-27 | middle_over_squeeze, partnership_breakdown |
| `t20wc2024_ind_pak` | India vs Pakistan | 2024-06-09 | close_chase, extras_cost, death_over_failure |
| `t20wc2024_afg_aus` | Afghanistan vs Australia | 2024-06-22 | bowling_matchup_dominance, middle_over_squeeze |
| `t20wc2024_wi_eng` | West Indies vs England | 2024-06-19 | toss_factor, top_order_failure |
| `t20wc2024_usa_pak` | USA vs Pakistan | 2024-06-06 | close_chase, extras_cost |
| `ipl2023_final` | CSK vs GT | 2023-05-29 | finisher_heroics, toss_factor, close_chase |
| `ipl2024_srh_rcb` | SRH vs RCB | 2024-04-25 | powerplay_collapse, finisher_heroics |
| `ipl2024_rcb_pbks` | RCB vs PBKS | 2024-05-09 | top_order_failure, partnership_breakdown, extras_cost |

## Demo Guide

See [DEMO.md](DEMO.md) for a three-match presenter walkthrough.
