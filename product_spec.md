# Product Specification: WicketWise

## 1. Product Overview

**Product name:** WicketWise

**Product type:** Agentic AI demo web app

**One-line description:** WicketWise is a Gemini 3.1 Flash-Lite, BigQuery, and Prefab UI-powered cricket reasoning agent that explains why a team lost a match by planning an investigation, testing evidence-backed hypotheses, ranking causal factors, and generating a cited post-match verdict.

## 2. Product Vision

WicketWise should demonstrate that a lightweight LLM can perform complex, structured, step-by-step reasoning when supported by strong prompting, reliable data tools, and a polished user interface.

The app is not just a cricket analytics dashboard. It is a reasoning demonstration. A user selects a cricket match and watches an AI analyst investigate the result in real time. The agent forms hypotheses, requests data, reviews evidence, identifies turning points, evaluates counterfactuals, performs self-checks, and produces a professional match verdict.

The dashboard should be implemented using **Prefab UI** for the MVP. Prefab UI should provide the primary interface layer for match selection, live reasoning trace, evidence tables, hypothesis cards, visual summaries, verdict panels, and self-check displays.

The key product promise is:

> The AI does not merely answer. It investigates.

## 3. Target Users

### Primary user

**Demo evaluator / instructor**

This user wants to see clear evidence that the app demonstrates structured LLM reasoning, tool use, planning, validation, and robust output formatting.

### Secondary users

**Cricket fans**

Fans want a clear, data-backed explanation of why a team won or lost, without needing to inspect raw scorecards or ball-by-ball data.

**Sports analysts / content creators**

Analysts may use the app to quickly generate evidence-backed match summaries, talking points, and post-match narratives.

## 4. Core User Problem

Cricket scorecards show what happened, but they often do not clearly explain why the result happened.

A fan might know that a team lost by 12 runs, but not whether the loss was mainly caused by:

* A powerplay collapse
* A middle-over slowdown
* Poor death bowling
* A failed chase strategy
* One decisive matchup
* Missed counterfactual opportunities
* Opponent outlier performance

WicketWise solves this by turning match data into a structured, evidence-backed explanation.

## 5. Product Goals

### Goal 1: Demonstrate structured reasoning

The app must visibly show the AI moving through distinct reasoning phases:

1. Plan
2. Request evidence
3. Observe data
4. Judge hypotheses
5. Run bounded counterfactuals
6. Synthesize verdict
7. Self-check the output

### Goal 2: Demonstrate tool use

The app must show that the AI relies on BigQuery-backed data tools rather than inventing statistics.

### Goal 3: Demonstrate robust prompting

The LLM prompt should satisfy the evaluation criteria for:

* Explicit step-by-step reasoning instructions
* Structured JSON output
* Separation of reasoning and tools
* Multi-turn conversation loop support
* Instructional examples
* Internal self-checks
* Reasoning type tags
* Fallback behavior
* Overall clarity and robustness

### Goal 4: Produce an impressive Prefab UI dashboard

The UI should feel like a live AI analysis workspace, not a static report.

Prefab UI should be used to create a polished MVP dashboard with reusable cards, tables, charts, badges, progress states, and dashboard grid layouts. The dashboard should prioritize clarity, demo reliability, and visible reasoning over deep frontend customization.

### Goal 5: Minimize hallucination

Every numerical and causal claim in the final answer should be tied to evidence produced during the investigation.

## 6. Non-Goals

The first version does not need to support:

* Every cricket match ever played
* Live match analysis
* Multiple agents
* User-uploaded match files
* Betting recommendations
* Complex cricket simulation
* Deep player career modeling
* Public deployment at large scale
* Raw chain-of-thought display
* Fully custom production frontend development
* Highly bespoke cricket visualizations beyond what is practical in the Prefab UI MVP

The demo should prioritize reliability, clarity, and polish over breadth.

## 7. Recommended MVP Scope

The MVP should focus on a curated set of T20 matches.

T20 is the best format for the demo because:

* Matches are short and easy to explain
* Phases are intuitive: powerplay, middle overs, death overs
* Momentum swings are visually obvious
* Counterfactual moments are easier to communicate
* Casual viewers can understand the storyline quickly

### MVP match library

The first version should include 8–12 curated T20 matches with known rich storylines.

Each match should be prevalidated to ensure:

* Complete ball-by-ball data exists
* Both innings are available
* Key phases are meaningful
* Pivot moments can be detected
* The final explanation is interesting

### MVP UI framework

The MVP dashboard should be implemented using **Prefab UI**.

Prefab UI is recommended because WicketWise is a Python-heavy, agentic AI demo. Keeping the dashboard close to the Python orchestration layer should reduce frontend complexity and make it easier to update the UI as the reasoning loop evolves.

The MVP should use Prefab UI for:

* Match selector
* Match summary header
* Main dashboard grid
* Auditable reasoning trace
* Evidence ledger table
* Hypothesis cards
* Pivot moment cards
* Counterfactual cards
* Factor attribution visualization
* Final verdict panel
* Self-check panel

If a specific cricket visualization becomes too complex for built-in Prefab UI chart components, the MVP should use a simplified chart first and only add custom frontend visualization if needed.

## 8. Core Product Flow

### Step 1: User selects a match

The user lands on the app and selects a curated match from a dropdown or match card grid.

The match card should show:

* Teams
* Date
* Venue
* Match type
* Result
* Winning margin

Prefab UI should render the match library using selectable cards or a dropdown paired with a clear analysis button.

### Step 2: User starts the investigation

The user clicks a button such as:

> Analyze why Team X lost

The app then starts a visible reasoning process.

The button should trigger the backend analysis loop and update Prefab UI state as reasoning events, tool results, hypotheses, and verdict sections become available.

### Step 3: AI creates an investigation plan

The agent identifies candidate reasons for the loss from a fixed hypothesis taxonomy.

Example hypotheses:

* Powerplay collapse
* Middle-over slowdown
* Death-overs failure
* Top-order failure
* Finisher failure
* Bowling matchup failure
* Fielding or extras cost
* Toss or conditions factor
* Partnership breakdown
* Opponent outlier performance

### Step 4: AI requests evidence

The agent requests data from available tools. The UI should show these requests in the activity stream.

Example:

> Checking powerplay performance against venue baseline.

### Step 5: AI observes evidence

The app converts returned data into evidence objects.

Each evidence object should support one or more claims.

### Step 6: AI judges hypotheses

Each hypothesis is marked as:

* Supported
* Partially supported
* Refuted
* Unknown

The agent assigns a confidence score and explains the judgment using evidence.

### Step 7: AI identifies pivot moments

The app highlights 2–3 decisive match moments where win probability or match control shifted sharply.

### Step 8: AI runs bounded counterfactuals

For each pivot moment, the agent estimates what might have changed under a limited alternate assumption.

Counterfactuals must be labeled as estimates, not facts.

### Step 9: AI synthesizes final verdict

The agent writes a concise, professional post-match explanation.

The verdict should include:

* Main reason for the loss
* Secondary factors
* Key pivot moments
* Bounded counterfactual insight
* Overall confidence

### Step 10: AI self-checks the answer

Before final output, the agent verifies that:

* Numerical claims have evidence
* Causal claims have evidence
* Factor percentages sum to 100
* Unsupported claims are removed
* Counterfactuals are clearly labeled as estimates

## 9. Key Features

## 9.1 Match Selector

The match selector lets users choose from curated matches.

### Requirements

* Display match cards or dropdown list
* Show teams, date, venue, and result
* Indicate which team will be analyzed as the losing team
* Allow the user to start analysis with one click
* Implement the selector using Prefab UI cards, select inputs, or equivalent interactive components

### Success criteria

A first-time user can select a match and understand what will be analyzed within 10 seconds.

## 9.2 Match Summary Header

The match summary header provides immediate context.

### Should display

* Team names
* Final scores
* Venue
* Date
* Toss result
* Match result
* Winning margin
* Player of match, if available

### Prefab UI guidance

Use a top-level Prefab UI card or header region with compact stat blocks and badges. The header should be readable at a glance and remain visible before the investigation starts.

### Purpose

This grounds the analysis before the AI begins reasoning.

## 9.3 Auditable Reasoning Trace

The reasoning trace is the core agentic demo feature.

It should show a live sequence of reasoning events without exposing raw private chain-of-thought.

### Recommended label

Use:

> Auditable Reasoning Trace

Avoid:

> Chain of Thought

### Trace event types

* Planning
* Tool request
* Evidence received
* Hypothesis judgment
* Counterfactual estimate
* Verification check
* Final synthesis
* Fallback or uncertainty

### Example trace entries

* Planning investigation: selected five candidate hypotheses.
* Requesting powerplay performance for the losing team.
* Evidence received: losing team scored below venue baseline in the powerplay.
* Judgment: powerplay collapse is partially supported.
* Verification: all numerical claims are linked to evidence.

### Prefab UI guidance

Use a scrollable Prefab UI panel, list, or timeline-like card stack. Each event should include a timestamp or sequence number, event type badge, short text summary, and optional linked evidence ID.

### Success criteria

The evaluator should be able to understand the agent’s process just by reading the trace.

## 9.4 Evidence Ledger

The evidence ledger stores every data-backed claim used by the agent.

### Each evidence item should include

* Evidence ID
* Source tool
* Data summary
* Supported claim
* Confidence
* Related hypothesis

### Example

**EVID-004**

Source: phase performance tool

Claim supported: The losing team underperformed in the powerplay.

Data summary: 31 runs, 4 wickets, run rate below venue baseline.

### Prefab UI guidance

Use a Prefab UI data table for the evidence ledger. The table should support scanning, sorting, and expansion into detail views where practical.

Recommended columns:

* Evidence ID
* Source tool
* Claim
* Confidence
* Related hypothesis
* Used in final verdict

### Purpose

The evidence ledger makes the app feel rigorous and reduces hallucination risk.

## 9.5 Hypothesis Cards

Hypothesis cards show how the agent evaluates possible explanations.

### Each card should display

* Hypothesis title
* Status badge
* Confidence score
* 1–3 supporting or refuting evidence points
* Short explanation

### Status values

* Testing
* Supported
* Partially supported
* Refuted
* Unknown

### Prefab UI guidance

Use Prefab UI cards with badges and progress indicators. The status badge should be visually prominent so users can immediately distinguish supported, partially supported, refuted, and unknown hypotheses.

### Success criteria

A user can quickly see which explanations mattered most and which were ruled out.

## 9.6 Worm Graph and Match Progression

The main visual chart should show innings progression.

### Should display

* Over-by-over runs
* Wickets
* Required run rate, if relevant
* Win probability overlay, if available
* Highlighted pivot moments

### Prefab UI guidance

Use Prefab UI chart components for the MVP where possible. The initial MVP may use a simplified innings progression chart if custom worm-graph behavior is too expensive.

The MVP chart should, at minimum, show:

* Over-by-over score progression
* Wicket markers
* Highlighted pivot overs or balls

If Prefab UI’s built-in charts cannot support the desired cricket-specific interaction, create a simplified version first and defer a custom React/D3-style visualization to a post-MVP enhancement.

### Purpose

This gives the user a visual explanation of where the match changed.

## 9.7 Pivot Moment Cards

Pivot cards explain the most decisive moments in the match.

### Each card should include

* Over or ball
* Actual event
* Match state before the event
* Match state after the event
* Estimated win-probability swing
* Why the moment mattered

### Prefab UI guidance

Use a small card grid beneath or beside the match progression chart. Each card should link back to evidence IDs and to the pivot marker on the chart where possible.

### Success criteria

The user should be able to identify the match’s turning points without reading the full report.

## 9.8 Bounded Counterfactual Cards

Counterfactual cards show limited alternate-history reasoning.

### Each card should include

* Actual event
* Counterfactual assumption
* Estimated effect
* Confidence level
* Evidence IDs
* Caveat

### Example

> If the batting side had achieved a venue-average death-over return instead of losing two wickets, the chase would likely have remained competitive. Confidence: medium.

### Important constraint

Counterfactuals must be framed as estimates, not certain outcomes.

### Prefab UI guidance

Use Prefab UI cards with a clear “Estimate” or “Counterfactual” badge. Caveats should be visible without requiring users to expand details.

## 9.9 Factor Attribution Bar

The factor attribution bar shows the relative weight of confirmed causes.

### Requirements

* Factors must sum to 100%
* Every factor must link to evidence
* Unknown or unsupported factors should not receive attribution

### Example factors

* Powerplay collapse: 35%
* Middle-over slowdown: 25%
* Death-over failure: 30%
* Fielding/extras: 10%

### Prefab UI guidance

Use a Prefab UI chart, progress bar group, or compact attribution visualization. Every segment should map to a confirmed factor and expose evidence IDs in the label, tooltip, or adjacent detail list.

### Purpose

This forces the agent to prioritize explanations rather than merely listing them.

## 9.10 Final Verdict Panel

The final verdict is the polished payoff.

### Should include

* Headline
* Short verdict
* Detailed explanation
* Main cause
* Secondary causes
* Pivot moment summary
* Confidence level
* Evidence references

### Tone

The verdict should read like a professional sports analysis, but with clearer evidence grounding.

### Prefab UI guidance

Use a large final panel with a headline, confidence badge, supporting evidence references, and a concise narrative. The final verdict should feel distinct from intermediate trace events.

## 9.11 Self-Check Panel

The self-check panel shows whether the output passed validation.

### Checks

* All numerical claims cited
* All causal claims cited
* Factor percentages sum to 100
* Unsupported claims removed
* Counterfactuals labeled as estimates
* Tool failures handled transparently

### Prefab UI guidance

Use checklist rows with pass, warning, or fail badges. Any failed check should show a short explanation and the affected claim or section.

### Success criteria

The evaluator can clearly see that the app includes internal verification, not just generation.

## 10. Reasoning and Prompting Requirements

The LLM prompt must support the following capabilities:

### Explicit reasoning instructions

The prompt should instruct the model to reason step by step and think before answering.

### Structured output

The prompt should require valid JSON outputs for each reasoning phase.

### Reasoning and tool separation

The prompt should clearly separate:

* Reasoning steps
* Tool requests
* Tool observations
* Final synthesis

### Conversation loop support

The prompt should support multi-turn interaction where the model can request data, wait for results, update context, and continue.

### Instructional framing

The prompt should provide examples of correct tool requests and observations.

### Internal self-checks

The model should verify evidence coverage, factor totals, unsupported claims, and counterfactual caveats.

### Reasoning type awareness

Every reasoning step should be tagged with a reasoning type, such as:

* Planning
* Lookup
* Arithmetic
* Comparison
* Causal analysis
* Counterfactual
* Synthesis
* Verification
* Fallback

### Error handling

The prompt should instruct the model to avoid guessing when tools fail or evidence is missing.

## 11. Prefab UI Implementation Requirements

Prefab UI should be the default frontend framework for the MVP dashboard.

### Why Prefab UI

Prefab UI is recommended for WicketWise because:

* The app is primarily a Python-based agent and data-tool demo.
* The UI needs to display structured state emitted by the agent loop.
* The MVP needs speed, clarity, and polish more than fully custom frontend engineering.
* Dashboard components, cards, tables, charts, badges, and state-driven views map well to the product requirements.

### Required Prefab UI usage

The MVP should use Prefab UI for:

* Primary dashboard layout
* Interactive match selector
* Analysis start button
* Live reasoning trace
* Evidence ledger
* Hypothesis cards
* Match progression chart or simplified chart
* Factor attribution visualization
* Pivot and counterfactual cards
* Final verdict panel
* Self-check panel

### State model

The app should maintain a structured dashboard state object that Prefab UI can render incrementally.

Recommended top-level state fields:

```json
{
  "selected_match": {},
  "analysis_status": "idle | running | complete | failed",
  "trace_events": [],
  "evidence_ledger": [],
  "hypotheses": [],
  "pivot_moments": [],
  "counterfactuals": [],
  "factor_attribution": [],
  "final_verdict": {},
  "self_check": {}
}
```

### Update behavior

During analysis, the UI should update as soon as each structured event becomes available.

Expected update sequence:

1. Set analysis status to running.
2. Append planning events to the reasoning trace.
3. Append tool request events.
4. Add evidence rows when tool outputs return.
5. Update hypothesis cards as judgments are made.
6. Render pivot moments and counterfactuals.
7. Render factor attribution.
8. Render final verdict.
9. Render self-check results.
10. Set analysis status to complete.

### Design constraints

* Prefer reusable Prefab UI components over custom frontend code.
* Keep the layout demo-friendly and readable on a laptop screen.
* Avoid exposing raw chain-of-thought.
* Use compact summaries first, with expandable details where needed.
* Use badges and status indicators to reduce text density.
* Build the worm graph pragmatically; do not block the MVP on highly custom charting.

### Fallback approach

If Prefab UI does not support a specific desired interaction, the MVP should use a simpler component rather than delaying the demo.

Examples:

* Use a simple line chart instead of a fully custom worm graph.
* Use evidence IDs in table rows instead of complex hover interactions.
* Use card-based pivot summaries instead of chart-linked popovers.
* Use a compact progress-bar attribution display instead of a custom stacked chart.

## 12. UX Principles

### Principle 1: Show the investigation, not just the answer

The user should feel like they are watching an analyst work through the problem.

### Principle 2: Make evidence visible

Every important claim should be traceable to an evidence object.

### Principle 3: Keep cricket understandable

Avoid excessive cricket jargon. Use plain-language explanations where possible.

### Principle 4: Make uncertainty explicit

When evidence is weak, the app should say so.

### Principle 5: Prefer reliability over breadth

A curated set of matches is better than an open-ended match search that may fail during the demo.

### Principle 6: Prefer Prefab UI speed and consistency for MVP polish

For the MVP, use Prefab UI’s standard layout and component patterns wherever practical. The first version should feel coherent and reliable rather than overly custom.

## 13. User Interface Layout

## 13.1 Top Area

* Product name
* Match selector
* Match summary header
* Analyze button

Prefab UI should render this as a clear header region with primary interaction controls.

## 13.2 Main Dashboard Area

Left side:

* Worm graph or simplified match progression chart
* Win-probability overlay, if available
* Pivot markers

Right side:

* Auditable reasoning trace
* Live phase status

Prefab UI should use a dashboard grid layout with the chart occupying the larger visual area and the reasoning trace remaining visible beside it.

## 13.3 Middle Area

* Hypothesis cards
* Evidence ledger preview
* Factor attribution bar

Prefab UI should use responsive cards and a data table preview. The user should be able to scan hypothesis outcomes quickly before opening more detailed evidence.

## 13.4 Bottom Area

* Pivot moment cards
* Counterfactual cards
* Final verdict panel
* Self-check panel

The final verdict and self-check should be visually distinct so the demo has a clear conclusion.

## 14. Demo Script

### Opening

The presenter selects a famous T20 match and says:

> Instead of asking the model to simply explain the result, this app forces the model to investigate with structured reasoning and evidence.

### Step 1: Start analysis

The presenter clicks:

> Analyze why the losing team lost

### Step 2: Show planning

The presenter points to the reasoning trace:

> The model first chooses hypotheses from a fixed taxonomy rather than inventing explanations freely.

### Step 3: Show tool use

The presenter highlights BigQuery-backed tool requests:

> The model does not generate statistics. It requests data from analytical tools.

### Step 4: Show Prefab UI dashboard structure

The presenter highlights the dashboard layout:

> The MVP dashboard is built in Prefab UI, so the agent’s structured state appears directly as cards, charts, evidence tables, and verification panels.

### Step 5: Show hypothesis cards

The presenter explains:

> Each hypothesis is marked supported, partially supported, refuted, or unknown, with confidence and evidence.

### Step 6: Show pivot moments

The presenter points to the worm graph and pivot cards:

> The app identifies where the match actually shifted.

### Step 7: Show final verdict

The presenter concludes:

> The final report is generated only from evidence collected earlier, and then verified with a self-check pass.

## 15. Success Metrics

### Product success metrics

* User can complete a match analysis in one click
* Final verdict is understandable to a non-expert cricket fan
* Dashboard clearly shows planning, tool use, evidence, judgment, and verification
* No unsupported numerical claims appear in final output
* Demo can be completed reliably using curated matches
* Prefab UI dashboard can render the main MVP flow without custom frontend work becoming a blocker

### Evaluation success metrics

The app should clearly satisfy these assignment criteria:

* Explicit reasoning instructions
* Structured output format
* Separation of reasoning and tools
* Conversation loop support
* Instructional framing
* Internal self-checks
* Reasoning type awareness
* Error handling and fallbacks
* Overall prompt clarity and robustness

### Prefab UI success metrics

* The dashboard layout is readable on a laptop screen.
* The reasoning trace updates as the analysis progresses.
* Evidence ledger rows are easy to scan and inspect.
* Hypothesis statuses are visually clear.
* Final verdict and self-check are visible as the demo payoff.
* The MVP does not require a separate custom frontend build to demonstrate the core product promise.

## 16. Risks and Mitigations

### Risk: The model hallucinates statistics

**Mitigation:** The model should never create numbers. All numbers must come from tool results or provided match context.

### Risk: Counterfactuals sound too certain

**Mitigation:** Label all counterfactuals as estimates and include confidence levels.

### Risk: The UI feels too text-heavy

**Mitigation:** Use badges, cards, charts, progress states, and collapsible details.

### Risk: Cricket is too niche for evaluators

**Mitigation:** Use simple explanations and visual match progression. Emphasize reasoning, not cricket expertise.

### Risk: Open-ended match input fails

**Mitigation:** Use curated matches for the demo and treat open-ended search as a stretch goal.

### Risk: Agent loop feels slow

**Mitigation:** Precompute deterministic data, cache curated match results, and stream progress continuously.

### Risk: Prefab UI charting is not flexible enough for a full cricket worm graph

**Mitigation:** Start with a simplified match progression chart using supported Prefab UI chart patterns. Add wicket markers and pivot annotations only as supported. Defer highly custom worm-graph interactions to a post-MVP custom visualization.

### Risk: Prefab UI framework churn affects implementation

**Mitigation:** Keep the MVP UI simple, use standard Prefab UI components, and isolate dashboard state generation from rendering logic so the app can migrate later if needed.

### Risk: The dashboard becomes too dependent on frontend-specific behavior

**Mitigation:** Keep the canonical analysis output as structured JSON. Prefab UI should render the analysis state, but the reasoning, evidence, verdict, and self-check data should remain framework-independent.

## 17. MVP Acceptance Criteria

The MVP is complete when:

1. A user can select a curated T20 match.
2. The app displays a match summary.
3. The app uses Prefab UI as the primary MVP dashboard interface.
4. The app streams an auditable reasoning trace.
5. The agent tests at least five hypotheses.
6. Each hypothesis has a status, confidence score, and evidence.
7. The dashboard shows match progression and pivot moments.
8. The app generates bounded counterfactuals.
9. The app produces factor attribution summing to 100%.
10. The app generates a final evidence-backed verdict.
11. The app displays a self-check result.
12. The final output contains no unsupported numerical claims.
13. The demo can be completed reliably from start to finish.

## 18. Future Enhancements

Potential post-MVP features:

* Open-ended match search
* ODI and Test match support
* Exportable PDF report
* Shareable analysis link
* Similar historical match comparison
* Voice narration of the verdict
* “Argue the other side” mode
* Fan-friendly simplified mode
* Analyst mode with deeper statistics
* Multi-match trend analysis
* Custom cricket worm graph component
* Rich chart-linked evidence popovers
* Migration to a full React/Next.js frontend if production requirements outgrow Prefab UI

## 19. Product Positioning

WicketWise should be presented as:

> A single-agent AI reasoning dashboard that uses Gemini 3.1 Flash-Lite, BigQuery, and Prefab UI to produce evidence-grounded cricket match explanations.

The strongest message for evaluators is:

> The app demonstrates that good agent design, structured prompts, tool grounding, self-checks, and a clear Prefab UI dashboard can make a lightweight model perform complex analytical reasoning reliably.

## 20. Recommended MVP Tagline

**WicketWise: Watch an AI analyst investigate the match, not just summarize it.**

## 21. Final Recommendation

Build the MVP around a curated T20 match library, a polished Prefab UI reasoning dashboard, BigQuery-backed evidence tools, and a strict structured-output LLM prompt.

The product should prioritize showing the reasoning process clearly. The most impressive part of the demo should be the visible journey from hypothesis to evidence to judgment to verified final verdict.

Prefab UI should be used as the MVP dashboard framework because it aligns with the app’s Python-first, structured-state, agentic demo requirements. For the first version, favor fast, reliable, component-driven dashboard construction over a fully custom frontend. If future production needs require deeper visualization or routing capabilities, the structured analysis state should make a later frontend migration feasible.
