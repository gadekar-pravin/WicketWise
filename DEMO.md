# WicketWise Demo Guide

A three-match presenter walkthrough that demonstrates the full range of WicketWise's investigative analysis.

## Before the Demo

- [ ] Environment variables are set (`GOOGLE_CLOUD_PROJECT`, `BIGQUERY_DATASET`, `GEMINI_API_KEY`)
- [ ] `uv run python scripts/verify_bq.py` passes (25/25 checks)
- [ ] App starts without errors: `uv run uvicorn wicketwise.main:app --reload`
- [ ] Browser open at http://localhost:8000
- [ ] (Optional) Run `uv run python scripts/smoke_test.py` for a full pre-flight check

## Recommended Three-Match Path

The matches below are chosen for storyline variety — a dramatic final, a tournament upset, and an IPL classic. Together they exercise all 10 storyline tags and demonstrate the agent handling very different analytical challenges.

---

### Match 1: `t20wc2024_final` — India vs South Africa

**Why this match:** The T20 World Cup final is the highest-stakes match in the dataset. South Africa needed 30 from 30 balls with 5 wickets in hand and lost. The dramatic collapse in the death overs tests the agent's causal reasoning under pressure.

**Tags:** close_chase, death_over_failure, bowling_matchup_dominance

**What to highlight:**
- The innings progression chart shows South Africa's chase tracking well until over 17, then flattening
- The agent should identify Jasprit Bumrah's 18th over as a critical pivot moment
- Bowling matchup data reveals Bumrah vs Klaasen as the decisive duel
- Attribution should weight death-over bowling heavily
- The verdict should cite specific evidence IDs — click through to verify each claim

**Expected analysis themes:**
- Bumrah's economy in death overs vs other bowlers
- Klaasen's assault in overs 16-17 nearly winning the game
- Hardik Pandya's last-over composure
- The toss (South Africa chose to field) and its impact on the chase

---

### Match 2: `t20wc2024_usa_pak` — USA vs Pakistan

**Why this match:** The biggest upset of the 2024 T20 World Cup. A Super Over finish means the agent must reason about a tied regulation match — a rare edge case that tests analytical robustness.

**Tags:** close_chase, extras_cost

**What to highlight:**
- The innings progression lines nearly overlap — both teams finished on 159
- The extras summary shows Pakistan's bowling conceded costly extras
- The agent should flag the Super Over as a pivot and reason about what led to the tie
- Counterfactual analysis should explore "What if Pakistan conceded fewer extras?"
- Self-check should verify that the agent correctly handles a Super Over result

**Expected analysis themes:**
- Saurabh Netravalkar's Super Over bowling
- Pakistan's extras total and its impact on the margin
- USA's batting resilience under pressure
- The upset factor — how did a non-traditional cricket nation win?

---

### Match 3: `ipl2023_final` — Chennai Super Kings vs Gujarat Titans

**Why this match:** An IPL final provides a different competition context from the World Cup matches. CSK chased 214 successfully, showcasing finisher heroics — a contrasting analytical angle.

**Tags:** finisher_heroics, toss_factor, close_chase

**What to highlight:**
- High-scoring match (214 vs 215) — contrast with the low-scoring USA vs Pakistan
- The agent should identify the toss as a contributing factor (GT batted first)
- Finisher heroics in the death overs — different from the death-over *failure* in Match 1
- Attribution should balance batting and bowling factors differently than the World Cup final
- The self-check panel should show clean validation

**Expected analysis themes:**
- MS Dhoni's CSK and the IPL legacy context
- Devon Conway's Player of the Match performance
- Death-over run rate comparison between innings
- How chasing a big total requires different skills than defending one

---

## What to Watch For

As the analysis runs, draw attention to these UI elements filling in real time:

1. **Trace Events** — The left panel shows each agent action: tool requests, tool results, model outputs, and fallbacks. Each event has a phase label and reasoning type.

2. **Evidence Ledger** — A data table with claims, sources, confidence levels, and evidence IDs. Every claim traces back to tool output — no hallucinated statistics.

3. **Hypothesis Cards** — The agent generates hypotheses about why the losing team lost, then judges each one as supported, partially supported, or refuted. Confidence percentages are shown.

4. **Pivot Moments** — Key overs/balls where match control shifted. Each pivot includes a severity rating and a "why it mattered" explanation.

5. **Counterfactuals** — "What if" scenarios with estimated impact. These demonstrate the agent's ability to reason beyond what happened.

6. **Factor Attribution** — A breakdown that sums to 100%. Each factor has a weight and supporting evidence IDs.

7. **Verdict** — The final analysis headline with a narrative explanation. Every claim cites evidence IDs from the ledger.

8. **Self-Check Panel** — A badge showing whether the agent's output passed internal validation. Watch for the green "pass" badge or a yellow "warning" if issues were detected.

## Troubleshooting

### BigQuery authentication expired

```
google.auth.exceptions.DefaultCredentialsError
```

Re-authenticate: `gcloud auth application-default login`

### Gemini API quota exceeded

```
google.api_core.exceptions.ResourceExhausted: 429
```

Wait a few minutes or switch to mock mode: set `ANALYSIS_MODE=mock` and restart the app. Mock mode uses deterministic fixture data and does not call Gemini.

### App starts but no matches appear

Verify BigQuery data is seeded:

```bash
GOOGLE_CLOUD_PROJECT=wicketwise-demo \
BIGQUERY_DATASET=cricket \
uv run python scripts/verify_bq.py
```

If checks fail, re-seed: `uv run python scripts/seed_bq.py`

### Mock mode fallback

If live Gemini mode is unreliable during the demo, switch to mock mode at any time:

```bash
ANALYSIS_MODE=mock \
GOOGLE_CLOUD_PROJECT=wicketwise-demo \
BIGQUERY_DATASET=cricket \
uv run uvicorn wicketwise.main:app --reload
```

Mock mode produces the same UI layout with deterministic data. The trace events will show the same 8-phase pipeline.
