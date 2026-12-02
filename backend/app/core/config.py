"""Typed application settings, loaded from environment variables.

Configuration is validated once at startup. An invalid value raises
``pydantic.ValidationError`` so the application never runs half-configured.
"""

from functools import lru_cache
from importlib.metadata import PackageNotFoundError, version
from typing import Annotated, Literal
from urllib.parse import urlparse

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

PACKAGE_NAME = "enterprise-ai-incident-backend"


def _installed_version() -> str:
    """Single source of truth for the version: the installed package metadata."""
    try:
        return version(PACKAGE_NAME)
    except PackageNotFoundError:
        return "0.0.0+unknown"


class Settings(BaseSettings):
    """Application configuration. Environment variable names are the upper-case field names."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = Field(default="Enterprise AI Incident Assistant", min_length=1)
    app_env: Literal["development", "test", "production"] = "development"
    app_version: str = Field(default_factory=_installed_version, min_length=1)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    # Comma-separated in the environment, e.g. "http://localhost:5173,https://app.example.com".
    # NoDecode stops pydantic-settings from expecting JSON, so the validator below parses it.
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173"]
    )

    # Secure by default: the OpenAPI docs are off unless explicitly enabled (see .env.example).
    docs_enabled: bool = False

    @field_validator("log_level", mode="before")
    @classmethod
    def _normalize_log_level(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("cors_origins")
    @classmethod
    def _validate_cors_origins(cls, origins: list[str]) -> list[str]:
        for origin in origins:
            parsed = urlparse(origin)
            is_origin = (
                parsed.scheme in {"http", "https"}
                and bool(parsed.netloc)
                and parsed.path == ""
                and not parsed.params
                and not parsed.query
                and not parsed.fragment
            )
            if not is_origin:
                # The offending value is deliberately not echoed back.
                raise ValueError(
                    "each CORS origin must look like 'http(s)://host[:port]' "
                    "with no path or trailing slash; wildcards are not allowed"
                )
        return origins


@lru_cache
def get_settings() -> Settings:
    """Return the cached settings. Use as a FastAPI dependency so tests can override it."""
    return Settings()
