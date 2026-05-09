from __future__ import annotations

from collections.abc import Callable
from typing import Any, Protocol

from pydantic import BaseModel

from wicketwise.data.repository import get_match_repository
from wicketwise.data.schemas import MatchSummary


class CricketDataRepository(Protocol):
    """Repository surface required by deterministic cricket tools."""

    def get_match_summary(self, match_id: str) -> MatchSummary | None: ...

    def get_match_progression(self, match_id: str) -> list[BaseModel]: ...

    def get_phase_performance(self, match_id: str, innings_number: int) -> list[BaseModel]: ...

    def get_partnerships(self, match_id: str, innings_number: int) -> list[BaseModel]: ...

    def get_bowling_matchups(self, match_id: str, innings_number: int) -> list[BaseModel]: ...

    def get_extras_summary(self, match_id: str, innings_number: int) -> list[BaseModel]: ...

    def get_pivot_candidates(self, match_id: str) -> list[BaseModel]: ...


def get_match_summary(
    match_id: str,
    repository: CricketDataRepository | None = None,
) -> dict[str, Any]:
    tool = "get_match_summary"
    repository = _resolve_repository(repository)
    summary = repository.get_match_summary(match_id)
    if summary is None:
        return _missing_match(tool, match_id)
    return {
        "tool": tool,
        "match_id": match_id,
        "available": True,
        "summary": _dump_model(summary),
    }


def get_innings_progression(
    match_id: str,
    innings_number: int,
    repository: CricketDataRepository | None = None,
) -> dict[str, Any]:
    return _innings_rows_tool(
        tool="get_innings_progression",
        match_id=match_id,
        innings_number=innings_number,
        repository=repository,
        row_getter=lambda repo: [
            row
            for row in repo.get_match_progression(match_id)
            if row.innings_number == innings_number
        ],
    )


def get_phase_performance(
    match_id: str,
    innings_number: int,
    repository: CricketDataRepository | None = None,
) -> dict[str, Any]:
    return _innings_rows_tool(
        tool="get_phase_performance",
        match_id=match_id,
        innings_number=innings_number,
        repository=repository,
        row_getter=lambda repo: repo.get_phase_performance(match_id, innings_number),
    )


def get_partnerships(
    match_id: str,
    innings_number: int,
    repository: CricketDataRepository | None = None,
) -> dict[str, Any]:
    return _innings_rows_tool(
        tool="get_partnerships",
        match_id=match_id,
        innings_number=innings_number,
        repository=repository,
        row_getter=lambda repo: repo.get_partnerships(match_id, innings_number),
    )


def get_bowling_matchups(
    match_id: str,
    innings_number: int,
    repository: CricketDataRepository | None = None,
) -> dict[str, Any]:
    return _innings_rows_tool(
        tool="get_bowling_matchups",
        match_id=match_id,
        innings_number=innings_number,
        repository=repository,
        row_getter=lambda repo: repo.get_bowling_matchups(match_id, innings_number),
    )


def get_extras_summary(
    match_id: str,
    innings_number: int,
    repository: CricketDataRepository | None = None,
) -> dict[str, Any]:
    return _innings_rows_tool(
        tool="get_extras_summary",
        match_id=match_id,
        innings_number=innings_number,
        repository=repository,
        row_getter=lambda repo: repo.get_extras_summary(match_id, innings_number),
    )


def get_pivot_candidates(
    match_id: str,
    repository: CricketDataRepository | None = None,
) -> dict[str, Any]:
    tool = "get_pivot_candidates"
    repository = _resolve_repository(repository)
    if repository.get_match_summary(match_id) is None:
        return _missing_match(tool, match_id)

    rows = [_dump_model(row) for row in repository.get_pivot_candidates(match_id)]
    return {
        "tool": tool,
        "match_id": match_id,
        "available": bool(rows),
        "rows": rows,
    }


def build_evidence_preview(
    match_id: str,
    repository: CricketDataRepository | None = None,
) -> dict[str, Any]:
    """Build a compact, tool-backed preview for the selected-match dashboard."""
    repository = _resolve_repository(repository)
    return {
        "match_id": match_id,
        "match_summary": get_match_summary(match_id, repository),
        "innings": [
            {
                "innings_number": innings_number,
                "innings_progression": get_innings_progression(
                    match_id,
                    innings_number,
                    repository,
                ),
                "phase_performance": get_phase_performance(
                    match_id,
                    innings_number,
                    repository,
                ),
                "partnerships": get_partnerships(match_id, innings_number, repository),
                "bowling_matchups": get_bowling_matchups(
                    match_id,
                    innings_number,
                    repository,
                ),
                "extras_summary": get_extras_summary(match_id, innings_number, repository),
            }
            for innings_number in (1, 2)
        ],
        "pivot_candidates": get_pivot_candidates(match_id, repository),
    }


def _innings_rows_tool(
    *,
    tool: str,
    match_id: str,
    innings_number: int,
    repository: CricketDataRepository | None,
    row_getter: Callable[[CricketDataRepository], list[BaseModel]],
) -> dict[str, Any]:
    repository = _resolve_repository(repository)
    if repository.get_match_summary(match_id) is None:
        return _missing_match(tool, match_id)

    rows = [_dump_model(row) for row in row_getter(repository)]
    return {
        "tool": tool,
        "match_id": match_id,
        "innings_number": innings_number,
        "available": bool(rows),
        "rows": rows,
    }


def _resolve_repository(
    repository: CricketDataRepository | None,
) -> CricketDataRepository:
    if repository is not None:
        return repository
    return get_match_repository()


def _dump_model(model: BaseModel) -> dict[str, Any]:
    return model.model_dump(mode="json")


def _missing_match(tool: str, match_id: str) -> dict[str, str]:
    return {
        "error": "Match not found.",
        "match_id": match_id,
        "tool": tool,
    }
