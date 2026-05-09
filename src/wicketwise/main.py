from __future__ import annotations

from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from wicketwise.dashboard.app import build_dashboard
from wicketwise.data.repository import BigQueryMatchRepository, get_match_repository
from wicketwise.data.schemas import MatchDataResponse, MatchLibraryRow
from wicketwise.tools.cricket import build_evidence_preview

app = FastAPI(title="WicketWise")

MatchRepositoryDep = Annotated[BigQueryMatchRepository, Depends(get_match_repository)]


@app.get("/", response_class=HTMLResponse)
def dashboard() -> HTMLResponse:
    return HTMLResponse(build_dashboard().html())


@app.get("/api/matches", response_model=list[MatchLibraryRow])
def list_matches(repository: MatchRepositoryDep) -> list[MatchLibraryRow]:
    return repository.list_matches()


@app.get("/api/match-data/{match_id}", response_model=MatchDataResponse)
def get_match_data(match_id: str, repository: MatchRepositoryDep) -> MatchDataResponse:
    summary = repository.get_match_summary(match_id)
    if summary is None:
        raise HTTPException(status_code=404, detail="Match not found.")

    return MatchDataResponse(
        summary=summary,
        progression=repository.get_match_progression(match_id),
        evidence_preview=build_evidence_preview(match_id, repository),
    )
