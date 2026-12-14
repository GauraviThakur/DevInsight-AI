
"""Application configuration loaded from environment variables."""

from functools import lru_cache
from ipaddress import ip_address
from logging import getLevelNamesMapping
from urllib.parse import urlsplit

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized, validated application settings."""

    app_name: str = "DevInsight AI"
    app_env: str = "development"

    database_url: str = (
        "postgresql+psycopg://devinsight:devinsight@localhost:5432/devinsight"
    )

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    gemini_embedding_model: str = "gemini-embedding-001"

    embedding_dimensions: int = Field(default=768, gt=0)
    max_upload_mb: int = Field(default=20, gt=0)
    max_files_per_project: int = Field(default=300, gt=0)

    cors_origins: str = "http://localhost:8000"
    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("app_env")
    @classmethod
    def validate_app_env(cls, value: str) -> str:
        """Normalize and validate the application environment."""
        normalized_value = value.strip().lower()

        allowed_environments = {
            "development",
            "testing",
            "production",
        }

        if normalized_value not in allowed_environments:
            raise ValueError(
                "Invalid application environment. "
                "Use development, testing, or production."
            )

        return normalized_value

    @field_validator("cors_origins")
    @classmethod
    def validate_cors_origins(cls, value: str) -> str:
        """Validate configured CORS origins."""
        origins = [
            origin.strip()
            for origin in value.split(",")
            if origin.strip()
        ]

        for origin in origins:
            if "*" in origin:
                raise ValueError(
                    "Wildcard CORS origins are not allowed."
                )

            if any(character.isspace() for character in origin):
                raise ValueError(
                    f"Invalid CORS origin: {origin}"
                )

            try:
                parsed_origin = urlsplit(origin)
                hostname = parsed_origin.hostname
                port = parsed_origin.port
            except ValueError as exc:
                raise ValueError(
                    f"Invalid CORS origin: {origin}"
                ) from exc

            if (
                parsed_origin.scheme not in {"http", "https"}
                or not parsed_origin.netloc
                or not hostname
                or parsed_origin.username is not None
                or parsed_origin.password is not None
                or parsed_origin.path
                or parsed_origin.query
                or parsed_origin.fragment
                or port == 0
            ):
                raise ValueError(
                    f"Invalid CORS origin: {origin}"
                )

        return ",".join(origins)

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, value: str) -> str:
        """Normalize and validate the configured logging level."""
        normalized_value = value.strip().upper()

        if normalized_value not in getLevelNamesMapping():
            raise ValueError(
                "Invalid log level. Use DEBUG, INFO, WARNING, ERROR, or CRITICAL."
            )

        return normalized_value

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        """Enforce secure CORS and database settings in production."""
        if self.app_env != "production":
            return self

        origins = self.allowed_origins

        if any(
            urlsplit(origin).scheme != "https"
            for origin in origins
        ):
            raise ValueError(
                "Production CORS origins must use HTTPS."
            )

        try:
            parsed_database_url = urlsplit(self.database_url)
            hostname = parsed_database_url.hostname
        except ValueError as exc:
            raise ValueError(
                "Invalid production database URL."
            ) from exc

        if not hostname:
            raise ValueError(
                "Production database URL must include a hostname."
            )

        normalized_hostname = hostname.rstrip(".").lower()

        if normalized_hostname == "localhost":
            raise ValueError(
                "Production database must not use a loopback host."
            )

        try:
            address = ip_address(normalized_hostname)
        except ValueError:
            address = None

        if address is not None and address.is_loopback:
            raise ValueError(
                "Production database must not use a loopback host."
            )

        return self

    @property
    def allowed_origins(self) -> list[str]:
        """Return configured CORS origins as a normalized list."""
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings instance."""
    return Settings()
