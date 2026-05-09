from __future__ import annotations

from datetime import date

from fastapi.testclient import TestClient

from wicketwise.data.repository import get_match_repository
from wicketwise.data.schemas import InningsProgressionRow, MatchLibraryRow, MatchSummary
from wicketwise.main import app


def test_app_imports_successfully():
    assert app.title == "WicketWise"


def test_root_returns_dashboard_html():
    client = TestClient(app)

    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "WicketWise" in response.text
    assert "prefab:initial-data" in response.text


class FakeRepository:
    def list_matches(self) -> list[MatchLibraryRow]:
        return [
            MatchLibraryRow(
                match_id="t20-001",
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
        ]

    def get_match_summary(self, match_id: str) -> MatchSummary | None:
        if match_id != "t20-001":
            return None
        return MatchSummary(
            match_id="t20-001",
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


def test_api_match_data_unknown_match_returns_404():
    app.dependency_overrides[get_match_repository] = lambda: FakeRepository()
    client = TestClient(app)

    try:
        response = client.get("/api/match-data/missing")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 404
    assert response.json() == {"detail": "Match not found."}
