"""Shared fixtures. Tests never read the developer's real ``.env`` file."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def make_settings(**overrides: Any) -> Settings:
    """Build isolated Settings: ignores .env and uses test-friendly defaults."""
    values: dict[str, Any] = {
        "app_name": "Test App",
        "app_env": "test",
        "app_version": "1.2.3",
        "docs_enabled": True,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


@pytest.fixture
def settings() -> Settings:
    return make_settings()


@pytest.fixture
def client(settings: Settings) -> TestClient:
    return TestClient(create_app(settings))
