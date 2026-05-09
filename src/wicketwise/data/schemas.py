from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator


class MatchLibraryRow(BaseModel):
    """Curated match metadata shown in the selector."""

    model_config = ConfigDict(extra="ignore")

    match_id: str
    team_1: str
    team_2: str
    date: date
    venue: str
    match_type: str
    winner: str
    loser: str
    winning_margin: str
    toss_winner: str
    toss_decision: str
    player_of_match: str | None = None
    storyline_tags: list[str] = Field(default_factory=list)
    description: str

    @field_validator("storyline_tags", mode="before")
    @classmethod
    def _coerce_storyline_tags(cls, value: object) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            return [value]
        return list(value)  # type: ignore[arg-type]


class MatchSummary(BaseModel):
    """Top-level match context used by routes, tools, and dashboard display."""

    model_config = ConfigDict(extra="ignore")

    match_id: str
    team_1: str
    team_2: str
    winner: str
    loser: str
    winning_margin: str
    innings_1_total: str
    innings_2_total: str
    venue: str
    date: date
    toss: str
    player_of_match: str | None = None


class InningsProgressionRow(BaseModel):
    """Over-by-over score progression for a match innings."""

    model_config = ConfigDict(extra="ignore")

    match_id: str
    innings_number: int
    over: int
    runs: int
    cumulative: int
    wickets: int
    run_rate: float | None = None


class MatchDataResponse(BaseModel):
    """Combined payload returned when a dashboard match is selected."""

    summary: MatchSummary
    progression: list[InningsProgressionRow]
