"""Incident endpoints without a database: ``get_incident_service`` is overridden with a fake.

These tests cover the HTTP contract (status codes, shapes, query validation, error envelope).
The service logic has its own unit tests, and the real queries run in the integration tests.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_incident_service
from app.core.errors import IncidentNotFoundError, IncidentProtectedError
from app.models.incident import Incident, IncidentSeverity, IncidentStatus
from app.schemas.incidents import IncidentCreate, IncidentUpdate

BASE_URL = "/api/v1/incidents"
NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)

VALID_PAYLOAD = {
    "title": "Disk full",
    "description": "Log volume at 100%.",
    "severity": "high",
    "affected_service": "logging",
}


class FakeIncidentService:
    """In-memory stand-in that records the arguments ``list`` receives."""

    def __init__(self) -> None:
        self.incidents: dict[uuid.UUID, Incident] = {}
        self.list_calls: list[dict[str, Any]] = []

    def create(self, data: IncidentCreate) -> Incident:
        incident = Incident(
            id=uuid.uuid4(),
            status=IncidentStatus.OPEN,
            created_at=NOW,
            updated_at=NOW,
            resolved_at=None,
            is_protected=False,
            **data.model_dump(),
        )
        self.incidents[incident.id] = incident
        return incident

    def get(self, incident_id: uuid.UUID) -> Incident:
        try:
            return self.incidents[incident_id]
        except KeyError:
            raise IncidentNotFoundError() from None

    def update(self, incident_id: uuid.UUID, data: IncidentUpdate) -> Incident:
        incident = self.get(incident_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(incident, field, value)
        return incident

    def delete(self, incident_id: uuid.UUID) -> None:
        if self.get(incident_id).is_protected:
            raise IncidentProtectedError()
        del self.incidents[incident_id]

    def list(self, **kwargs: Any) -> tuple[list[Incident], int]:
        self.list_calls.append(kwargs)
        items = list(self.incidents.values())
        return items[kwargs["offset"] : kwargs["offset"] + kwargs["limit"]], len(items)


@pytest.fixture
def service(client: TestClient) -> FakeIncidentService:
    fake = FakeIncidentService()
    client.app.dependency_overrides[get_incident_service] = lambda: fake
    return fake


def _create(client: TestClient) -> dict[str, Any]:
    response = client.post(BASE_URL, json=VALID_PAYLOAD)
    assert response.status_code == 201
    return response.json()


# --- POST -----------------------------------------------------------------------------


def test_create_returns_201_with_incident(client: TestClient, service: FakeIncidentService) -> None:
    body = _create(client)

    assert set(body) == {
        "id",
        "title",
        "description",
        "severity",
        "status",
        "affected_service",
        "created_at",
        "updated_at",
        "resolved_at",
        "is_protected",
    }
    assert body["status"] == "open"
    assert body["resolved_at"] is None
    assert body["is_protected"] is False
    assert uuid.UUID(body["id"]) in service.incidents


def test_create_with_invalid_payload_returns_422_envelope(
    client: TestClient, service: FakeIncidentService
) -> None:
    response = client.post(BASE_URL, json={**VALID_PAYLOAD, "severity": "catastrophic"})

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert [detail["field"] for detail in error["details"]] == ["body.severity"]
    assert service.incidents == {}


@pytest.mark.parametrize(
    ("field", "value"),
    [("resolved_at", NOW.isoformat()), ("is_protected", True)],
)
def test_create_rejects_server_owned_fields(
    client: TestClient, service: FakeIncidentService, field: str, value: Any
) -> None:
    response = client.post(BASE_URL, json={**VALID_PAYLOAD, field: value})

    assert response.status_code == 422
    assert service.incidents == {}


# --- GET list -------------------------------------------------------------------------


def test_list_returns_page_shape_with_defaults(
    client: TestClient, service: FakeIncidentService
) -> None:
    created = _create(client)

    response = client.get(BASE_URL)

    assert response.status_code == 200
    body = response.json()
    assert body == {"items": [created], "total": 1, "limit": 20, "offset": 0}
    assert service.list_calls == [{"status": None, "severity": None, "limit": 20, "offset": 0}]


def test_list_passes_filters_and_pagination_to_service(
    client: TestClient, service: FakeIncidentService
) -> None:
    response = client.get(
        BASE_URL, params={"status": "resolved", "severity": "low", "limit": 5, "offset": 10}
    )

    assert response.status_code == 200
    assert service.list_calls == [
        {
            "status": IncidentStatus.RESOLVED,
            "severity": IncidentSeverity.LOW,
            "limit": 5,
            "offset": 10,
        }
    ]


@pytest.mark.parametrize(
    "params",
    [
        pytest.param({"limit": 101}, id="limit-too-high"),
        pytest.param({"limit": 0}, id="limit-zero"),
        pytest.param({"offset": -1}, id="offset-negative"),
        pytest.param({"status": "closed"}, id="unknown-status"),
        pytest.param({"severity": "critical"}, id="unknown-severity"),
    ],
)
def test_list_rejects_invalid_query_params(
    client: TestClient, service: FakeIncidentService, params: dict[str, Any]
) -> None:
    response = client.get(BASE_URL, params=params)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert service.list_calls == []


# --- GET one --------------------------------------------------------------------------


def test_get_returns_incident(client: TestClient, service: FakeIncidentService) -> None:
    created = _create(client)

    response = client.get(f"{BASE_URL}/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_get_unknown_id_returns_404_envelope(
    client: TestClient, service: FakeIncidentService
) -> None:
    response = client.get(f"{BASE_URL}/{uuid.uuid4()}")

    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "incident_not_found"
    assert error["message"]
    assert "request_id" in error
    assert "details" not in error


def test_get_malformed_id_returns_422(client: TestClient, service: FakeIncidentService) -> None:
    response = client.get(f"{BASE_URL}/not-a-uuid")

    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == "path.incident_id"


# --- PATCH ----------------------------------------------------------------------------


def test_patch_returns_updated_incident(client: TestClient, service: FakeIncidentService) -> None:
    created = _create(client)

    response = client.patch(f"{BASE_URL}/{created['id']}", json={"severity": "low"})

    assert response.status_code == 200
    assert response.json()["severity"] == "low"
    assert response.json()["title"] == created["title"]


def test_patch_unknown_id_returns_404_envelope(
    client: TestClient, service: FakeIncidentService
) -> None:
    response = client.patch(f"{BASE_URL}/{uuid.uuid4()}", json={"severity": "low"})

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "incident_not_found"


def test_patch_explicit_null_returns_422(client: TestClient, service: FakeIncidentService) -> None:
    created = _create(client)

    response = client.patch(f"{BASE_URL}/{created['id']}", json={"title": None})

    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == "body.title"


def test_patch_rejects_is_protected(client: TestClient, service: FakeIncidentService) -> None:
    created = _create(client)

    response = client.patch(f"{BASE_URL}/{created['id']}", json={"is_protected": True})

    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == "body.is_protected"


# --- DELETE ---------------------------------------------------------------------------


def test_delete_returns_204_without_body(client: TestClient, service: FakeIncidentService) -> None:
    created = _create(client)

    response = client.delete(f"{BASE_URL}/{created['id']}")

    assert response.status_code == 204
    assert response.content == b""
    assert service.incidents == {}


def test_delete_protected_returns_409_envelope(
    client: TestClient, service: FakeIncidentService
) -> None:
    created = _create(client)
    incident_id = uuid.UUID(created["id"])
    service.incidents[incident_id].is_protected = True

    response = client.delete(f"{BASE_URL}/{incident_id}")

    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "incident_protected"
    assert error["message"]
    assert incident_id in service.incidents


def test_delete_unknown_id_returns_404_envelope(
    client: TestClient, service: FakeIncidentService
) -> None:
    response = client.delete(f"{BASE_URL}/{uuid.uuid4()}")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "incident_not_found"


def test_delete_malformed_id_returns_422(client: TestClient, service: FakeIncidentService) -> None:
    response = client.delete(f"{BASE_URL}/not-a-uuid")

    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == "path.incident_id"


# --- Method not allowed and OpenAPI ---------------------------------------------------


def test_put_returns_405(client: TestClient, service: FakeIncidentService) -> None:
    response = client.put(f"{BASE_URL}/{uuid.uuid4()}", json=VALID_PAYLOAD)

    assert response.status_code == 405
    assert response.json()["error"]["code"] == "method_not_allowed"


@pytest.mark.parametrize(
    ("method", "codes"),
    [
        ("get", ("404", "422")),
        ("patch", ("404", "422")),
        ("delete", ("404", "409", "422")),
    ],
)
def test_openapi_documents_error_envelope(
    client: TestClient, method: str, codes: tuple[str, ...]
) -> None:
    item = client.get("/openapi.json").json()["paths"][f"{BASE_URL}/{{incident_id}}"]
    error_ref = "#/components/schemas/ErrorResponse"

    for code in codes:
        schema = item[method]["responses"][code]["content"]["application/json"]["schema"]
        assert schema == {"$ref": error_ref}
    assert item[method]["summary"]
    assert item[method]["tags"] == ["incidents"]
