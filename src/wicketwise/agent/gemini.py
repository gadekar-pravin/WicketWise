from __future__ import annotations

import logging
from collections.abc import Callable
from copy import deepcopy
from typing import Any, Literal, Protocol, TypeVar

from pydantic import BaseModel, ValidationError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from wicketwise.agent.loop import (
    _append_event,
    _append_log,
    _mark_verdict_evidence,
    _normalize_evidence,
)
from wicketwise.agent.prompts import (
    PHASE_ORDER,
    build_phase_prompt,
    build_repair_prompt,
    build_system_instruction,
)
from wicketwise.agent.schemas import (
    AnalysisPhase,
    AnalysisState,
    CounterfactualEstimate,
    FactorAttributionOutput,
    FinalVerdict,
    HypothesisJudgment,
    PivotMoment,
    PlanOutput,
    SelfCheckOutput,
)
from wicketwise.analysis.state import AnalysisStore
from wicketwise.config import Settings, get_settings
from wicketwise.tools import cricket
from wicketwise.tools.cricket import CricketDataRepository
from wicketwise.tools.declarations import TOOL_DECLARATIONS

_log = logging.getLogger(__name__)

MAX_GEMINI_TURNS = 40

_TOOL_PHASES: frozenset[AnalysisPhase] = frozenset({"evidence"})
_MAX_TOOL_ROUNDS = 10
MAX_JSON_REPAIRS = 2

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class GeminiClientProtocol(Protocol):
    models: Any


class EvidencePhaseOutput(BaseModel):
    phase: Literal["evidence"]
    reasoning_type: Literal["lookup"]
    summary: str


class JudgePhaseOutput(BaseModel):
    phase: Literal["judge"]
    reasoning_type: Literal["causal_analysis"]
    judgments: list[HypothesisJudgment]
    summary: str


class PivotPhaseOutput(BaseModel):
    phase: Literal["pivot"]
    reasoning_type: Literal["causal_analysis"]
    pivots: list[PivotMoment]
    summary: str


class CounterfactualPhaseOutput(BaseModel):
    phase: Literal["counterfactual"]
    reasoning_type: Literal["counterfactual"]
    counterfactuals: list[CounterfactualEstimate]
    summary: str


class GeminiAnalysisError(RuntimeError):
    """Raised when live Gemini analysis cannot complete safely."""


def run_gemini_analysis(
    analysis_id: str,
    repository: CricketDataRepository,
    store: AnalysisStore,
    *,
    settings: Settings | None = None,
    client: GeminiClientProtocol | None = None,
    max_turns: int = MAX_GEMINI_TURNS,
) -> None:
    """Run the live Gemini tool-using agent and persist the final state."""
    state = store.get(analysis_id)
    if state is None:
        return

    try:
        state.status = "running"
        _run_gemini_analysis_in_place(
            state,
            repository,
            settings=settings or get_settings(),
            client=client,
            max_turns=max_turns,
            store=store,
        )
        state.status = "complete"
    except Exception as exc:  # pragma: no cover - defensive boundary for background tasks
        state.status = "failed"
        state.error = str(exc)
        _append_event(
            state,
            phase="self_check",
            reasoning_type="fallback",
            event_type="fallback",
            summary=f"Gemini analysis failed: {exc}",
        )
    finally:
        store.save(state)


def run_gemini_analysis_sync(
    state: AnalysisState,
    repository: CricketDataRepository,
    *,
    settings: Settings | None = None,
    client: GeminiClientProtocol | None = None,
    max_turns: int = MAX_GEMINI_TURNS,
) -> AnalysisState:
    """Test-friendly synchronous runner that returns the completed state."""
    store = AnalysisStore()
    store.save(state.model_copy(update={"status": "running"}, deep=True))
    run_gemini_analysis(
        state.analysis_id,
        repository,
        store,
        settings=settings,
        client=client,
        max_turns=max_turns,
    )
    completed = store.get(state.analysis_id)
    if completed is None:  # pragma: no cover - impossible unless store is corrupted
        raise GeminiAnalysisError("Completed analysis state was not saved.")
    return completed


def _run_gemini_analysis_in_place(
    state: AnalysisState,
    repository: CricketDataRepository,
    *,
    settings: Settings,
    client: GeminiClientProtocol | None,
    max_turns: int,
    store: AnalysisStore | None = None,
) -> None:
    if client is None and not settings.gemini_api_key:
        raise GeminiAnalysisError("GEMINI_API_KEY is required when ANALYSIS_MODE=gemini.")

    client = client or _create_gemini_client(settings)
    context = _GeminiRunContext(
        client=client,
        model=settings.gemini_model,
        repository=repository,
        max_turns=max_turns,
        state=state,
        store=store,
    )

    for phase in PHASE_ORDER:
        _append_log(state, phase=phase, entry_type="phase_start", summary=f"Starting {phase}.")
        turns_before = context.turn_count
        output = context.request_phase_output(state, phase)  # type: ignore[arg-type]
        _apply_phase_output(state, phase, output, context.tool_results)  # type: ignore[arg-type]
        _append_log(
            state,
            phase=phase,
            entry_type="phase_complete",
            summary=f"Phase {phase} complete.",
            turn_number=context.turn_count,
        )
        if store:
            store.save(state)
        _log.info(
            "Phase %s completed in %d turn(s) (total: %d/%d)",
            phase,
            context.turn_count - turns_before,
            context.turn_count,
            context.max_turns,
        )


class _GeminiRunContext:
    def __init__(
        self,
        *,
        client: GeminiClientProtocol,
        model: str,
        repository: CricketDataRepository,
        max_turns: int,
        state: AnalysisState | None = None,
        store: AnalysisStore | None = None,
    ) -> None:
        self.client = client
        self.model = model
        self.repository = repository
        self.max_turns = max_turns
        self.turn_count = 0
        self.contents: list[Any] = []
        self.tool_results: dict[str, dict[str, Any]] = {}
        self._state = state
        self._store = store

    def _incremental_save(self) -> None:
        if self._store and self._state:
            self._store.save(self._state)

    def request_phase_output(self, state: AnalysisState, phase: AnalysisPhase) -> BaseModel:
        schema_type = _schema_for_phase(phase)
        prompt = build_phase_prompt(phase, state)
        self.contents.append(_user_content(prompt))
        _append_log(
            state,
            phase=phase,
            entry_type="llm_request",
            summary=f"Sending {phase} prompt to Gemini.",
            detail=prompt,
            turn_number=self.turn_count + 1,
        )

        tool_rounds = 0
        while True:
            needs_tools = phase in _TOOL_PHASES and tool_rounds < _MAX_TOOL_ROUNDS
            response = self._generate(
                self.contents, schema_type=schema_type, include_tools=needs_tools
            )
            function_calls = _extract_function_calls(response)
            if function_calls and needs_tools:
                tool_rounds += 1
                self.contents.append(_extract_model_content(response))
                self.contents.append(
                    _tool_response_content(
                        [self._execute_tool(state, phase, call) for call in function_calls]
                    )
                )
                self._incremental_save()
                continue

            text = _extract_text(response)
            _append_log(
                state,
                phase=phase,
                entry_type="llm_response",
                summary=f"Gemini responded for {phase}.",
                detail=text,
                turn_number=self.turn_count,
            )
            self._incremental_save()
            parsed = self._parse_with_repair(state, phase, text, schema_type)
            self.contents.append(_model_text_content(parsed.model_dump_json()))
            return parsed

    def _execute_tool(
        self,
        state: AnalysisState,
        phase: AnalysisPhase,
        function_call: Any,
    ) -> tuple[str, dict[str, Any]]:
        tool_name = str(getattr(function_call, "name", ""))
        args = dict(getattr(function_call, "args", {}) or {})
        _append_event(
            state,
            phase=phase,
            reasoning_type="lookup",
            event_type="tool_request",
            summary=f"Gemini requested {tool_name}.",
            tool_name=tool_name,
        )
        _append_log(
            state,
            phase=phase,
            entry_type="tool_call",
            summary=f"Gemini called {tool_name}.",
            tool_name=tool_name,
            tool_args=args,
            turn_number=self.turn_count,
        )

        result = _call_cricket_tool(tool_name, args, self.repository)
        self.tool_results[tool_name] = result
        if "error" in result:
            _append_event(
                state,
                phase=phase,
                reasoning_type="fallback",
                event_type="fallback",
                summary=f"{tool_name} returned unavailable data: {result['error']}",
                tool_name=tool_name,
            )
            _append_log(
                state,
                phase=phase,
                entry_type="error",
                summary=f"{tool_name} error: {result['error']}",
                tool_name=tool_name,
            )
        else:
            row_count = len(result.get("rows", []))
            if "summary" in result:
                row_count = 1
            _append_event(
                state,
                phase=phase,
                reasoning_type="lookup",
                event_type="tool_result",
                summary=f"{tool_name} returned {row_count} row(s).",
                tool_name=tool_name,
            )
            _append_log(
                state,
                phase=phase,
                entry_type="tool_result",
                summary=f"{tool_name} returned {row_count} row(s).",
                tool_name=tool_name,
                turn_number=self.turn_count,
            )
        return tool_name, result

    def _parse_with_repair(
        self,
        state: AnalysisState,
        phase: AnalysisPhase,
        text: str,
        schema_type: type[SchemaT],
    ) -> SchemaT:
        current_text = text
        last_error = ""
        for attempt in range(MAX_JSON_REPAIRS + 1):
            try:
                return schema_type.model_validate_json(_extract_json(current_text))
            except (ValidationError, ValueError) as exc:
                last_error = str(exc)
                if attempt >= MAX_JSON_REPAIRS:
                    raise GeminiAnalysisError(
                        f"Gemini returned invalid JSON for phase {phase}: {last_error}"
                    ) from exc
                _append_event(
                    state,
                    phase=phase,
                    reasoning_type="fallback",
                    event_type="fallback",
                    summary=f"JSON repair requested for {phase} output.",
                )
                repair_response = self._generate(
                    [_user_content(build_repair_prompt(phase, current_text, last_error))],
                    schema_type=schema_type,
                    include_tools=False,
                )
                current_text = _extract_text(repair_response)
        raise GeminiAnalysisError(f"Gemini JSON repair failed for phase {phase}.")

    def _generate(
        self,
        contents: list[Any],
        *,
        schema_type: type[BaseModel],
        include_tools: bool,
    ) -> Any:
        self.turn_count += 1
        if self.turn_count > self.max_turns:
            raise GeminiAnalysisError("Gemini analysis exceeded the max turn limit.")
        return _generate_content(
            self.client,
            model=self.model,
            contents=contents,
            config=_generate_config(schema_type=schema_type, include_tools=include_tools),
        )


@retry(
    retry=retry_if_exception_type((TimeoutError, ConnectionError)),
    wait=wait_exponential(multiplier=0.2, min=0.2, max=2),
    stop=stop_after_attempt(3),
    reraise=True,
)
def _generate_content(
    client: GeminiClientProtocol,
    *,
    model: str,
    contents: list[Any],
    config: Any,
) -> Any:
    return client.models.generate_content(model=model, contents=contents, config=config)


def _create_gemini_client(settings: Settings) -> GeminiClientProtocol:
    from google import genai

    return genai.Client(api_key=settings.gemini_api_key)


def _generate_config(*, schema_type: type[BaseModel], include_tools: bool) -> Any:
    from google.genai import types

    tool_kwargs: dict[str, Any] = {}
    if include_tools:
        declarations = [
            types.FunctionDeclaration(**_declaration_for_gemini(declaration))
            for declaration in TOOL_DECLARATIONS
        ]
        tool_kwargs = {
            "tools": [types.Tool(function_declarations=declarations)],
            "automatic_function_calling": types.AutomaticFunctionCallingConfig(disable=True),
        }
    return types.GenerateContentConfig(
        system_instruction=build_system_instruction(),
        temperature=0,
        **tool_kwargs,
        response_mime_type="application/json",
        response_schema=schema_type.model_json_schema(),
    )


def _declaration_for_gemini(declaration: dict[str, object]) -> dict[str, object]:
    sdk_declaration = deepcopy(declaration)
    properties = (
        sdk_declaration.get("parameters", {}).get("properties", {})  # type: ignore[union-attr]
    )
    for schema in properties.values():
        if schema.get("type") == "integer":  # type: ignore[union-attr]
            schema.pop("enum", None)  # type: ignore[union-attr]
    return sdk_declaration


def _user_content(text: str) -> Any:
    from google.genai import types

    return types.Content(role="user", parts=[types.Part.from_text(text=text)])


def _model_text_content(text: str) -> Any:
    from google.genai import types

    return types.Content(role="model", parts=[types.Part.from_text(text=text)])


def _tool_response_content(results: list[tuple[str, dict[str, Any]]]) -> Any:
    from google.genai import types

    return types.Content(
        role="user",
        parts=[
            types.Part.from_function_response(name=name, response={"result": result})
            for name, result in results
        ],
    )


def _extract_model_content(response: Any) -> Any:
    """Return the model's original Content, preserving thought_signature fields."""
    for candidate in getattr(response, "candidates", []) or []:
        content = getattr(candidate, "content", None)
        if content is not None:
            return content
    # Fallback: reconstruct (should not happen for function-call responses).
    from google.genai import types

    return types.Content(role="model", parts=[])


def _extract_function_calls(response: Any) -> list[Any]:
    function_calls = getattr(response, "function_calls", None)
    if function_calls:
        return list(function_calls)
    calls = []
    for candidate in getattr(response, "candidates", []) or []:
        content = getattr(candidate, "content", None)
        for part in getattr(content, "parts", []) or []:
            call = getattr(part, "function_call", None)
            if call is not None:
                calls.append(call)
    return calls


def _extract_text(response: Any) -> str:
    text = getattr(response, "text", None)
    if text:
        return str(text)
    for candidate in getattr(response, "candidates", []) or []:
        content = getattr(candidate, "content", None)
        parts = getattr(content, "parts", []) or []
        joined = "".join(str(getattr(part, "text", "") or "") for part in parts)
        if joined:
            return joined
    raise GeminiAnalysisError("Gemini response did not include text or function calls.")


def _extract_json(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = stripped.strip("`").strip()
        if stripped.startswith("json"):
            stripped = stripped[4:].strip()
    if stripped.startswith("{") and stripped.endswith("}"):
        return stripped
    start = stripped.find("{")
    end = stripped.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("No JSON object found in Gemini response.")
    return stripped[start : end + 1]


def _call_cricket_tool(
    tool_name: str,
    args: dict[str, Any],
    repository: CricketDataRepository,
) -> dict[str, Any]:
    tool_map: dict[str, Callable[..., dict[str, Any]]] = {
        "get_match_summary": cricket.get_match_summary,
        "get_innings_progression": cricket.get_innings_progression,
        "get_phase_performance": cricket.get_phase_performance,
        "get_partnerships": cricket.get_partnerships,
        "get_bowling_matchups": cricket.get_bowling_matchups,
        "get_extras_summary": cricket.get_extras_summary,
        "get_pivot_candidates": cricket.get_pivot_candidates,
    }
    tool = tool_map.get(tool_name)
    if tool is None:
        return {
            "error": f"Unknown tool: {tool_name}",
            "match_id": args.get("match_id", ""),
            "tool": tool_name,
        }
    try:
        return tool(**args, repository=repository)
    except TypeError as exc:
        return {
            "error": f"Invalid arguments for {tool_name}: {exc}",
            "match_id": str(args.get("match_id", "")),
            "tool": tool_name,
        }


def _apply_phase_output(
    state: AnalysisState,
    phase: AnalysisPhase,
    output: BaseModel,
    tool_results: dict[str, dict[str, Any]],
) -> None:
    if phase == "plan":
        _append_event(
            state,
            phase="plan",
            reasoning_type="planning",
            event_type="model_output",
            summary=getattr(output, "summary", "Gemini completed the analysis plan."),
        )
        return

    if phase == "evidence":
        _append_event(
            state,
            phase="evidence",
            reasoning_type="lookup",
            event_type="model_output",
            summary=getattr(output, "summary", "Gemini reviewed tool evidence."),
        )
        state.evidence_ledger.extend(
            _normalize_evidence(state, _normalization_inputs(tool_results), state.losing_team)
        )
        return

    if phase == "judge":
        assert isinstance(output, JudgePhaseOutput)
        state.hypotheses.extend(output.judgments)
        for judgment in output.judgments:
            _append_event(
                state,
                phase="judge",
                reasoning_type="causal_analysis",
                event_type="model_output",
                summary=f"{judgment.hypothesis}: {judgment.status} at {judgment.confidence:.0%}.",
                evidence_id=judgment.evidence_ids[0] if judgment.evidence_ids else None,
            )
        return

    if phase == "pivot":
        assert isinstance(output, PivotPhaseOutput)
        state.pivot_moments.extend(output.pivots)
        for pivot in output.pivots:
            _append_event(
                state,
                phase="pivot",
                reasoning_type="causal_analysis",
                event_type="model_output",
                summary=f"Reviewed pivot at {pivot.over_or_ball}: {pivot.event}",
                evidence_id=pivot.evidence_ids[0] if pivot.evidence_ids else None,
            )
        return

    if phase == "counterfactual":
        assert isinstance(output, CounterfactualPhaseOutput)
        state.counterfactuals.extend(output.counterfactuals)
        for counterfactual in output.counterfactuals:
            _append_event(
                state,
                phase="counterfactual",
                reasoning_type="counterfactual",
                event_type="model_output",
                summary=counterfactual.scenario,
                evidence_id=(
                    counterfactual.evidence_ids[0] if counterfactual.evidence_ids else None
                ),
            )
        return

    if phase == "attribution":
        assert isinstance(output, FactorAttributionOutput)
        state.factor_attribution = output
        _append_event(
            state,
            phase="attribution",
            reasoning_type="arithmetic",
            event_type="model_output",
            summary="Gemini assigned supported factors to a 100% attribution total.",
        )
        return

    if phase == "verdict":
        assert isinstance(output, FinalVerdict)
        state.final_verdict = output
        _mark_verdict_evidence(state)
        _append_event(
            state,
            phase="verdict",
            reasoning_type="synthesis",
            event_type="model_output",
            summary=output.headline,
            evidence_id=output.evidence_ids[0],
        )
        return

    if phase == "self_check":
        assert isinstance(output, SelfCheckOutput)
        state.self_check = output
        _append_event(
            state,
            phase="self_check",
            reasoning_type="verification",
            event_type="model_output",
            summary="Gemini completed the self-check.",
        )


def _normalization_inputs(tool_results: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {
        "phase": tool_results.get("get_phase_performance", _empty_result("get_phase_performance")),
        "partnerships": tool_results.get("get_partnerships", _empty_result("get_partnerships")),
        "matchups": tool_results.get(
            "get_bowling_matchups",
            _empty_result("get_bowling_matchups"),
        ),
        "extras": tool_results.get("get_extras_summary", _empty_result("get_extras_summary")),
        "pivots": tool_results.get("get_pivot_candidates", _empty_result("get_pivot_candidates")),
    }


def _empty_result(tool_name: str) -> dict[str, Any]:
    return {"tool": tool_name, "available": False, "rows": []}


def _schema_for_phase(phase: AnalysisPhase) -> type[BaseModel]:
    return {
        "plan": PlanOutput,
        "evidence": EvidencePhaseOutput,
        "judge": JudgePhaseOutput,
        "pivot": PivotPhaseOutput,
        "counterfactual": CounterfactualPhaseOutput,
        "attribution": FactorAttributionOutput,
        "verdict": FinalVerdict,
        "self_check": SelfCheckOutput,
    }[phase]
