"""Incident endpoints end to end: HTTP -> service -> SQLAlchemy -> PostgreSQL.

Each test runs inside a transaction that is rolled back (see ``db_session``).
"""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Incident, IncidentSeverity, IncidentStatus

pytestmark = pytest.mark.integration

BASE_URL = "/api/v1/incidents"
PAST = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)

VALID_PAYLOAD = {
    "title": "Disk full",
    "description": "Log volume at 100%.",
    "severity": "high",
    "affected_service": "logging",
}


def _create(client: TestClient, **overrides: Any) -> dict[str, Any]:
    response = client.post(BASE_URL, json={**VALID_PAYLOAD, **overrides})
    assert response.status_code == 201, response.text
    return response.json()


def _insert(
    session: Session,
    *,
    title: str = "Seeded incident",
    severity: IncidentSeverity = IncidentSeverity.LOW,
    status: IncidentStatus = IncidentStatus.OPEN,
    created_at: datetime = PAST,
    is_protected: bool = False,
) -> Incident:
    """Insert directly, with an explicit ``created_at`` (``now()`` is fixed per transaction)."""
    incident = Incident(
        title=title,
        description="Seeded for a test.",
        severity=severity,
        status=status,
        affected_service="seed",
        created_at=created_at,
        updated_at=created_at,
        is_protected=is_protected,
    )
    session.add(incident)
    session.commit()
    return incident


def _list(client: TestClient, **params: Any) -> dict[str, Any]:
    response = client.get(BASE_URL, params=params)
    assert response.status_code == 200, response.text
    return response.json()


def _ids(page: dict[str, Any]) -> list[str]:
    return [item["id"] for item in page["items"]]


# --- Create and get -------------------------------------------------------------------


def test_create_then_get_returns_the_stored_incident(api_client: TestClient) -> None:
    created = _create(api_client, title="  Disk full  ")

    assert created["title"] == "Disk full"  # stripped before it reached the database
    assert created["status"] == "open"
    assert created["resolved_at"] is None
    assert created["is_protected"] is False  # the server default, not set by the client
    assert created["created_at"] is not None
    assert created["updated_at"] is not None
    assert datetime.fromisoformat(created["created_at"]).tzinfo is not None

    response = api_client.get(f"{BASE_URL}/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


# --- List -----------------------------------------------------------------------------


@pytest.fixture
def seeded(db_session: Session) -> dict[str, Incident]:
    """Four incidents, one hour apart, covering both filters."""
    rows = [
        ("oldest", IncidentSeverity.LOW, IncidentStatus.OPEN),
        ("second", IncidentSeverity.HIGH, IncidentStatus.OPEN),
        ("third", IncidentSeverity.HIGH, IncidentStatus.RESOLVED),
        ("newest", IncidentSeverity.LOW, IncidentStatus.RESOLVED),
    ]
    return {
        title: _insert(
            db_session,
            title=title,
            severity=severity,
            status=status,
            created_at=PAST + timedelta(hours=hour),
        )
        for hour, (title, severity, status) in enumerate(rows)
    }


def _expected(seeded: dict[str, Incident], *titles: str) -> list[str]:
    return [str(seeded[title].id) for title in titles]


def test_list_returns_newest_first(api_client: TestClient, seeded: dict[str, Incident]) -> None:
    page = _list(api_client)

    assert _ids(page) == _expected(seeded, "newest", "third", "second", "oldest")
    assert page["total"] == 4


def test_list_breaks_created_at_ties_by_id_desc(
    api_client: TestClient, db_session: Session
) -> None:
    same_time = [_insert(db_session, title=f"tie {n}") for n in range(3)]

    page = _list(api_client)

    assert _ids(page) == [str(i.id) for i in sorted(same_time, key=lambda i: i.id, reverse=True)]


@pytest.mark.parametrize(
    ("params", "titles"),
    [
        pytest.param({"status": "open"}, ("second", "oldest"), id="status"),
        pytest.param({"severity": "high"}, ("third", "second"), id="severity"),
        pytest.param({"status": "resolved", "severity": "low"}, ("newest",), id="both"),
        pytest.param({"status": "investigating"}, (), id="no-match"),
    ],
)
def test_list_filters_items_and_total(
    api_client: TestClient,
    seeded: dict[str, Incident],
    params: dict[str, str],
    titles: tuple[str, ...],
) -> None:
    page = _list(api_client, **params)

    assert _ids(page) == _expected(seeded, *titles)
    assert page["total"] == len(titles)


def test_list_paginates_with_limit_and_offset(
    api_client: TestClient, seeded: dict[str, Incident]
) -> None:
    page = _list(api_client, limit=2, offset=1)

    assert _ids(page) == _expected(seeded, "third", "second")
    assert page["total"] == 4  # total ignores pagination
    assert (page["limit"], page["offset"]) == (2, 1)


def test_list_total_counts_filtered_rows_beyond_the_page(
    api_client: TestClient, seeded: dict[str, Incident]
) -> None:
    page = _list(api_client, status="open", limit=1)

    assert _ids(page) == _expected(seeded, "second")
    assert page["total"] == 2


def test_list_offset_past_the_end_returns_empty_page(
    api_client: TestClient, seeded: dict[str, Incident]
) -> None:
    page = _list(api_client, offset=10)

    assert page["items"] == []
    assert page["total"] == 4


@pytest.mark.parametrize("params", [{"limit": 101}, {"limit": 0}, {"offset": -1}])
def test_list_rejects_out_of_bounds_pagination(
    api_client: TestClient, params: dict[str, int]
) -> None:
    response = api_client.get(BASE_URL, params=params)

    assert response.status_code == 422
    assert response.json()["error"]["details"]


def test_list_accepts_max_limit(api_client: TestClient, seeded: dict[str, Incident]) -> None:
    page = _list(api_client, limit=100)

    assert len(page["items"]) == 4


# --- Update ---------------------------------------------------------------------------


def test_patch_to_resolved_sets_resolved_at_and_reopen_clears_it(api_client: TestClient) -> None:
    incident_id = _create(api_client)["id"]
    url = f"{BASE_URL}/{incident_id}"

    resolved = api_client.patch(url, json={"status": "resolved"}).json()
    assert resolved["status"] == "resolved"
    assert resolved["resolved_at"] is not None

    # resolved -> resolved keeps the original timestamp
    again = api_client.patch(url, json={"status": "resolved"}).json()
    assert again["resolved_at"] == resolved["resolved_at"]

    reopened = api_client.patch(url, json={"status": "investigating"}).json()
    assert reopened["status"] == "investigating"
    assert reopened["resolved_at"] is None

    # The change is persisted, not just echoed back.
    assert api_client.get(url).json()["resolved_at"] is None


def test_patch_changes_updated_at_but_not_created_at(
    api_client: TestClient, db_session: Session
) -> None:
    # Backdate the row: within one transaction now() would return the same value again.
    incident = _insert(db_session, created_at=PAST)

    response = api_client.patch(f"{BASE_URL}/{incident.id}", json={"title": "Renamed"})

    body = response.json()
    assert response.status_code == 200
    assert body["title"] == "Renamed"
    assert datetime.fromisoformat(body["updated_at"]) > PAST
    assert datetime.fromisoformat(body["created_at"]) == PAST


def test_empty_patch_is_a_no_op(api_client: TestClient, db_session: Session) -> None:
    incident = _insert(db_session, created_at=PAST)
    url = f"{BASE_URL}/{incident.id}"
    before = api_client.get(url).json()

    response = api_client.patch(url, json={})

    assert response.status_code == 200
    assert response.json() == before
    assert datetime.fromisoformat(response.json()["updated_at"]) == PAST


# --- Delete ---------------------------------------------------------------------------


def test_delete_removes_the_incident(api_client: TestClient) -> None:
    created = _create(api_client)
    url = f"{BASE_URL}/{created['id']}"

    response = api_client.delete(url)

    assert response.status_code == 204
    assert response.content == b""
    assert api_client.get(url).status_code == 404
    assert _list(api_client)["total"] == 0


def test_delete_protected_returns_409_and_keeps_the_row(
    api_client: TestClient, db_session: Session
) -> None:
    incident = _insert(db_session, is_protected=True)
    url = f"{BASE_URL}/{incident.id}"

    response = api_client.delete(url)

    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "incident_protected"
    assert error["request_id"]
    assert api_client.get(url).json()["is_protected"] is True


def test_patch_cannot_unprotect_an_incident(api_client: TestClient, db_session: Session) -> None:
    incident = _insert(db_session, is_protected=True)
    url = f"{BASE_URL}/{incident.id}"

    response = api_client.patch(url, json={"is_protected": False})

    assert response.status_code == 422
    assert api_client.delete(url).status_code == 409


# --- Errors ---------------------------------------------------------------------------


@pytest.mark.parametrize("method", ["get", "patch", "delete"])
def test_unknown_id_returns_404_envelope(api_client: TestClient, method: str) -> None:
    kwargs: dict[str, Any] = {"json": {"title": "Renamed"}} if method == "patch" else {}

    response = api_client.request(method.upper(), f"{BASE_URL}/{uuid.uuid4()}", **kwargs)

    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "incident_not_found"
    assert error["request_id"]


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        pytest.param({**VALID_PAYLOAD, "severity": "catastrophic"}, "body.severity", id="enum"),
        pytest.param({**VALID_PAYLOAD, "title": "   "}, "body.title", id="blank-title"),
        pytest.param(
            {**VALID_PAYLOAD, "resolved_at": PAST.isoformat()},
            "body.resolved_at",
            id="unknown-field",
        ),
    ],
)
def test_create_with_bad_payload_returns_422_and_writes_nothing(
    api_client: TestClient, payload: dict[str, Any], field: str
) -> None:
    response = api_client.post(BASE_URL, json=payload)

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert field in [detail["field"] for detail in error["details"]]
    assert _list(api_client)["total"] == 0


def test_patch_with_bad_enum_returns_422_and_keeps_the_row(
    api_client: TestClient, db_session: Session
) -> None:
    incident = _insert(db_session)
    url = f"{BASE_URL}/{incident.id}"

    response = api_client.patch(url, json={"status": "closed"})

    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == "body.status"
    assert api_client.get(url).json()["status"] == "open"
