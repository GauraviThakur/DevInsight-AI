
"""Tests for the code analysis API."""

from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from app.main import app
from app.db.session import get_db
from app.api.routes import analysis


client = TestClient(app)


def test_analyze_snippet_returns_analysis_report(monkeypatch):
    """Return the analysis ID and report when analysis succeeds."""

    def override_get_db():
        yield MagicMock()

    monkeypatch.setitem(
        app.dependency_overrides,
        get_db,
        override_get_db,
    )

    mock_record = MagicMock()
    mock_record.id = 101

    mock_report = {
        "summary": "The code looks good.",
        "findings": [],
        "suggested_code": "",
        "tests": [],
        "references": [],
        "limitations": [],
    }

    monkeypatch.setattr(
        analysis,
        "GeminiService",
        lambda: MagicMock(),
    )

    monkeypatch.setattr(
        analysis,
        "run_analysis",
        lambda *args, **kwargs: (mock_record, mock_report),
    )

    response = client.post(
        "/api/analyze",
        json={
            "code": "def add(a, b):\n    return a + b",
            "filename": "calculator.py",
            "focus": "code quality",
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "analysis_id": 101,
        **mock_report,
    }


def test_analyze_snippet_rejects_empty_code():
    """Reject a request containing an empty code string."""

    response = client.post(
        "/api/analyze",
        json={
            "code": "",
            "filename": "calculator.py",
        },
    )

    assert response.status_code == 422


def test_analyze_snippet_rejects_code_exceeding_maximum_length():
    """Reject code containing more than 50,000 characters."""

    response = client.post(
        "/api/analyze",
        json={
            "code": "a" * 50001,
            "filename": "large_file.py",
        },
    )

    assert response.status_code == 422


def test_analyze_snippet_returns_500_when_analysis_fails(monkeypatch):
    """Return HTTP 500 when the analysis service raises an exception."""

    def override_get_db():
        yield MagicMock()

    monkeypatch.setitem(
        app.dependency_overrides,
        get_db,
        override_get_db,
    )

    monkeypatch.setattr(
        analysis,
        "GeminiService",
        lambda: MagicMock(),
    )

    def raise_analysis_error(*args, **kwargs):
        raise RuntimeError("Analysis service unavailable.")

    monkeypatch.setattr(
        analysis,
        "run_analysis",
        raise_analysis_error,
    )

    response = client.post(
        "/api/analyze",
        json={
            "code": "print('Hello World')",
            "filename": "example.py",
        },
    )

    assert response.status_code == 500
    assert response.json() == {
        "detail": "Analysis failed: RuntimeError"
    }
