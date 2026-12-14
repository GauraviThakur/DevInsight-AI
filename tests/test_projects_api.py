
"""Tests for the projects API."""

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.db.session import get_db
from app.api.routes import projects


client = TestClient(app)


def test_upload_project_rejects_non_zip_file(monkeypatch):
    """Reject uploaded files that do not have a ZIP extension."""

    mock_db = MagicMock()

    def override_get_db():
        yield mock_db

    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)

    response = client.post(
        "/api/projects/upload",
        files={"file": ("notes.txt", b"Not a ZIP file.", "text/plain")},
        data={"name": "Test Project"},
    )

    assert response.status_code == 400
    assert response.json() == {"detail": "Upload a .zip archive."}


def test_upload_project_rejects_invalid_zip_content(monkeypatch):
    """Reject files with a ZIP extension but invalid ZIP content."""

    mock_db = MagicMock()

    def override_get_db():
        yield mock_db

    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)

    response = client.post(
        "/api/projects/upload",
        files={
            "file": (
                "project.zip",
                b"This is not a valid ZIP archive.",
                "application/zip",
            )
        },
        data={"name": "Test Project"},
    )

    assert response.status_code == 400
    assert response.json() == {
        "detail": "The uploaded file is not a valid ZIP archive."
    }


def test_upload_project_returns_project_details(monkeypatch):
    """Return project details after successfully indexing a ZIP file."""

    mock_db = MagicMock()
    mock_db.scalar.return_value = 1

    mock_project = SimpleNamespace(id=101, name="Test Project")
    mock_gemini = MagicMock()

    def override_get_db():
        yield mock_db

    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)

    monkeypatch.setattr(projects, "GeminiService", lambda: mock_gemini)

    mock_indexer = MagicMock(return_value=mock_project)
    monkeypatch.setattr(projects, "index_zip_project", mock_indexer)

    response = client.post(
        "/api/projects/upload",
        files={
            "file": (
                "project.zip",
                b"Mock ZIP archive content",
                "application/zip",
            )
        },
        data={"name": "Test Project"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "project_id": 101,
        "name": "Test Project",
        "indexed_files": True,
    }

    mock_indexer.assert_called_once()
    mock_db.scalar.assert_called_once()


def test_upload_project_returns_400_when_indexing_fails(monkeypatch):
    """Return HTTP 400 when repository indexing raises ValueError."""

    mock_db = MagicMock()

    def override_get_db():
        yield mock_db

    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)

    monkeypatch.setattr(
        projects,
        "GeminiService",
        lambda: MagicMock(),
    )

    def raise_indexing_error(*args, **kwargs):
        raise ValueError(
            "No eligible Python (.py) source files were found in the ZIP."
        )

    monkeypatch.setattr(
        projects,
        "index_zip_project",
        raise_indexing_error,
    )

    response = client.post(
        "/api/projects/upload",
        files={
            "file": (
                "project.zip",
                b"Mock ZIP archive content",
                "application/zip",
            )
        },
        data={"name": "Test Project"},
    )

    assert response.status_code == 400
    assert response.json() == {
        "detail": "No eligible Python (.py) source files were found in the ZIP."
    }


def test_list_projects_returns_saved_projects(monkeypatch):
    """Return saved projects with their indexed chunk counts."""

    mock_projects = [
        SimpleNamespace(
            id=1,
            name="Employee Management",
            created_at=datetime(2026, 12, 10, 10, 0, tzinfo=timezone.utc),
            files=[MagicMock(), MagicMock()],
        ),
        SimpleNamespace(
            id=2,
            name="DevInsight AI",
            created_at=datetime(2026, 12, 11, 10, 0, tzinfo=timezone.utc),
            files=[MagicMock()],
        ),
    ]

    mock_db = MagicMock()
    mock_db.scalars.return_value.all.return_value = mock_projects

    def override_get_db():
        yield mock_db

    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)

    response = client.get("/api/projects")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 2
    assert data[0]["id"] == 1
    assert data[0]["name"] == "Employee Management"
    assert data[0]["chunk_count"] == 2
    assert isinstance(data[0]["created_at"], str)

    assert data[1]["id"] == 2
    assert data[1]["name"] == "DevInsight AI"
    assert data[1]["chunk_count"] == 1
    assert isinstance(data[1]["created_at"], str)

    mock_db.scalars.assert_called_once()


def test_list_projects_returns_empty_list_when_no_projects_exist(monkeypatch):
    """Return an empty list when no projects exist."""

    mock_db = MagicMock()
    mock_db.scalars.return_value.all.return_value = []

    def override_get_db():
        yield mock_db

    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)

    response = client.get("/api/projects")

    assert response.status_code == 200
    assert response.json() == []

    mock_db.scalars.assert_called_once()


def test_list_project_files_returns_file_paths(monkeypatch):
    """Return unique source file paths for an existing project."""

    mock_project = SimpleNamespace(id=101, name="DevInsight AI")

    mock_db = MagicMock()
    mock_db.get.return_value = mock_project
    mock_db.scalars.return_value.all.return_value = [
        "app/main.py",
        "app/services/analysis.py",
        "tests/test_analysis.py",
    ]

    def override_get_db():
        yield mock_db

    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)

    response = client.get("/api/projects/101/files")

    assert response.status_code == 200
    assert response.json() == {
        "project_id": 101,
        "files": [
            "app/main.py",
            "app/services/analysis.py",
            "tests/test_analysis.py",
        ],
    }

    mock_db.get.assert_called_once()
    mock_db.scalars.assert_called_once()


def test_list_project_files_returns_404_when_project_does_not_exist(monkeypatch):
    """Return HTTP 404 when the requested project does not exist."""

    mock_db = MagicMock()
    mock_db.get.return_value = None

    def override_get_db():
        yield mock_db

    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)

    response = client.get("/api/projects/999/files")

    assert response.status_code == 404
    assert response.json() == {"detail": "Project not found."}

    mock_db.get.assert_called_once()
    mock_db.scalars.assert_not_called()


def test_analyze_project_returns_404_when_project_does_not_exist(monkeypatch):
    """Return HTTP 404 when analyzing a nonexistent project."""

    mock_db = MagicMock()
    mock_db.get.return_value = None

    def override_get_db():
        yield mock_db

    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)

    response = client.post(
        "/api/projects/999/analyze",
        json={"code": "print('Hello World')"},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Project not found."}

    mock_db.get.assert_called_once()


@pytest.mark.parametrize(
    "code",
    [
        "",
        "   ",
        None,
        123,
        "x" * 50001,
    ],
)
def test_analyze_project_rejects_invalid_code(monkeypatch, code):
    """Reject invalid source code through Pydantic request validation."""

    mock_db = MagicMock()

    def override_get_db():
        yield mock_db

    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)

    response = client.post(
        "/api/projects/101/analyze",
        json={"code": code},
    )

    assert response.status_code == 422


def test_analyze_project_returns_analysis_report(monkeypatch):
    """Return the analysis ID and report for a successful analysis."""

    mock_db = MagicMock()
    mock_db.get.return_value = SimpleNamespace(
        id=101,
        name="DevInsight AI",
    )

    mock_record = SimpleNamespace(id=501)

    mock_report = {
        "summary": "Code analysis completed.",
        "findings": [
            {
                "severity": "medium",
                "message": "Missing type hints.",
            }
        ],
    }

    mock_gemini = MagicMock()

    mock_run_analysis = MagicMock(
        return_value=(mock_record, mock_report)
    )

    def override_get_db():
        yield mock_db

    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)

    monkeypatch.setattr(
        projects,
        "GeminiService",
        lambda: mock_gemini,
    )

    monkeypatch.setattr(
        projects,
        "run_analysis",
        mock_run_analysis,
    )

    response = client.post(
        "/api/projects/101/analyze",
        json={
            "code": "def add(a, b):\n    return a + b",
            "filename": "calculator.py",
            "focus": "code quality",
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "analysis_id": 501,
        "summary": "Code analysis completed.",
        "findings": [
            {
                "severity": "medium",
                "message": "Missing type hints.",
            }
        ],
    }

    mock_run_analysis.assert_called_once_with(
        mock_db,
        "def add(a, b):\n    return a + b",
        "calculator.py",
        "code quality",
        mock_gemini,
        101,
    )


def test_analyze_project_returns_500_when_analysis_fails(monkeypatch):
    """Return HTTP 500 when the analysis service raises an exception."""

    mock_db = MagicMock()
    mock_db.get.return_value = SimpleNamespace(
        id=101,
        name="DevInsight AI",
    )

    mock_gemini = MagicMock()

    mock_run_analysis = MagicMock(
        side_effect=RuntimeError("Analysis service failed.")
    )

    def override_get_db():
        yield mock_db

    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)

    monkeypatch.setattr(
        projects,
        "GeminiService",
        lambda: mock_gemini,
    )

    monkeypatch.setattr(
        projects,
        "run_analysis",
        mock_run_analysis,
    )

    response = client.post(
        "/api/projects/101/analyze",
        json={"code": "print('Hello World')"},
    )

    assert response.status_code == 500
    assert response.json() == {
        "detail": "Analysis failed: RuntimeError"
    }

    mock_db.get.assert_called_once()
    mock_run_analysis.assert_called_once()


def test_upload_project_returns_500_when_unexpected_error_occurs(
    monkeypatch,
    caplog,
):
    """Log unexpected indexing failures and return a safe HTTP 500."""

    mock_db = MagicMock()

    def override_get_db():
        yield mock_db

    monkeypatch.setitem(
        app.dependency_overrides,
        get_db,
        override_get_db,
    )

    monkeypatch.setattr(
        projects,
        "GeminiService",
        lambda: MagicMock(),
    )

    def raise_indexing_error(*args, **kwargs):
        raise RuntimeError("Internal database details.")

    monkeypatch.setattr(
        projects,
        "index_zip_project",
        raise_indexing_error,
    )

    with caplog.at_level("ERROR", logger=projects.__name__):
        response = client.post(
            "/api/projects/upload",
            files={
                "file": (
                    "project.zip",
                    b"Mock ZIP archive content",
                    "application/zip",
                )
            },
            data={"name": "Test Project"},
        )

    assert response.status_code == 500
    assert response.json() == {
        "detail": "Project upload failed: RuntimeError"
    }

    assert "Project upload failed." in caplog.text
