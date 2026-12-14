
"""Unit tests for FastAPI application initialization and shutdown."""

import asyncio
from contextlib import contextmanager
from unittest.mock import Mock

import pytest

from app.main import app, engine, lifespan


def test_application_lifespan_initializes_database(monkeypatch):
    """Verify database initialization and cleanup during normal shutdown."""
    connection = Mock()
    create_all = Mock()
    dispose = Mock()

    @contextmanager
    def mock_engine_begin():
        yield connection

    monkeypatch.setattr(
        "app.main.engine.begin",
        mock_engine_begin,
    )
    monkeypatch.setattr(
        "app.main.Base.metadata.create_all",
        create_all,
    )
    monkeypatch.setattr(
        "app.main.engine.dispose",
        dispose,
    )

    async def run_lifespan():
        async with lifespan(app):
            connection.exec_driver_sql.assert_called_once_with(
                "CREATE EXTENSION IF NOT EXISTS vector"
            )
            create_all.assert_called_once_with(bind=engine)

        dispose.assert_called_once()

    asyncio.run(run_lifespan())


def test_application_lifespan_disposes_engine_when_initialization_fails(
    monkeypatch,
):
    """Verify engine cleanup when database initialization fails."""
    connection = Mock()
    create_all = Mock(side_effect=RuntimeError("Database initialization failed"))
    dispose = Mock()

    @contextmanager
    def mock_engine_begin():
        yield connection

    monkeypatch.setattr(
        "app.main.engine.begin",
        mock_engine_begin,
    )
    monkeypatch.setattr(
        "app.main.Base.metadata.create_all",
        create_all,
    )
    monkeypatch.setattr(
        "app.main.engine.dispose",
        dispose,
    )

    async def run_lifespan():
        async with lifespan(app):
            pass

    with pytest.raises(
        RuntimeError,
        match="Database initialization failed",
    ):
        asyncio.run(run_lifespan())

    dispose.assert_called_once()
