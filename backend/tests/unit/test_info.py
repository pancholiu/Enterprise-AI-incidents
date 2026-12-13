from fastapi.testclient import TestClient


def test_info_returns_name_version_and_environment(client: TestClient) -> None:
    response = client.get("/api/v1/info")

    assert response.status_code == 200
    assert response.json() == {"name": "Test App", "version": "1.2.3", "environment": "test"}


def test_info_exposes_no_unexpected_keys(client: TestClient) -> None:
    body = client.get("/api/v1/info").json()

    assert set(body) == {"name", "version", "environment"}
