"""Smoke tests for the application scaffold.

These verify the foundation is wired correctly: the app builds, the health
route responds, and the response conforms to the declared contract. They do not
test business logic (there is none yet).
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.config.constants import API_V1_PREFIX
from app.main import create_app

client = TestClient(create_app())


def test_health_returns_ok() -> None:
    response = client.get(f"{API_V1_PREFIX}/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    # No API key is configured in the test environment → mock mode is active.
    assert body["mock_mode"] is True
    assert "version" in body


def test_openapi_schema_is_available() -> None:
    """Swagger's underlying schema must be served (proves docs work)."""
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert response.json()["info"]["title"]
