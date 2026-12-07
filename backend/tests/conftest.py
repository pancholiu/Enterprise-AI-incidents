"""Shared fixtures. Tests never read the developer's real ``.env`` file."""

import os
from typing import Any

import pytest
from fastapi.testclient import TestClient

# Not a real database: nothing connects to it.
DUMMY_DATABASE_URL = "postgresql+psycopg://test:test@127.0.0.1:5432/test"

# Importing app.main builds the app, which requires DATABASE_URL, so set it first.
os.environ.setdefault("DATABASE_URL", DUMMY_DATABASE_URL)

from app.core.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402


def make_settings(**overrides: Any) -> Settings:
    """Build isolated Settings: ignores .env and uses test-friendly defaults."""
    values: dict[str, Any] = {
        "app_name": "Test App",
        "app_env": "test",
        "app_version": "1.2.3",
        "docs_enabled": True,
        "database_url": DUMMY_DATABASE_URL,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


@pytest.fixture
def settings() -> Settings:
    return make_settings()


@pytest.fixture
def client(settings: Settings) -> TestClient:
    return TestClient(create_app(settings))
