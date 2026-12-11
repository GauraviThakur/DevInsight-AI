
"""Tests for the application health API."""

from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from app.main import app
from app.api.routes import health


client = TestClient(app)


def test_health_returns_ok_when_database_is_connected(monkeypatch):
    """Return healthy status when database is reachable."""

    connection = MagicMock()
    connection.__enter__.return_value = connection

    monkeypatch.setattr(
        health.engine,
        "connect",
        lambda: connection,
    )

    monkeypatch.setattr(
        health,
        "GeminiService",
        lambda: MagicMock(is_configured=True),
    )

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "database": "connected",
        "gemini_configured": True,
    }


def test_health_returns_degraded_when_database_is_unavailable(monkeypatch):
    """Return degraded status when database connection fails."""

    def raise_connection_error():
        raise RuntimeError("Database connection failed.")

    monkeypatch.setattr(
        health.engine,
        "connect",
        raise_connection_error,
    )

    monkeypatch.setattr(
        health,
        "GeminiService",
        lambda: MagicMock(is_configured=False),
    )

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "degraded",
        "database": "unavailable",
        "gemini_configured": False,
    }


def test_health_returns_ok_when_gemini_is_not_configured(monkeypatch):
    """Return healthy status when database works but Gemini is unavailable."""

    connection = MagicMock()
    connection.__enter__.return_value = connection

    monkeypatch.setattr(
        health.engine,
        "connect",
        lambda: connection,
    )

    monkeypatch.setattr(
        health,
        "GeminiService",
        lambda: MagicMock(is_configured=False),
    )

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "database": "connected",
        "gemini_configured": False,
    }
