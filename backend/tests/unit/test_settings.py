import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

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
