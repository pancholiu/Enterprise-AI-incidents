"""Fixtures for tests against a real PostgreSQL.

They run only when ``TEST_DATABASE_URL`` is set. If it is set but the database is
unreachable, the tests fail instead of skipping, so CI cannot pass by accident.
"""

import os
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import make_settings


@pytest.fixture(scope="session")
def test_database_url() -> str:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set")
    return url


@pytest.fixture
def db_client(test_database_url: str) -> Iterator[TestClient]:
    # The context manager runs the lifespan, so the engine is disposed afterwards.
    with TestClient(create_app(make_settings(database_url=test_database_url))) as client:
        yield client
