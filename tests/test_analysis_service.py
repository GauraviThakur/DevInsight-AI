
"""Unit tests for the code analysis application service."""

from unittest.mock import Mock

import pytest
from sqlalchemy.orm import Session

from app.services.analysis_service import run_analysis


def test_run_analysis_retrieves_context_and_persists_report(monkeypatch):
    """Verify project context retrieval and successful analysis persistence."""
    db = Mock(spec=Session)
    gemini = Mock()

    context = [
        {
            "file_path": "auth.py",
            "symbol": "authenticate",
            "content": "def authenticate(): return True",
        }
    ]
    report = {"findings": [{"title": "Missing type hints"}]}

    retrieve_context = Mock(return_value=context)
    investigate = Mock(return_value=report)

    monkeypatch.setattr(
        "app.services.analysis_service.retrieve_project_context",
        retrieve_context,
    )
    monkeypatch.setattr(
        "app.services.analysis_service.investigate_code",
        investigate,
    )

    record, result = run_analysis(
        db=db,
        code="def calculate():\n    return 10",
        filename="example.py",
        focus="reliability",
        gemini=gemini,
        project_id=1,
    )

    retrieve_context.assert_called_once_with(
        db,
        1,
        "def calculate():\n    return 10",
        gemini,
    )
    investigate.assert_called_once_with(
        "def calculate():\n    return 10",
        "example.py",
        "reliability",
        gemini,
        context,
    )

    assert record.project_id == 1
    assert record.source_name == "example.py"
    assert record.report == report
    assert record.status == "completed"
    assert result == report

    db.add.assert_called_once_with(record)
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(record)
    db.rollback.assert_not_called()


def test_run_analysis_rolls_back_when_commit_fails(monkeypatch):
    """Verify the database transaction is rolled back when commit fails."""
    db = Mock(spec=Session)
    db.commit.side_effect = RuntimeError("Database commit failed")

    monkeypatch.setattr(
        "app.services.analysis_service.investigate_code",
        lambda *args, **kwargs: {"findings": []},
    )

    gemini = Mock()

    with pytest.raises(RuntimeError, match="Database commit failed"):
        run_analysis(
            db=db,
            code="def calculate():\n    return 10",
            filename="example.py",
            focus="reliability",
            gemini=gemini,
        )

    db.add.assert_called_once()
    db.commit.assert_called_once()
    db.rollback.assert_called_once()
