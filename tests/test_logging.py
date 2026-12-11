
"""Unit tests for application logging configuration."""

import logging

from app.core.logging import configure_logging


def test_configure_logging_sets_configured_level(monkeypatch):
    """Verify application logging uses the configured log level."""
    monkeypatch.setattr(
        "app.core.logging.get_settings",
        lambda: type("Settings", (), {"log_level": "DEBUG"})(),
    )

    root_logger = logging.getLogger()
    original_level = root_logger.level

    try:
        configure_logging()

        assert root_logger.level == logging.DEBUG

    finally:
        root_logger.setLevel(original_level)
