from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from wicketwise.dashboard.app import build_dashboard

app = FastAPI(title="WicketWise")


@app.get("/", response_class=HTMLResponse)
def dashboard() -> HTMLResponse:
    return HTMLResponse(build_dashboard().html())
