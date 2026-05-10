"""WicketWise parchment-cricket theme for the editorial investigation dossier."""

from __future__ import annotations

from prefab_ui.themes.base import Theme

# CSS variable declarations for :root (light mode only)
_WICKETWISE_LIGHT_VARS = (
    "--background: #efe9da;"
    " --foreground: #15140f;"
    " --card: #f5f0e3;"
    " --card-foreground: #15140f;"
    " --popover: #f5f0e3;"
    " --popover-foreground: #15140f;"
    " --secondary: #e6dfcb;"
    " --secondary-foreground: #2a2820;"
    " --muted: #e6dfcb;"
    " --muted-foreground: #8b8472;"
    " --primary: #2c5a3f;"
    " --primary-foreground: #f5f0e3;"
    " --ring: #2c5a3f;"
    " --destructive: #a83626;"
    " --success: #2c5a3f;"
    " --warning: #b88419;"
    " --info: #58886a;"
    " --border: #d8d1bd;"
    " --input: #d8d1bd;"
    " --chart-1: #2c5a3f;"
    " --chart-2: #a83626;"
    " --chart-3: #b88419;"
    " --chart-4: #58886a;"
    " --chart-5: #c45e4e;"
    " --radius: 0.25rem;"
)

_WICKETWISE_CSS = """\
@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400;1,6..72,500&display=swap');

:root {
  --ww-paper: #efe9da;
  --ww-paper-2: #f5f0e3;
  --ww-paper-deep: #e6dfcb;
  --ww-ink: #15140f;
  --ww-ink-2: #2a2820;
  --ww-ink-soft: #645e51;
  --ww-ink-mute: #8b8472;
  --ww-rule: #d8d1bd;
  --ww-rule-soft: #e1dac5;
  --ww-pitch: #2c5a3f;
  --ww-pitch-2: #58886a;
  --ww-leather: #a83626;
  --ww-amber: #b88419;
  --ww-shadow-card: 0 1px 0 rgba(21,20,15,.04), 0 0 0 1px rgba(21,20,15,.08);
  --ww-serif: 'Instrument Serif', 'Newsreader', Georgia, serif;
  --ww-serif-body: 'Newsreader', Georgia, serif;
  --ww-sans: 'Geist', ui-sans-serif, system-ui, sans-serif;
  --ww-mono: 'Geist Mono', ui-monospace, 'SFMono-Regular', monospace;
}

.pf-app-root {
  max-width: 1320px;
  margin: 0 auto;
  padding: 56px 56px 96px;
  background: transparent;
  color: var(--ww-ink);
  font-family: var(--ww-sans);
  font-size: 14px;
  line-height: 1.5;
}

.ww-shell { min-height: 100vh; }
.ww-masthead {
  display: grid;
  grid-template-columns: auto 1fr auto;
  gap: 28px;
  align-items: end;
  padding-bottom: 22px;
  border-bottom: 1px solid var(--ww-ink);
  margin-bottom: 28px;
}
.ww-wordmark {
  display: flex;
  align-items: baseline;
  gap: 12px;
  font-family: var(--ww-serif);
  font-size: 56px;
  line-height: .95;
  color: var(--ww-ink);
}
.ww-wordmark em { color: var(--ww-pitch); font-style: italic; }
.ww-mark {
  width: 40px;
  height: 40px;
  border: 1.5px solid var(--ww-ink);
  border-radius: 999px;
  display: inline-grid;
  place-items: center;
  font-family: var(--ww-mono);
  font-size: 13px;
  background: var(--ww-paper-2);
  transform: translateY(-4px);
}
.ww-masthead-meta {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding-bottom: 8px;
}
.ww-tagline {
  font-family: var(--ww-serif);
  font-size: 22px;
  font-style: italic;
  line-height: 1.15;
  color: var(--ww-ink-2);
}
.ww-status-stack {
  display: flex;
  flex-direction: column;
  gap: 8px;
  align-items: flex-end;
  padding-bottom: 10px;
}

.ww-kicker,
.ww-section-num,
.ww-meta-label,
.ww-smallcap {
  font-family: var(--ww-mono);
  font-size: 10.5px;
  text-transform: uppercase;
  letter-spacing: .14em;
  color: var(--ww-ink-mute);
}

.ww-section { margin-top: 40px; }
.ww-section-head {
  display: grid;
  grid-template-columns: auto 1fr auto;
  gap: 20px;
  align-items: baseline;
  padding-bottom: 12px;
  margin-bottom: 16px;
  border-bottom: 1px solid var(--ww-rule);
}
.ww-section-title {
  font-family: var(--ww-serif);
  font-size: 32px;
  line-height: 1;
  color: var(--ww-ink);
}
.ww-section-sub {
  justify-self: end;
  max-width: 56ch;
  text-align: right;
  font-family: var(--ww-serif-body);
  font-size: 15px;
  font-style: italic;
  color: var(--ww-ink-soft);
}

.pf-card {
  background: var(--ww-paper-2);
  border: 1px solid var(--ww-rule);
  border-radius: 4px;
  box-shadow: var(--ww-shadow-card);
}
.pf-card-header { padding: 22px 24px 8px; }
.pf-card-content { padding: 10px 24px 22px; }
.pf-card-title,
.ww-card-title {
  font-family: var(--ww-serif);
  font-size: 22px;
  line-height: 1.05;
  color: var(--ww-ink);
  font-style: italic;
  font-weight: 400;
}
.pf-card-description,
.ww-card-sub {
  font-family: var(--ww-serif-body);
  font-size: 13.5px;
  font-style: italic;
  color: var(--ww-ink-soft);
}
.ww-card-flat {
  background: transparent;
  box-shadow: none;
}
.ww-selector-card .pf-card-content { padding-top: 0; }
.ww-selector-row {
  display: grid;
  grid-template-columns: 1fr auto auto;
  gap: 12px;
  align-items: end;
}
.ww-status-banner {
  border: 1px dashed rgba(44,90,63,.4);
  background: rgba(44,90,63,.05);
  border-radius: 3px;
}
.ww-status-banner-destructive {
  border-color: rgba(168,54,38,.35);
  background: rgba(168,54,38,.06);
}

h1, h2, h3, h4 {
  font-family: var(--ww-serif);
  font-style: italic;
  font-weight: 400;
  color: var(--ww-ink);
}
.ww-final-title {
  font-size: 44px;
  line-height: 1.05;
  max-width: 22ch;
}

.pf-badge {
  border-radius: 999px;
  font-family: var(--ww-mono);
  font-size: 10px;
  font-weight: 500;
  letter-spacing: .12em;
  text-transform: uppercase;
  padding: 3px 8px;
}
.pf-badge-variant-default { background: var(--ww-ink); color: var(--ww-paper); }
.pf-badge-variant-secondary {
  background: var(--ww-paper-deep);
  color: var(--ww-ink-soft);
  border: 1px solid var(--ww-rule);
}
.pf-badge-variant-success {
  background: rgba(44,90,63,.1);
  color: var(--ww-pitch);
  border: 1px solid rgba(44,90,63,.22);
}
.pf-badge-variant-warning {
  background: rgba(184,132,25,.1);
  color: #92680f;
  border: 1px solid rgba(184,132,25,.25);
}
.pf-badge-variant-destructive {
  background: rgba(168,54,38,.1);
  color: var(--ww-leather);
  border: 1px solid rgba(168,54,38,.25);
}
.pf-badge-variant-info {
  background: rgba(44,90,63,.08);
  color: var(--ww-pitch);
  border: 1px solid rgba(44,90,63,.16);
}
.pf-badge-variant-outline {
  background: var(--ww-paper);
  color: var(--ww-ink-soft);
  border: 1px solid var(--ww-rule);
}

.pf-button {
  border-radius: 3px;
  font-family: var(--ww-sans);
  font-size: 13px;
}
.pf-select-trigger,
.pf-input {
  border-radius: 3px;
  background: var(--ww-paper-2);
  border-color: var(--ww-rule);
}
.pf-alert {
  border-radius: 3px;
  border-style: dashed;
  box-shadow: none;
}
.pf-alert-variant-info,
.pf-alert-variant-success {
  background: rgba(44,90,63,.05);
  border-color: rgba(44,90,63,.3);
}
.pf-alert-variant-warning {
  background: rgba(184,132,25,.06);
  border-color: rgba(184,132,25,.3);
}
.pf-alert-variant-destructive {
  background: rgba(168,54,38,.06);
  border-color: rgba(168,54,38,.3);
}

.pf-table-cell {
  padding: 10px 12px;
  border-color: var(--ww-rule-soft);
  color: var(--ww-ink-2);
  font-size: 12.5px;
  font-variant-numeric: tabular-nums;
}
.pf-table-header-cell {
  font-family: var(--ww-mono);
  font-size: 10px;
  text-transform: uppercase;
  letter-spacing: .12em;
  color: var(--ww-ink-mute);
}
.pf-table-row { border-color: var(--ww-rule-soft); }
.pf-table-row:hover { background: var(--ww-paper-deep); }

.ww-team-grid,
.ww-meta-grid,
.ww-hyp-grid,
.ww-factor-grid {
  display: grid;
  gap: 16px;
}
.ww-team-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.ww-meta-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.ww-hyp-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.ww-team-block,
.ww-meta,
.ww-hyp-card,
.ww-pivot-card,
.ww-cf-card,
.ww-check-row,
.ww-log-row,
.ww-trace-row {
  border: 1px solid var(--ww-rule);
  background: rgba(245,240,227,.68);
  border-radius: 4px;
}
.ww-team-block {
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.ww-meta {
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.ww-team-name,
.ww-meta-value {
  font-family: var(--ww-serif);
  font-size: 17px;
  line-height: 1.15;
  color: var(--ww-ink);
}
.ww-score {
  font-family: var(--ww-serif);
  font-size: 22px;
  line-height: 1.1;
}
.ww-trace-row {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: 16px;
  padding: 12px 0;
  border-width: 1px 0 0;
  border-style: dashed;
  border-radius: 0;
  background: transparent;
}
.ww-trace-row:first-child { border-top: 0; }
.ww-trace-body { color: var(--ww-ink-2); }
.ww-trace-meta {
  font-family: var(--ww-mono);
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: .1em;
  color: var(--ww-ink-mute);
}
.ww-log-row {
  display: grid;
  grid-template-columns: auto 1fr auto;
  gap: 10px;
  align-items: center;
  padding: 10px 4px;
  border-width: 0 0 1px;
  border-radius: 0;
  background: transparent;
}
.ww-hyp-card { padding: 18px 20px; }
.ww-hyp-title {
  font-family: var(--ww-serif);
  font-size: 22px;
  line-height: 1.05;
  min-width: 0;
  overflow-wrap: break-word;
}
.ww-hyp-desc {
  font-family: var(--ww-serif-body);
  font-size: 14.5px;
  color: var(--ww-ink-2);
}
.ww-progress-row {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 14px;
  align-items: center;
}
.pf-progress,
.pf-progress-track { background: var(--ww-paper-deep); }

.ww-attribution-bar {
  display: flex;
  min-height: 56px;
  overflow: hidden;
  border: 1px solid var(--ww-ink);
  border-radius: 3px;
  background: var(--ww-paper-deep);
}
.ww-factor-item { padding: 12px; color: var(--ww-paper); min-width: 92px; }
.ww-factor-item:nth-child(1) { background: var(--ww-ink); }
.ww-factor-item:nth-child(2) { background: var(--ww-pitch); }
.ww-factor-item:nth-child(3) { background: var(--ww-leather); }
.ww-factor-item:nth-child(4) { background: var(--ww-amber); }
.ww-factor-item:nth-child(n+5) { background: var(--ww-pitch-2); }
.ww-factor-pct {
  font-family: var(--ww-serif);
  font-size: 22px;
  line-height: 1;
}
.ww-factor-name {
  display: block;
  margin-top: 4px;
  font-family: var(--ww-mono);
  font-size: 9.5px;
  text-transform: uppercase;
  letter-spacing: .1em;
}
.ww-pivot-card,
.ww-cf-card { padding: 18px 20px; }
.ww-pivot-card {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: 18px;
}
.ww-pivot-clock {
  border-right: 1px solid var(--ww-rule);
  padding-right: 14px;
  min-width: 80px;
}
.ww-over {
  font-family: var(--ww-serif);
  font-size: 42px;
  line-height: .9;
}
.ww-verdict-card {
  border: 1px solid var(--ww-ink);
  position: relative;
  padding: 32px 36px 36px;
}
.ww-verdict-card::before {
  content: "";
  position: absolute;
  inset: 6px;
  border: 1px solid var(--ww-rule);
  border-radius: 2px;
  pointer-events: none;
}
.ww-verdict-card > * { position: relative; }
.ww-check-row {
  display: grid;
  grid-template-columns: 64px 1fr;
  gap: 14px;
  padding: 12px 14px;
}
.ww-stamp {
  font-family: var(--ww-mono);
  font-size: 10px;
  text-transform: uppercase;
  letter-spacing: .12em;
  color: var(--ww-pitch);
  border: 1px solid rgba(44,90,63,.22);
  background: rgba(44,90,63,.08);
  border-radius: 2px;
  padding: 3px 6px;
  height: fit-content;
}
.ww-empty {
  min-height: 96px;
  display: flex;
  align-items: center;
  color: var(--ww-ink-mute);
}
.text-muted-foreground { color: var(--ww-ink-mute); }

/* Rows with justify-between need full width to distribute space */
.ww-shell .justify-between { width: 100%; }

/* Text elements in flex rows must be shrinkable (badges already have shrink-0) */
.justify-between > span:not([data-slot="badge"]),
.justify-between > h1, .justify-between > h2,
.justify-between > h3, .justify-between > h4,
.justify-between > div[data-slot="card-title"],
.justify-between > p {
  min-width: 0;
  overflow-wrap: break-word;
}

/* Grid content columns must allow text wrapping */
.ww-trace-row > :nth-child(2),
.ww-log-row > :nth-child(2),
.ww-check-row > :nth-child(2),
.ww-pivot-card > :nth-child(2) {
  min-width: 0;
  overflow-wrap: break-word;
}

@media (max-width: 900px) {
  .pf-app-root { padding: 32px 24px 72px; }
  .ww-masthead,
  .ww-section-head {
    grid-template-columns: 1fr;
    align-items: start;
  }
  .ww-status-stack,
  .ww-section-sub {
    justify-self: start;
    align-items: flex-start;
    text-align: left;
  }
  .ww-selector-row,
  .ww-team-grid,
  .ww-meta-grid,
  .ww-hyp-grid,
  .ww-pivot-card {
    grid-template-columns: 1fr;
  }
  .ww-wordmark { font-size: 42px; }
  .ww-mark { width: 34px; height: 34px; }
  .ww-final-title { font-size: 34px; }
}

@media (max-width: 560px) {
  .pf-app-root { padding: 24px 16px 56px; }
  .pf-card-header { padding: 18px 18px 8px; }
  .pf-card-content { padding: 8px 18px 18px; }
  .ww-wordmark { font-size: 36px; }
}
"""

WICKETWISE_THEME = Theme(
    light_css=_WICKETWISE_LIGHT_VARS,
    dark_css=None,
    css=_WICKETWISE_CSS,
    mode="light",
    font="Geist",
    font_mono="Geist Mono",
    gradient=False,
)
