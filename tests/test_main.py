from __future__ import annotations

import json
from datetime import date

from fastapi.testclient import TestClient

from wicketwise.agent.loop import run_mock_analysis
from wicketwise.analysis.state import analysis_store
from wicketwise.data.repository import get_match_repository
from wicketwise.data.schemas import (
    BowlingMatchupRow,
    ExtrasSummaryRow,
    InningsProgressionRow,
    MatchLibraryRow,
    MatchSummary,
    PartnershipRow,
    PhasePerformanceRow,
    PivotCandidateRow,
)
from wicketwise.main import app, get_analysis_runner


def test_app_imports_successfully():
    assert app.title == "WicketWise"


def test_root_returns_dashboard_html():
    app.dependency_overrides[get_match_repository] = FakeRepository
    try:
        client = TestClient(app)

        response = client.get("/")

        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/html")
        assert "WicketWise" in response.text
        assert "prefab:initial-data" in response.text
    finally:
        app.dependency_overrides.pop(get_match_repository, None)


class FakeRepository:
    def list_matches(self) -> list[MatchLibraryRow]:
        return [
            MatchLibraryRow(
                match_id=match_id,
                team_1="India",
                team_2="Australia",
                date=date(2024, 6, 24),
                venue="St Lucia",
                match_type="T20I",
                winner="India",
                loser="Australia",
                winning_margin="24 runs",
                toss_winner="Australia",
                toss_decision="field",
                player_of_match="Rohit Sharma",
                storyline_tags=["powerplay"],
                description="India defended after a fast start.",
            )
            for match_id in ["t20-001", "t20-002", "t20-003"]
        ]

    def get_match_summary(self, match_id: str) -> MatchSummary | None:
        if match_id == "missing":
            return None
        return MatchSummary(
            match_id=match_id,
            team_1="India",
            team_2="Australia",
            winner="India",
            loser="Australia",
            winning_margin="24 runs",
            innings_1_total="205/5 (20 overs)",
            innings_2_total="181/7 (20 overs)",
            venue="St Lucia",
            date=date(2024, 6, 24),
            toss="Australia chose to field",
            player_of_match="Rohit Sharma",
        )

    def get_match_progression(self, match_id: str) -> list[InningsProgressionRow]:
        return [
            InningsProgressionRow(
                match_id=match_id,
                innings_number=1,
                over=1,
                runs=12,
                cumulative=12,
                wickets=0,
                run_rate=12.0,
            ),
            InningsProgressionRow(
                match_id=match_id,
                innings_number=2,
                over=1,
                runs=8,
                cumulative=8,
                wickets=1,
                run_rate=8.0,
            ),
        ]

    def get_phase_performance(
        self,
        match_id: str,
        innings_number: int,
    ) -> list[PhasePerformanceRow]:
        return [
            PhasePerformanceRow(
                match_id=match_id,
                innings_number=innings_number,
                phase="powerplay",
                overs="1-6",
                runs=36,
                wickets=2,
                run_rate=6.0,
                boundaries=4,
                sixes=1,
                dot_ball_pct=38.9,
            )
        ]

    def get_partnerships(self, match_id: str, innings_number: int) -> list[PartnershipRow]:
        return [
            PartnershipRow(
                match_id=match_id,
                innings_number=innings_number,
                wicket_number=1,
                batter_1="David Warner",
                batter_2="Travis Head",
                runs=4,
                balls=3,
                run_rate=8.0,
                contribution_pct=2.2,
            )
        ]

    def get_bowling_matchups(
        self,
        match_id: str,
        innings_number: int,
    ) -> list[BowlingMatchupRow]:
        return [
            BowlingMatchupRow(
                match_id=match_id,
                innings_number=innings_number,
                bowler="Jasprit Bumrah",
                batter="David Warner",
                balls=6,
                runs_conceded=2,
                wickets=1,
                dot_balls=4,
                economy=2.0,
            )
        ]

    def get_extras_summary(self, match_id: str, innings_number: int) -> list[ExtrasSummaryRow]:
        return [
            ExtrasSummaryRow(
                match_id=match_id,
                innings_number=innings_number,
                total_extras=5,
                wides=2,
                no_balls=1,
                byes=1,
                leg_byes=1,
                penalty=0,
            )
        ]

    def get_pivot_candidates(self, match_id: str) -> list[PivotCandidateRow]:
        return [
            PivotCandidateRow(
                match_id=match_id,
                pivot_id="PV-001",
                over_or_ball="1.1",
                innings_number=2,
                actual_event="David Warner dismissed in the first over.",
                state_before="AUS 0/0, chasing 206",
                state_after="AUS 4/1",
                match_control_swing=-15.0,
                pivot_severity=0.6,
                score_pressure_change="Required rate pressure rose immediately.",
                why_it_mattered="The early wicket exposed the middle order.",
                evidence_indicators=["first-over wicket"],
            )
        ]


def test_api_matches_returns_curated_rows():
    app.dependency_overrides[get_match_repository] = lambda: FakeRepository()
    client = TestClient(app)

    try:
        response = client.get("/api/matches")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()[0]["match_id"] == "t20-001"
    assert response.json()[0]["date"] == "2024-06-24"


def test_api_match_data_returns_summary_and_progression():
    app.dependency_overrides[get_match_repository] = lambda: FakeRepository()
    client = TestClient(app)

    try:
        response = client.get("/api/match-data/t20-001")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    payload = response.json()
    assert payload["summary"]["winner"] == "India"
    assert payload["progression"][0]["cumulative"] == 12
    assert payload["progression_chart"] == [{"over": 1, "innings_1": 12, "innings_2": 8}]
    assert payload["evidence_preview"]["match_id"] == "t20-001"
    assert payload["evidence_preview"]["innings"][0]["phase_performance"]["available"] is True
    assert payload["evidence_preview"]["pivot_candidates"]["rows"][0]["pivot_id"] == "PV-001"


def test_api_match_data_unknown_match_returns_404():
    app.dependency_overrides[get_match_repository] = lambda: FakeRepository()
    client = TestClient(app)

    try:
        response = client.get("/api/match-data/missing")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 404
    assert response.json() == {"detail": "Match not found."}


def test_api_analyze_starts_mock_analysis():
    analysis_store.clear()
    app.dependency_overrides[get_match_repository] = lambda: FakeRepository()
    app.dependency_overrides[get_analysis_runner] = lambda: run_mock_analysis
    client = TestClient(app)

    try:
        response = client.post("/api/analyze", json={"match_id": "t20-001"})
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    payload = response.json()
    assert payload["analysis_id"]
    assert payload["status"] == "running"


def test_api_analyze_unknown_match_returns_404():
    analysis_store.clear()
    app.dependency_overrides[get_match_repository] = lambda: FakeRepository()
    client = TestClient(app)

    try:
        response = client.post("/api/analyze", json={"match_id": "missing"})
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 404
    assert response.json() == {"detail": "Match not found."}


def test_api_status_unknown_analysis_returns_404():
    analysis_store.clear()
    client = TestClient(app)

    response = client.get("/api/status/missing")

    assert response.status_code == 404
    assert response.json() == {"detail": "Analysis not found."}


def test_api_status_returns_completed_slot_payloads():
    analysis_store.clear()
    app.dependency_overrides[get_match_repository] = lambda: FakeRepository()
    app.dependency_overrides[get_analysis_runner] = lambda: run_mock_analysis
    client = TestClient(app)

    try:
        start_response = client.post("/api/analyze", json={"match_id": "t20-001"})
        analysis_id = start_response.json()["analysis_id"]
        status_response = client.get(f"/api/status/{analysis_id}")
    finally:
        app.dependency_overrides.clear()
        analysis_store.clear()

    assert status_response.status_code == 200
    payload = status_response.json()
    assert payload["status"] == "complete"
    assert payload["trace_slot"]["type"] == "Column"
    assert payload["evidence_slot"]["type"] == "Column"
    assert payload["hypotheses_slot"]["type"] == "Column"
    assert payload["verdict_slot"]["type"] == "Column"
    assert payload["interaction_log_slot"]["type"] == "Column"
    rendered = json.dumps(payload)
    assert "Claim" in rendered
    assert "Evidence:" in rendered
    assert "Verification" in rendered


def test_api_status_returns_failed_slot_payloads():
    analysis_store.clear()
    state = analysis_store.create(match_id="t20-001", losing_team="Australia")
    state.status = "failed"
    state.error = "Synthetic analysis failure."
    analysis_store.save(state)
    client = TestClient(app)

    try:
        response = client.get(f"/api/status/{state.analysis_id}")
    finally:
        analysis_store.clear()

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "failed"
    assert payload["error"] == "Synthetic analysis failure."
    assert "Synthetic analysis failure." in json.dumps(payload["trace_slot"])


def test_api_mock_end_to_end_handles_three_curated_matches():
    analysis_store.clear()
    app.dependency_overrides[get_match_repository] = lambda: FakeRepository()
    app.dependency_overrides[get_analysis_runner] = lambda: run_mock_analysis
    client = TestClient(app)

    try:
        for match_id in ["t20-001", "t20-002", "t20-003"]:
            start_response = client.post("/api/analyze", json={"match_id": match_id})
            assert start_response.status_code == 200

            analysis_id = start_response.json()["analysis_id"]
            status_response = client.get(f"/api/status/{analysis_id}")

            assert status_response.status_code == 200
            payload = status_response.json()
            assert payload["status"] == "complete"
            assert payload["verdict_slot"]["type"] == "Column"
            assert payload["self_check_slot"]["type"] == "Column"
    finally:
        app.dependency_overrides.clear()
        analysis_store.clear()


def test_api_analyze_uses_injected_live_runner():
    analysis_store.clear()
    app.dependency_overrides[get_match_repository] = lambda: FakeRepository()

    def fake_live_runner(analysis_id, repository, store):
        state = store.get(analysis_id)
        assert state is not None
        assert repository.get_match_summary(state.match_id) is not None
        state.status = "complete"
        store.save(state)

    app.dependency_overrides[get_analysis_runner] = lambda: fake_live_runner
    client = TestClient(app)

    try:
        start_response = client.post("/api/analyze", json={"match_id": "t20-001"})
        analysis_id = start_response.json()["analysis_id"]
        status_response = client.get(f"/api/status/{analysis_id}")
    finally:
        app.dependency_overrides.clear()
        analysis_store.clear()

    assert start_response.status_code == 200
    assert status_response.json()["status"] == "complete"
