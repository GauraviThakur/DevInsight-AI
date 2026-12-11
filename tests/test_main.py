
"""Unit tests for FastAPI application initialization."""

import asyncio
from contextlib import contextmanager
from unittest.mock import Mock

from app.main import app, engine, lifespan


def test_application_lifespan_initializes_database(monkeypatch):
    """Verify database extension and tables are initialized at startup."""
    connection = Mock()
    create_all = Mock()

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

    async def run_lifespan():
        async with lifespan(app):
            connection.exec_driver_sql.assert_called_once_with(
                "CREATE EXTENSION IF NOT EXISTS vector"
            )
            create_all.assert_called_once_with(bind=engine)

    asyncio.run(run_lifespan())
