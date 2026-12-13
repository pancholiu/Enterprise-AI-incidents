import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
from pydantic import ValidationError

from app.models.incident import Incident, IncidentSeverity, IncidentStatus
from app.schemas.incidents import IncidentCreate, IncidentPage, IncidentRead, IncidentUpdate


def _valid_create(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "title": "Database connection pool exhausted",
        "description": "Checkout service returns 500s under load.",
        "severity": "high",
        "affected_service": "checkout-api",
    }
    payload.update(overrides)
    return payload


def _error_fields(exc: ValidationError) -> set[str]:
    return {".".join(str(part) for part in error["loc"]) for error in exc.errors()}


# --- IncidentCreate -------------------------------------------------------------------


def test_create_accepts_valid_payload_and_parses_enum() -> None:
    incident = IncidentCreate.model_validate(_valid_create())

    assert incident.severity is IncidentSeverity.HIGH


def test_create_strips_surrounding_whitespace() -> None:
    incident = IncidentCreate.model_validate(_valid_create(title="  Disk full  "))

    assert incident.title == "Disk full"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("title", "x" * 3),
        ("title", "x" * 200),
        ("description", "x"),
        ("description", "x" * 10_000),
        ("affected_service", "x"),
        ("affected_service", "x" * 100),
    ],
)
def test_create_accepts_values_at_the_limits(field: str, value: str) -> None:
    IncidentCreate.model_validate(_valid_create(**{field: value}))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("title", "x" * 2),
        ("title", "x" * 201),
        ("description", ""),
        ("description", "x" * 10_001),
        ("affected_service", ""),
        ("affected_service", "x" * 101),
    ],
)
def test_create_rejects_values_outside_the_limits(field: str, value: str) -> None:
    with pytest.raises(ValidationError) as exc_info:
        IncidentCreate.model_validate(_valid_create(**{field: value}))

    assert _error_fields(exc_info.value) == {field}


@pytest.mark.parametrize("field", ["title", "description", "affected_service"])
def test_create_rejects_whitespace_only_strings(field: str) -> None:
    with pytest.raises(ValidationError) as exc_info:
        IncidentCreate.model_validate(_valid_create(**{field: "   \t\n "}))

    assert _error_fields(exc_info.value) == {field}


@pytest.mark.parametrize("severity", ["critical", "HIGH", "", 1])
def test_create_rejects_invalid_severity(severity: Any) -> None:
    with pytest.raises(ValidationError) as exc_info:
        IncidentCreate.model_validate(_valid_create(severity=severity))

    assert _error_fields(exc_info.value) == {"severity"}


@pytest.mark.parametrize("field", ["status", "resolved_at", "is_protected", "id", "unexpected"])
def test_create_rejects_unknown_or_server_owned_fields(field: str) -> None:
    with pytest.raises(ValidationError) as exc_info:
        IncidentCreate.model_validate(_valid_create(**{field: "anything"}))

    assert _error_fields(exc_info.value) == {field}


@pytest.mark.parametrize("field", ["title", "description", "severity", "affected_service"])
def test_create_requires_every_field(field: str) -> None:
    payload = _valid_create()
    del payload[field]

    with pytest.raises(ValidationError) as exc_info:
        IncidentCreate.model_validate(payload)

    assert _error_fields(exc_info.value) == {field}


# --- IncidentUpdate -------------------------------------------------------------------


def test_update_empty_body_is_valid_and_sets_nothing() -> None:
    update = IncidentUpdate.model_validate({})

    assert update.model_dump(exclude_unset=True) == {}


def test_update_only_reports_fields_that_were_sent() -> None:
    update = IncidentUpdate.model_validate({"status": "resolved"})

    assert update.model_dump(exclude_unset=True) == {"status": IncidentStatus.RESOLVED}


@pytest.mark.parametrize(
    "field", ["title", "description", "severity", "status", "affected_service"]
)
def test_update_rejects_explicit_null(field: str) -> None:
    with pytest.raises(ValidationError) as exc_info:
        IncidentUpdate.model_validate({field: None})

    assert _error_fields(exc_info.value) == {field}


def test_update_applies_the_same_string_rules_as_create() -> None:
    with pytest.raises(ValidationError) as exc_info:
        IncidentUpdate.model_validate({"title": "   ", "affected_service": "x" * 101})

    assert _error_fields(exc_info.value) == {"title", "affected_service"}


@pytest.mark.parametrize("status", ["closed", "RESOLVED", ""])
def test_update_rejects_invalid_status(status: str) -> None:
    with pytest.raises(ValidationError) as exc_info:
        IncidentUpdate.model_validate({"status": status})

    assert _error_fields(exc_info.value) == {"status"}


@pytest.mark.parametrize("field", ["resolved_at", "created_at", "is_protected", "id", "unexpected"])
def test_update_rejects_unknown_or_server_owned_fields(field: str) -> None:
    with pytest.raises(ValidationError) as exc_info:
        IncidentUpdate.model_validate({field: "anything"})

    assert _error_fields(exc_info.value) == {field}


# --- IncidentRead / IncidentPage ------------------------------------------------------


def _orm_incident() -> Incident:
    now = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
    return Incident(
        id=uuid.uuid4(),
        title="Disk full",
        description="Log volume at 100%.",
        severity=IncidentSeverity.MEDIUM,
        status=IncidentStatus.OPEN,
        affected_service="logging",
        created_at=now,
        updated_at=now,
        resolved_at=None,
        is_protected=False,
    )


def test_read_builds_from_orm_object() -> None:
    orm = _orm_incident()

    incident = IncidentRead.model_validate(orm)

    assert incident.id == orm.id
    assert incident.status is IncidentStatus.OPEN
    assert incident.resolved_at is None
    assert incident.is_protected is False


def test_read_serializes_enums_as_lowercase_values() -> None:
    data = IncidentRead.model_validate(_orm_incident()).model_dump(mode="json")

    assert data["severity"] == "medium"
    assert data["status"] == "open"
    assert data["resolved_at"] is None


def test_page_wraps_items_with_pagination_metadata() -> None:
    page = IncidentPage(
        items=[IncidentRead.model_validate(_orm_incident())], total=1, limit=20, offset=0
    )

    assert set(page.model_dump()) == {"items", "total", "limit", "offset"}
