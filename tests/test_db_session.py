"""Tests for database session management."""

from unittest.mock import MagicMock

from app.db import session as db_session


def test_get_db_yields_session_and_closes_it(monkeypatch):
    """Verify that get_db yields a session and closes it after use."""
    mock_db = MagicMock()
    mock_session_factory = MagicMock(return_value=mock_db)

    monkeypatch.setattr(
        db_session,
        "SessionLocal",
        mock_session_factory,
    )

    dependency = db_session.get_db()

    # Request a database session.
    yielded_db = next(dependency)

    assert yielded_db is mock_db
    mock_session_factory.assert_called_once()

    # Simulate the end of request handling.
    dependency.close()

    mock_db.close.assert_called_once()