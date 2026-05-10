from __future__ import annotations

from datetime import date
from typing import Any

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


class PhasePerformanceRow(BaseModel):
    """Phase-level batting performance for one innings."""

    model_config = ConfigDict(extra="ignore")

    match_id: str
    innings_number: int
    phase: str
    overs: str
    runs: int
    wickets: int
    run_rate: float
    boundaries: int
    sixes: int
    dot_ball_pct: float


class PartnershipRow(BaseModel):
    """Batting partnership record for one wicket."""

    model_config = ConfigDict(extra="ignore")

    match_id: str
    innings_number: int
    wicket_number: int
    batter_1: str
    batter_2: str
    runs: int
    balls: int
    run_rate: float
    contribution_pct: float


class BowlingMatchupRow(BaseModel):
    """Bowler-vs-batter aggregate record."""

    model_config = ConfigDict(extra="ignore")

    match_id: str
    innings_number: int
    bowler: str
    batter: str
    balls: int
    runs_conceded: int
    wickets: int
    dot_balls: int
    economy: float


class ExtrasSummaryRow(BaseModel):
    """Extras breakdown for one innings."""

    model_config = ConfigDict(extra="ignore")

    match_id: str
    innings_number: int
    total_extras: int
    wides: int
    no_balls: int
    byes: int
    leg_byes: int
    penalty: int


class PivotCandidateRow(BaseModel):
    """Precomputed match pivot candidate."""

    model_config = ConfigDict(extra="allow")

    match_id: str
    pivot_id: str
    over_or_ball: str
    innings_number: int
    actual_event: str
    state_before: str
    state_after: str
    match_control_swing: float
    pivot_severity: float
    score_pressure_change: str

    @field_validator("over_or_ball", mode="before")
    @classmethod
    def _coerce_over_or_ball(cls, value: object) -> str:
        """BigQuery may return numeric-looking strings like '18.1' as floats."""
        if isinstance(value, (int, float)):
            return str(value)
        return value  # type: ignore[return-value]

    why_it_mattered: str
    evidence_indicators: list[str] = Field(default_factory=list)

    @field_validator("evidence_indicators", mode="before")
    @classmethod
    def _coerce_evidence_indicators(cls, value: object) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            return [value]
        return list(value)  # type: ignore[arg-type]


class MatchDataResponse(BaseModel):
    """Combined payload returned when a dashboard match is selected."""

    summary: MatchSummary
    progression: list[InningsProgressionRow]
    progression_chart: list[dict[str, Any]] = Field(default_factory=list)
    evidence_preview: dict[str, Any] | None = None
