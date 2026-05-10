from __future__ import annotations

from collections.abc import Callable
from typing import Annotated

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from wicketwise.agent.gemini import run_gemini_analysis
from wicketwise.agent.loop import run_mock_analysis
from wicketwise.agent.schemas import AnalysisStatusResponse, AnalyzeRequest, AnalyzeResponse
from wicketwise.analysis.renderer import render_status_slots
from wicketwise.analysis.state import AnalysisStore, analysis_store
from wicketwise.config import Settings, get_settings
from wicketwise.dashboard.app import build_dashboard
from wicketwise.dashboard.page import render_page
from wicketwise.data.repository import BigQueryMatchRepository, get_match_repository
from wicketwise.data.schemas import InningsProgressionRow, MatchDataResponse, MatchLibraryRow
from wicketwise.tools.cricket import build_evidence_preview

app = FastAPI(title="WicketWise")

MatchRepositoryDep = Annotated[BigQueryMatchRepository, Depends(get_match_repository)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
AnalysisRunner = Callable[[str, BigQueryMatchRepository, AnalysisStore], None]


@app.get("/", response_class=HTMLResponse)
def dashboard(repository: MatchRepositoryDep) -> HTMLResponse:
    matches = repository.list_matches()
    return HTMLResponse(render_page(build_dashboard(matches)))


@app.get("/api/matches", response_model=list[MatchLibraryRow])
def list_matches(repository: MatchRepositoryDep) -> list[MatchLibraryRow]:
    return repository.list_matches()


@app.get("/api/match-data/{match_id}", response_model=MatchDataResponse)
def get_match_data(match_id: str, repository: MatchRepositoryDep) -> MatchDataResponse:
    summary = repository.get_match_summary(match_id)
    if summary is None:
        raise HTTPException(status_code=404, detail="Match not found.")

    progression = repository.get_match_progression(match_id)
    return MatchDataResponse(
        summary=summary,
        progression=progression,
        progression_chart=build_progression_chart(progression),
        evidence_preview=build_evidence_preview(match_id, repository),
    )


def build_progression_chart(progression: list[InningsProgressionRow]) -> list[dict[str, object]]:
    """Convert innings progression into chart-ready cumulative rows."""
    by_over: dict[int, dict[str, object]] = {}
    for row in progression:
        chart_row = by_over.setdefault(row.over, {"over": row.over})
        chart_row[f"innings_{row.innings_number}"] = row.cumulative
    return [by_over[over] for over in sorted(by_over)]


def get_analysis_runner(settings: SettingsDep) -> AnalysisRunner:
    if settings.analysis_mode == "mock":
        return run_mock_analysis
    return run_gemini_analysis


@app.post("/api/analyze", response_model=AnalyzeResponse)
def start_analysis(
    request: AnalyzeRequest,
    background_tasks: BackgroundTasks,
    repository: MatchRepositoryDep,
    analysis_runner: Annotated[AnalysisRunner, Depends(get_analysis_runner)],
) -> AnalyzeResponse:
    summary = repository.get_match_summary(request.match_id)
    if summary is None:
        raise HTTPException(status_code=404, detail="Match not found.")

    state = analysis_store.create(match_id=request.match_id, losing_team=summary.loser)
    background_tasks.add_task(analysis_runner, state.analysis_id, repository, analysis_store)
    return AnalyzeResponse(analysis_id=state.analysis_id, status="running")


@app.get("/api/status/{analysis_id}", response_model=AnalysisStatusResponse)
def get_analysis_status(analysis_id: str) -> AnalysisStatusResponse:
    state = analysis_store.get(analysis_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    return AnalysisStatusResponse(
        status=state.status,
        error=state.error,
        **render_status_slots(state),
    )
