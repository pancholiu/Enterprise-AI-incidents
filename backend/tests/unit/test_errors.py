import re
import uuid

import pytest
from fastapi.testclient import TestClient

from app.core.errors import AppError
from app.main import create_app
from tests.conftest import make_settings


@pytest.fixture
def error_client() -> TestClient:
    """App with test-only routes that fail in different ways."""
    app = create_app(make_settings())

    @app.get("/_test/boom")
    def boom() -> None:
        raise RuntimeError("secret database password")

    @app.get("/_test/app-error")
    def app_error() -> None:
        raise AppError("Custom failure.", code="custom_error", status_code=409)

    @app.get("/_test/items/{item_id}")
    def item(item_id: int) -> dict:
        return {"id": item_id}

    # raise_server_exceptions=False lets the 500 handler answer instead of re-raising.
    return TestClient(app, raise_server_exceptions=False)


def test_404_uses_error_envelope(error_client: TestClient) -> None:
    response = error_client.get("/does-not-exist")

    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "not_found"
    assert set(error) == {"code", "message", "request_id"}
    assert error["request_id"] == response.headers["X-Request-ID"]


def test_405_uses_error_envelope_and_keeps_allow_header(error_client: TestClient) -> None:
    response = error_client.post("/health")

    assert response.status_code == 405
    assert response.json()["error"]["code"] == "method_not_allowed"
    assert "GET" in response.headers["Allow"]


def test_app_error_uses_its_own_status_and_code(error_client: TestClient) -> None:
    response = error_client.get("/_test/app-error")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "custom_error"


def test_validation_error_does_not_echo_input(error_client: TestClient) -> None:
    response = error_client.get("/_test/items/not-a-number")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert "not-a-number" not in response.text


def test_unhandled_exception_returns_500_without_leaking_details(
    error_client: TestClient,
) -> None:
    response = error_client.get("/_test/boom")

    assert response.status_code == 500
    error = response.json()["error"]
    assert error["code"] == "internal_error"
    assert "secret" not in response.text
    assert "RuntimeError" not in response.text
    assert error["request_id"] == response.headers["X-Request-ID"]


def test_request_id_is_generated_when_absent(client: TestClient) -> None:
    response = client.get("/health")

    assert uuid.UUID(response.headers["X-Request-ID"])


def test_safe_incoming_request_id_is_echoed(client: TestClient) -> None:
    response = client.get("/nope", headers={"X-Request-ID": "abc-123"})

    assert response.headers["X-Request-ID"] == "abc-123"
    assert response.json()["error"]["request_id"] == "abc-123"


@pytest.mark.parametrize("unsafe", ["bad id with spaces", "x" * 65, "a;b", "<script>"])
def test_unsafe_incoming_request_id_is_replaced(client: TestClient, unsafe: str) -> None:
    response = client.get("/health", headers={"X-Request-ID": unsafe})

    request_id = response.headers["X-Request-ID"]
    assert request_id != unsafe
    assert re.fullmatch(r"[A-Za-z0-9-]{1,64}", request_id)
