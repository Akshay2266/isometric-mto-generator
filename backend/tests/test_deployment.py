"""Tests for deployment-related configuration.

Verifies that the CORS policy is driven entirely by settings (so Render can
restrict it to the deployed frontend origin) and that the production startup
settings parse correctly.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app.config.constants import API_V1_PREFIX
from app.config.settings import Settings
from app.main import create_app

_FRONTEND_ORIGIN = "https://isometric-mto-frontend.onrender.com"


def _client_with(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> TestClient:
    # CORS middleware is configured at app-creation time from get_settings, so
    # patch the module reference before building the app.
    monkeypatch.setattr(main_module, "get_settings", lambda: settings)
    return TestClient(create_app())


def test_allowed_origin_receives_cors_header(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(CORS_ALLOW_ORIGINS=[_FRONTEND_ORIGIN])
    client = _client_with(monkeypatch, settings)
    response = client.options(
        f"{API_V1_PREFIX}/extract",
        headers={
            "Origin": _FRONTEND_ORIGIN,
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.headers.get("access-control-allow-origin") == _FRONTEND_ORIGIN


def test_disallowed_origin_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(CORS_ALLOW_ORIGINS=[_FRONTEND_ORIGIN])
    client = _client_with(monkeypatch, settings)
    response = client.options(
        f"{API_V1_PREFIX}/extract",
        headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_cors_origin_regex_is_applied_when_set(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(
        CORS_ALLOW_ORIGINS=[],
        CORS_ALLOW_ORIGIN_REGEX=r"https://.*\.onrender\.com",
    )
    client = _client_with(monkeypatch, settings)
    origin = "https://isometric-mto-frontend-pr-1.onrender.com"
    response = client.options(
        f"{API_V1_PREFIX}/extract",
        headers={"Origin": origin, "Access-Control-Request-Method": "POST"},
    )
    assert response.headers.get("access-control-allow-origin") == origin


def test_production_settings_parse_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("CORS_ALLOW_ORIGINS", f'["{_FRONTEND_ORIGIN}"]')
    monkeypatch.setenv("FORCE_MOCK", "true")
    settings = Settings()
    assert settings.environment == "production"
    assert settings.cors_allow_origins == [_FRONTEND_ORIGIN]
    assert settings.is_mock_mode is True  # no key configured → safe mock mode
