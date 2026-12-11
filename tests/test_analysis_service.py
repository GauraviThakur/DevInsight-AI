
"""Unit tests for the code analysis application service."""

from unittest.mock import Mock

import pytest
from sqlalchemy.orm import Session

from app.services.analysis_service import run_analysis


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
