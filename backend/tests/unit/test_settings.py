import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.main import create_app
from tests.conftest import make_settings


def test_invalid_app_env_raises() -> None:
    with pytest.raises(ValidationError):
        make_settings(app_env="bogus")


def test_invalid_log_level_raises() -> None:
    with pytest.raises(ValidationError):
        make_settings(log_level="LOUD")


def test_log_level_is_case_insensitive() -> None:
    assert make_settings(log_level="debug").log_level == "DEBUG"


def test_cors_origins_parse_from_comma_separated_string() -> None:
    settings = make_settings(cors_origins="http://localhost:5173, https://app.example.com")

    assert settings.cors_origins == ["http://localhost:5173", "https://app.example.com"]


@pytest.mark.parametrize("origin", ["*", "http://localhost:5173/", "localhost:5173", "ftp://x.com"])
def test_invalid_cors_origin_raises(origin: str) -> None:
    with pytest.raises(ValidationError):
        make_settings(cors_origins=origin)


def test_docs_are_hidden_when_disabled() -> None:
    client = TestClient(create_app(make_settings(docs_enabled=False)))

    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404


def test_docs_are_served_when_enabled() -> None:
    client = TestClient(create_app(make_settings(docs_enabled=True)))

    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_database_url_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


@pytest.mark.parametrize("scheme", ["postgresql", "postgresql+psycopg2", "sqlite"])
def test_invalid_database_url_is_not_echoed(scheme: str) -> None:
    with pytest.raises(ValidationError) as exc_info:
        make_settings(database_url=f"{scheme}://user:s3cret-marker@127.0.0.1/db")

    assert "s3cret-marker" not in str(exc_info.value)


def test_database_password_is_masked_in_repr() -> None:
    settings = make_settings(database_url="postgresql+psycopg://user:s3cret-marker@127.0.0.1/db")

    assert "s3cret-marker" not in repr(settings)


@pytest.mark.parametrize("timeout", [0, 1, 31])
def test_out_of_range_database_connect_timeout_raises(timeout: int) -> None:
    with pytest.raises(ValidationError):
        make_settings(database_connect_timeout=timeout)
