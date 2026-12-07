"""``GET /ready`` without a database: ``get_db`` is overridden with fake sessions.

Overriding ``get_db`` (not the service) keeps the real ``HealthService`` in the test, so the
error handling that decides between 200 and 503 is what gets exercised.
"""

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.db.session import get_db

# Stands in for the text a real driver error can carry: hosts, users, passwords.
LEAK_MARKER = "LEAK-MARKER-db.internal:5432-password=hunter2"


class HealthySession:
    def execute(self, *_: Any, **__: Any) -> None:
        return None


class BrokenSession:
    def execute(self, *_: Any, **__: Any) -> None:
        raise OperationalError("SELECT 1", {}, Exception(LEAK_MARKER))


def _use_session(client: TestClient, session: object) -> None:
    def fake_get_db() -> Iterator[object]:
        yield session

    client.app.dependency_overrides[get_db] = fake_get_db


def test_ready_returns_200_when_database_is_reachable(client: TestClient) -> None:
    _use_session(client, HealthySession())

    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "checks": {"database": "ok"}}


def test_ready_returns_503_when_database_is_unreachable(client: TestClient) -> None:
    _use_session(client, BrokenSession())

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json() == {"status": "not_ready", "checks": {"database": "unavailable"}}


def test_ready_failure_does_not_leak_error_details(client: TestClient) -> None:
    _use_session(client, BrokenSession())

    response = client.get("/ready")

    assert LEAK_MARKER not in response.text
    assert all(LEAK_MARKER not in value for value in response.headers.values())


def test_ready_failure_is_logged(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    _use_session(client, BrokenSession())

    client.get("/ready")

    assert "Database readiness check failed" in caplog.text


def test_ready_is_not_versioned(client: TestClient) -> None:
    assert client.get("/api/v1/ready").status_code == 404
