
"""Tests for the code analysis API."""

from datetime import datetime, timezone
from types import SimpleNamespace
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


def test_analyze_snippet_rejects_whitespace_only_code():
    """Reject code containing only whitespace."""

    response = client.post(
        "/api/analyze",
        json={
            "code": "   \n\t  ",
            "filename": "empty.py",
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


def test_analyze_snippet_rejects_zero_project_id():
    """Reject a project ID of zero."""

    response = client.post(
        "/api/analyze",
        json={
            "code": "print('Hello')",
            "project_id": 0,
        },
    )

    assert response.status_code == 422


def test_analyze_snippet_rejects_negative_project_id():
    """Reject a negative project ID."""

    response = client.post(
        "/api/analyze",
        json={
            "code": "print('Hello')",
            "project_id": -5,
        },
    )

    assert response.status_code == 422


def test_analyze_snippet_returns_500_when_analysis_fails(monkeypatch, caplog):
    """Log analysis failures and return a safe HTTP 500 response."""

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

    with caplog.at_level("ERROR", logger=analysis.__name__):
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

    assert "Code analysis failed." in caplog.text

    assert any(
        record.exc_info is not None
        for record in caplog.records
        if record.name == analysis.__name__
    )


def test_list_analyses_returns_saved_records(monkeypatch):
    """Return previously saved analysis records."""

    mock_records = [
        SimpleNamespace(
            id=1,
            source_name="calculator.py",
            status="completed",
            created_at=datetime(
                2026, 12, 11, 10, 0, tzinfo=timezone.utc
            ),
        ),
        SimpleNamespace(
            id=2,
            source_name="employee.py",
            status="completed",
            created_at=datetime(
                2026, 12, 11, 11, 0, tzinfo=timezone.utc
            ),
        ),
    ]

    mock_db = MagicMock()
    mock_db.scalars.return_value.all.return_value = mock_records

    def override_get_db():
        yield mock_db

    monkeypatch.setitem(
        app.dependency_overrides,
        get_db,
        override_get_db,
    )

    response = client.get("/api/analyses")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 2

    assert data[0]["id"] == 1
    assert data[0]["source_name"] == "calculator.py"
    assert data[0]["status"] == "completed"
    assert isinstance(data[0]["created_at"], str)

    assert data[1]["id"] == 2
    assert data[1]["source_name"] == "employee.py"
    assert data[1]["status"] == "completed"
    assert isinstance(data[1]["created_at"], str)


def test_list_analyses_accepts_minimum_limit(monkeypatch):
    """Accept the minimum allowed analysis history limit of 1."""

    mock_db = MagicMock()
    mock_db.scalars.return_value.all.return_value = []

    def override_get_db():
        yield mock_db

    monkeypatch.setitem(
        app.dependency_overrides,
        get_db,
        override_get_db,
    )

    response = client.get("/api/analyses?limit=1")

    assert response.status_code == 200

    executed_query = mock_db.scalars.call_args[0][0]

    assert executed_query._limit_clause.value == 1


def test_list_analyses_accepts_maximum_limit(monkeypatch):
    """Accept the maximum allowed analysis history limit of 100."""

    mock_db = MagicMock()
    mock_db.scalars.return_value.all.return_value = []

    def override_get_db():
        yield mock_db

    monkeypatch.setitem(
        app.dependency_overrides,
        get_db,
        override_get_db,
    )

    response = client.get("/api/analyses?limit=100")

    assert response.status_code == 200

    executed_query = mock_db.scalars.call_args[0][0]

    assert executed_query._limit_clause.value == 100


def test_list_analyses_rejects_limit_above_maximum():
    """Reject an analysis history limit greater than 100."""

    response = client.get("/api/analyses?limit=101")

    assert response.status_code == 422


def test_list_analyses_rejects_limit_below_minimum():
    """Reject an analysis history limit below 1."""

    response = client.get("/api/analyses?limit=0")

    assert response.status_code == 422


def test_get_analysis_returns_saved_report(monkeypatch):
    """Return a previously saved analysis report by its ID."""

    mock_report = {
        "summary": "Found one potential issue.",
        "findings": [
            {
                "title": "Missing type hints",
                "severity": "low",
            }
        ],
        "suggested_code": "",
        "tests": [],
        "references": [],
        "limitations": [],
    }

    mock_record = SimpleNamespace(
        id=101,
        source_name="calculator.py",
        created_at=datetime(
            2026, 12, 11, 10, 0, tzinfo=timezone.utc
        ),
        report=mock_report,
    )

    mock_db = MagicMock()
    mock_db.get.return_value = mock_record

    def override_get_db():
        yield mock_db

    monkeypatch.setitem(
        app.dependency_overrides,
        get_db,
        override_get_db,
    )

    response = client.get("/api/analyses/101")

    assert response.status_code == 200

    data = response.json()

    assert data["analysis_id"] == 101
    assert data["source_name"] == "calculator.py"
    assert data["summary"] == "Found one potential issue."
    assert data["findings"] == mock_report["findings"]
    assert data["suggested_code"] == ""
    assert data["tests"] == []
    assert isinstance(data["created_at"], str)

    mock_db.get.assert_called_once()


def test_get_analysis_returns_404_when_not_found(monkeypatch):
    """Return HTTP 404 when the requested analysis does not exist."""

    mock_db = MagicMock()
    mock_db.get.return_value = None

    def override_get_db():
        yield mock_db

    monkeypatch.setitem(
        app.dependency_overrides,
        get_db,
        override_get_db,
    )

    response = client.get("/api/analyses/999")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Analysis not found."
    }

    mock_db.get.assert_called_once()

def test_analyze_snippet_returns_500_when_gemini_initialization_fails(
    monkeypatch,
    caplog,
):
    """Log Gemini initialization failures and return a safe HTTP 500."""

    def override_get_db():
        yield MagicMock()

    monkeypatch.setitem(
        app.dependency_overrides,
        get_db,
        override_get_db,
    )

    def raise_gemini_error():
        raise RuntimeError("Gemini initialization failed.")

    monkeypatch.setattr(
        analysis,
        "GeminiService",
        raise_gemini_error,
    )

    with caplog.at_level("ERROR", logger=analysis.__name__):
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

    assert "Code analysis failed." in caplog.text