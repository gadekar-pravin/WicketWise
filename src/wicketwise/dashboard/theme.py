"""WicketWise parchment-cricket theme — scholarly magazine-editorial aesthetic."""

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
@import url('https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400;1,6..72,500&display=swap');

/* App root — parchment background, centered, generous padding */
.pf-app-root {
  padding: 2.5rem 2rem;
  max-width: 72rem;
  margin: 0 auto;
  background-color: #efe9da;
}

/* Card — parchment surface, subtle shadow, minimal radius */
.pf-card {
  background: #f5f0e3;
  border: 1px solid #d8d1bd;
  border-radius: 4px;
  box-shadow: 0 1px 0 rgba(21,20,15,.04), 0 0 0 1px rgba(21,20,15,.08);
}
.pf-card-header { padding: 1.5rem 1.75rem 0.75rem; }
.pf-card-content { padding: 0.75rem 1.75rem 1.5rem; }

/* Card title — serif italic */
.pf-card-title {
  font-family: 'Newsreader', Georgia, serif;
  font-style: italic;
  font-weight: 400;
  color: #15140f;
}
.pf-card-description {
  color: #8b8472;
  font-size: 0.8rem;
  letter-spacing: 0.03em;
}

/* Headings — serif italic globally */
h1, h2, h3, h4 {
  font-family: 'Newsreader', Georgia, serif;
  font-style: italic;
  font-weight: 400;
  color: #15140f;
}

/* Badge — pill shape, uppercase, small */
.pf-badge {
  border-radius: 999px;
  font-size: 0.7rem;
  font-weight: 500;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  padding: 0.2em 0.7em;
}
.pf-badge-variant-default {
  background: #2c5a3f; color: #f5f0e3;
}
.pf-badge-variant-secondary {
  background: #e6dfcb; color: #645e51;
  border: 1px solid #d8d1bd;
}
.pf-badge-variant-success {
  background: rgba(44,90,63,.1); color: #2c5a3f;
  border: 1px solid rgba(44,90,63,.2);
}
.pf-badge-variant-warning {
  background: rgba(184,132,25,.1); color: #92680f;
  border: 1px solid rgba(184,132,25,.2);
}
.pf-badge-variant-destructive {
  background: rgba(168,54,38,.1); color: #a83626;
  border: 1px solid rgba(168,54,38,.2);
}
.pf-badge-variant-info {
  background: rgba(44,90,63,.08); color: #2c5a3f;
  border: 1px solid rgba(44,90,63,.15);
}
.pf-badge-variant-outline {
  background: transparent; color: #645e51;
  border: 1px solid #d8d1bd;
}

/* Alert variants — subtle tinted parchment */
.pf-alert { border-radius: 4px; }
.pf-alert-variant-success {
  background: rgba(44,90,63,.06);
  border-color: rgba(44,90,63,.2);
}
.pf-alert-variant-info {
  background: rgba(44,90,63,.04);
  border-color: rgba(44,90,63,.15);
}
.pf-alert-variant-warning {
  background: rgba(184,132,25,.06);
  border-color: rgba(184,132,25,.2);
}
.pf-alert-variant-destructive {
  background: rgba(168,54,38,.06);
  border-color: rgba(168,54,38,.2);
}

/* Table — scholarly numerals, rule-colored borders */
.pf-table-cell {
  padding: 0.75rem 0.625rem;
  font-size: 0.825rem;
  font-variant-numeric: tabular-nums;
  color: #2a2820;
  border-color: #e1dac5;
}
.pf-table-row { border-color: #e1dac5; }
.pf-table-row:hover { background: rgba(44,90,63,.03); }

/* Progress bars — parchment track */
.pf-progress, .pf-progress-track { background: #e6dfcb; }

/* Muted text */
.text-muted-foreground { color: #8b8472; }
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
