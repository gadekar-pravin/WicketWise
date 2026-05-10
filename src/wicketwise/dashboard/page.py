"""Custom HTML page template wrapping the Prefab UI dashboard."""

from __future__ import annotations

import json

from prefab_ui.app import PrefabApp
from prefab_ui.renderer import get_renderer_head

_CUSTOM_PAGE_TEMPLATE = """\
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <link rel="icon" href="data:image/svg+xml,\
<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'>\
<text y='14' font-size='14'>&#x1F3CF;</text></svg>">
{renderer_head}
  <style>
    body {{
      margin: 0;
      background: #efe9da;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      background-image:
        radial-gradient(circle at 18% 0%, rgba(255,255,255,.45), transparent 38%),
        radial-gradient(circle at 92% 100%, rgba(21,20,15,.035), transparent 50%);
    }}
    #root {{
      flex: 1;
      max-width: 1320px;
      margin: 0 auto;
      padding: 0;
      width: 100%;
      box-sizing: border-box;
    }}
    .ww-page-footer {{
      width: 100%;
      border-top: 1px solid #15140f;
      background: transparent;
      padding: 1.5rem 3.5rem 2rem;
      box-sizing: border-box;
    }}
    .ww-page-footer-inner {{
      max-width: 1320px;
      margin: 0 auto;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
      flex-wrap: wrap;
    }}
    .ww-page-footer span {{
      font-family: 'Geist', system-ui, sans-serif;
      font-size: 0.7rem;
      font-weight: 500;
      letter-spacing: 0.1em;
      text-transform: uppercase;
      color: #8b8472;
    }}
    .ww-page-footer b {{
      color: #15140f;
      font-weight: 600;
    }}
    .ww-page-footer .ww-sep {{
      color: #d8d1bd;
    }}
    @media (max-width: 760px) {{
      .ww-page-footer {{
        padding: 1.25rem 1.25rem 1.75rem;
      }}
      .ww-page-footer-inner {{
        justify-content: flex-start;
      }}
    }}
  </style>
</head>
<body>
  <div id="root"></div>
  <script id="prefab:initial-data" type="application/json">{data}</script>

  <footer class="ww-page-footer">
    <div class="ww-page-footer-inner">
      <span><b>WicketWise</b></span>
      <span class="ww-sep">|</span>
      <span>Investigative Analysis</span>
      <span class="ww-sep">|</span>
      <span>Prefab UI</span>
      <span class="ww-sep">|</span>
      <span>Agent Trace</span>
      <span class="ww-sep">|</span>
      <span>Build 2026</span>
    </div>
  </footer>
</body>
</html>"""


def render_page(app: PrefabApp) -> str:
    """Render the PrefabApp inside the custom WicketWise page template."""
    renderer_head = get_renderer_head()
    data_json = json.dumps(app.to_json(), separators=(",", ":"))
    safe_json = data_json.replace("</", r"<\/")

    return _CUSTOM_PAGE_TEMPLATE.format(
        title=app.title,
        renderer_head=renderer_head,
        data=safe_json,
    )
