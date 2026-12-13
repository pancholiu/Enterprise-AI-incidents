import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.integration


def test_ready_returns_200_against_real_database(db_client: TestClient) -> None:
    response = db_client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "checks": {"database": "ok"}}
