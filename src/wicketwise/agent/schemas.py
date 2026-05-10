from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

LogEntryType = Literal[
    "phase_start",
    "llm_request",
    "llm_response",
    "tool_call",
    "tool_result",
    "phase_complete",
    "error",
]

AnalysisStatus = Literal["idle", "running", "complete", "failed"]
AnalysisPhase = Literal[
    "plan",
    "evidence",
    "judge",
    "pivot",
    "counterfactual",
    "attribution",
    "verdict",
    "self_check",
]
ReasoningType = Literal[
    "planning",
    "lookup",
    "comparison",
    "causal_analysis",
    "counterfactual",
    "arithmetic",
    "synthesis",
    "verification",
    "fallback",
]
EventType = Literal["tool_request", "tool_result", "model_output", "fallback"]
EvidenceConfidence = Literal["high", "medium", "low"]
HypothesisStatus = Literal["supported", "partially_supported", "refuted", "unknown"]


class AgentEvent(BaseModel):
    """Safe trace event for the dashboard investigation timeline."""

    sequence: int
    phase: AnalysisPhase
    reasoning_type: ReasoningType
    event_type: EventType
    summary: str
    evidence_id: str | None = None
    tool_name: str | None = None


class LogEntry(BaseModel):
    """Verbose interaction log entry for real-time LLM debugging."""

    sequence: int
    timestamp: str  # ISO 8601
    phase: AnalysisPhase
    entry_type: LogEntryType
    summary: str
    detail: str | None = None
    tool_name: str | None = None
    tool_args: dict[str, Any] | None = None
    turn_number: int | None = None


class EvidenceObject(BaseModel):
    """Normalized evidence row derived from a successful tool result."""

    evidence_id: str
    source_tool: str
    claim: str
    data_summary: str
    confidence: EvidenceConfidence
    hypothesis: str
    used_in_verdict: bool = False


class PlanOutput(BaseModel):
    phase: Literal["plan"]
    reasoning_type: Literal["planning"]
    hypotheses: list[str]
    investigation_order: list[str]
    planned_tools: list[str]
    summary: str


class HypothesisJudgment(BaseModel):
    phase: Literal["judge"] = "judge"
    reasoning_type: Literal["causal_analysis"] = "causal_analysis"
    hypothesis: str
    status: HypothesisStatus
    confidence: float = Field(ge=0.0, le=1.0)
    evidence_ids: list[str] = Field(default_factory=list)
    explanation: str


class PivotMoment(BaseModel):
    phase: Literal["pivot"] = "pivot"
    reasoning_type: Literal["causal_analysis"] = "causal_analysis"
    event: str
    innings_number: int
    over_or_ball: str
    metric_name: str
    metric_value: float | str
    explanation: str
    evidence_ids: list[str] = Field(default_factory=list)


class CounterfactualEstimate(BaseModel):
    phase: Literal["counterfactual"] = "counterfactual"
    reasoning_type: Literal["counterfactual"] = "counterfactual"
    scenario: str
    estimate: str
    caveat: str = "Estimate only, based on available curated evidence."
    evidence_ids: list[str] = Field(default_factory=list)


class AttributionFactor(BaseModel):
    name: str
    percentage: int = Field(ge=0, le=100)
    evidence_ids: list[str]


class FactorAttributionOutput(BaseModel):
    phase: Literal["attribution"] = "attribution"
    reasoning_type: Literal["arithmetic"] = "arithmetic"
    factors: list[AttributionFactor]
    total_pct: int

    @model_validator(mode="after")
    def _validate_total(self) -> FactorAttributionOutput:
        if self.total_pct != sum(factor.percentage for factor in self.factors):
            raise ValueError("total_pct must equal the sum of factor percentages.")
        if self.total_pct != 100:
            raise ValueError("total_pct must equal 100.")
        return self


class FinalVerdict(BaseModel):
    phase: Literal["verdict"] = "verdict"
    reasoning_type: Literal["synthesis"] = "synthesis"
    headline: str
    short_verdict: str
    detailed_explanation: str
    main_cause: str
    secondary_causes: list[str] = Field(default_factory=list)
    pivot_summary: str
    confidence: EvidenceConfidence
    evidence_ids: list[str]

    @field_validator("evidence_ids")
    @classmethod
    def _require_evidence(cls, value: list[str]) -> list[str]:
        if not value:
            raise ValueError("Final verdict must cite evidence IDs.")
        return value


class SelfCheckItem(BaseModel):
    name: str
    status: Literal["pass", "warning", "fail"]
    detail: str


class SelfCheckOutput(BaseModel):
    phase: Literal["self_check"] = "self_check"
    reasoning_type: Literal["verification"] = "verification"
    checks: list[SelfCheckItem]
    all_passed: bool
    issues_found: list[str] = Field(default_factory=list)


class AnalysisState(BaseModel):
    """Framework-independent canonical analysis state."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    analysis_id: str
    match_id: str
    losing_team: str
    status: AnalysisStatus = "idle"
    error: str | None = None
    trace_events: list[AgentEvent] = Field(default_factory=list)
    evidence_ledger: list[EvidenceObject] = Field(default_factory=list)
    hypotheses: list[HypothesisJudgment] = Field(default_factory=list)
    pivot_moments: list[PivotMoment] = Field(default_factory=list)
    counterfactuals: list[CounterfactualEstimate] = Field(default_factory=list)
    factor_attribution: FactorAttributionOutput | None = None
    final_verdict: FinalVerdict | None = None
    self_check: SelfCheckOutput | None = None
    interaction_log: list[LogEntry] = Field(default_factory=list)

    def public_json(self) -> dict[str, Any]:
        return self.model_dump(mode="json")


class AnalyzeRequest(BaseModel):
    match_id: str


class AnalyzeResponse(BaseModel):
    analysis_id: str
    status: Literal["running"]


class AnalysisStatusResponse(BaseModel):
    status: AnalysisStatus
    error: str | None = None
    trace_slot: dict[str, Any] | None = None
    evidence_slot: dict[str, Any] | None = None
    hypotheses_slot: dict[str, Any] | None = None
    pivots_slot: dict[str, Any] | None = None
    counterfactuals_slot: dict[str, Any] | None = None
    attribution_slot: dict[str, Any] | None = None
    verdict_slot: dict[str, Any] | None = None
    self_check_slot: dict[str, Any] | None = None
    interaction_log_slot: dict[str, Any] | None = None
