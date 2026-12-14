
"""Tests for application configuration and validation."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_settings_accept_valid_log_level():
    """Accept a valid logging level."""
    settings = Settings(log_level="DEBUG")

    assert settings.log_level == "DEBUG"


def test_settings_normalize_log_level():
    """Normalize logging levels to uppercase."""
    settings = Settings(log_level="warning")

    assert settings.log_level == "WARNING"


def test_settings_reject_invalid_log_level():
    """Reject unsupported logging levels."""
    with pytest.raises(ValidationError):
        Settings(log_level="INVALID")


@pytest.mark.parametrize(
    "environment",
    ["development", "testing", "production"],
)
def test_settings_accept_valid_app_environment(environment):
    """Accept supported application environments."""
    settings = Settings(app_env=environment)

    assert settings.app_env == environment


def test_settings_normalize_app_environment():
    """Normalize application environments to lowercase."""
    settings = Settings(app_env="PRODUCTION")

    assert settings.app_env == "production"


def test_settings_reject_invalid_app_environment():
    """Reject unsupported application environments."""
    with pytest.raises(ValidationError):
        Settings(app_env="prodution")


def test_settings_accept_valid_cors_origin():
    """Accept a valid HTTP CORS origin."""
    settings = Settings(cors_origins="http://localhost:8000")

    assert settings.allowed_origins == ["http://localhost:8000"]


def test_settings_accept_multiple_cors_origins():
    """Accept multiple valid CORS origins."""
    settings = Settings(
        cors_origins="http://localhost:8000, https://example.com"
    )

    assert settings.allowed_origins == [
        "http://localhost:8000",
        "https://example.com",
    ]


@pytest.mark.parametrize(
    "origin",
    [
        "*",
        "ftp://example.com",
        "http://",
        "http://example.com/path",
        "http://example.com?query=1",
        "http://user:password@example.com",
        "http://example.com:invalid",
        "http://example.com:0",
    ],
)
def test_settings_reject_invalid_cors_origins(origin):
    """Reject malformed or unsafe CORS origins."""
    with pytest.raises(ValidationError):
        Settings(cors_origins=origin)


@pytest.mark.parametrize("dimensions", [0, -1])
def test_settings_reject_invalid_embedding_dimensions(dimensions):
    """Reject zero or negative embedding dimensions."""
    with pytest.raises(ValidationError):
        Settings(embedding_dimensions=dimensions)


@pytest.mark.parametrize("upload_size", [0, -1])
def test_settings_reject_invalid_upload_size(upload_size):
    """Reject zero or negative upload limits."""
    with pytest.raises(ValidationError):
        Settings(max_upload_mb=upload_size)


@pytest.mark.parametrize("file_limit", [0, -1])
def test_settings_reject_invalid_project_file_limit(file_limit):
    """Reject zero or negative project file limits."""
    with pytest.raises(ValidationError):
        Settings(max_files_per_project=file_limit)
