from __future__ import annotations

from fastapi.testclient import TestClient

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
