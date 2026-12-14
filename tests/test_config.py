
"""Tests for application configuration and validation."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings


PRODUCTION_SETTINGS = {
    "cors_origins": "https://example.com",
    "database_url": (
        "postgresql+psycopg://user:password@db:5432/devinsight"
    ),
}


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
    settings = Settings(
        app_env=environment,
        **(
            PRODUCTION_SETTINGS
            if environment == "production"
            else {}
        ),
    )

    assert settings.app_env == environment


def test_settings_normalize_app_environment():
    """Normalize application environments to lowercase."""
    settings = Settings(
        app_env="PRODUCTION",
        **PRODUCTION_SETTINGS,
    )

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


@pytest.mark.parametrize(
    "origin",
    [
        "http://localhost:8000",
        "http://example.com",
    ],
)
def test_production_settings_reject_non_https_cors_origins(origin):
    """Reject HTTP CORS origins in production."""
    with pytest.raises(ValidationError):
        Settings(
            app_env="production",
            cors_origins=origin,
            database_url=PRODUCTION_SETTINGS["database_url"],
        )


@pytest.mark.parametrize(
    "database_url",
    [
        "postgresql+psycopg://user:password@localhost:5432/devinsight",
        "postgresql+psycopg://user:password@127.0.0.1:5432/devinsight",
        "postgresql+psycopg://user:password@[::1]:5432/devinsight",
    ],
)
def test_production_settings_reject_loopback_database_hosts(database_url):
    """Reject local database hosts in production."""
    with pytest.raises(ValidationError):
        Settings(
            app_env="production",
            cors_origins=PRODUCTION_SETTINGS["cors_origins"],
            database_url=database_url,
        )


def test_production_settings_accept_secure_configuration():
    """Accept HTTPS origins and a non-local database in production."""
    settings = Settings(
        app_env="production",
        **PRODUCTION_SETTINGS,
    )

    assert settings.app_env == "production"
    assert settings.allowed_origins == ["https://example.com"]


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
