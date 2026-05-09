from __future__ import annotations

from threading import RLock
from uuid import uuid4

from wicketwise.agent.schemas import AnalysisState


class AnalysisStore:
    """Process-local analysis state store for the MVP demo."""

    def __init__(self) -> None:
        self._states: dict[str, AnalysisState] = {}
        self._lock = RLock()

    def create(self, *, match_id: str, losing_team: str) -> AnalysisState:
        state = AnalysisState(
            analysis_id=str(uuid4()),
            match_id=match_id,
            losing_team=losing_team,
            status="running",
        )
        self.save(state)
        return state

    def save(self, state: AnalysisState) -> None:
        with self._lock:
            self._states[state.analysis_id] = state.model_copy(deep=True)

    def get(self, analysis_id: str) -> AnalysisState | None:
        with self._lock:
            state = self._states.get(analysis_id)
            if state is None:
                return None
            return state.model_copy(deep=True)

    def clear(self) -> None:
        with self._lock:
            self._states.clear()


analysis_store = AnalysisStore()
