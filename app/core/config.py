
"""Application configuration loaded from environment variables."""

from functools import lru_cache
from logging import getLevelNamesMapping

from pydantic import Field, field_validator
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
