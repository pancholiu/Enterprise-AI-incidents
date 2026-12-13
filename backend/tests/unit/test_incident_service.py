"""``IncidentService`` without a database.

``next_resolved_at`` is tested directly, and the service runs on a fake session that only
implements what ``get`` and ``update`` call. The real queries are covered by the integration
tests against PostgreSQL.
"""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from app.core.errors import IncidentNotFoundError, IncidentProtectedError
from app.models.incident import Incident, IncidentSeverity, IncidentStatus
from app.schemas.incidents import IncidentUpdate
from app.services.incidents import IncidentService, next_resolved_at

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
EARLIER = NOW - timedelta(days=1)


class FakeSession:
    def __init__(self, *incidents: Incident) -> None:
        self._incidents = {incident.id: incident for incident in incidents}
        self.commits = 0
        self.deleted: list[Incident] = []

    def get(self, _model: type, incident_id: uuid.UUID) -> Incident | None:
        return self._incidents.get(incident_id)

    def delete(self, instance: Incident) -> None:
        self.deleted.append(instance)

    def commit(self) -> None:
        self.commits += 1

    def refresh(self, _instance: Any) -> None:
        return None


def _incident(
    status: IncidentStatus, resolved_at: datetime | None = None, *, is_protected: bool = False
) -> Incident:
    return Incident(
        id=uuid.uuid4(),
        title="Disk full",
        description="Log volume at 100%.",
        severity=IncidentSeverity.MEDIUM,
        status=status,
        affected_service="logging",
        created_at=EARLIER,
        updated_at=EARLIER,
        resolved_at=resolved_at,
        is_protected=is_protected,
    )


def _service(*incidents: Incident) -> tuple[IncidentService, FakeSession]:
    session = FakeSession(*incidents)
    return IncidentService(session), session  # type: ignore[arg-type]


# --- next_resolved_at -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("current_status", "new_status", "current_resolved_at", "expected"),
    [
        pytest.param(IncidentStatus.OPEN, IncidentStatus.RESOLVED, None, NOW, id="open-resolved"),
        pytest.param(
            IncidentStatus.INVESTIGATING,
            IncidentStatus.RESOLVED,
            None,
            NOW,
            id="investigating-resolved",
        ),
        pytest.param(
            IncidentStatus.RESOLVED,
            IncidentStatus.RESOLVED,
            EARLIER,
            EARLIER,
            id="resolved-resolved-keeps",
        ),
        pytest.param(
            IncidentStatus.RESOLVED,
            IncidentStatus.INVESTIGATING,
            EARLIER,
            None,
            id="resolved-investigating-clears",
        ),
        pytest.param(
            IncidentStatus.RESOLVED, IncidentStatus.OPEN, EARLIER, None, id="resolved-open-clears"
        ),
        pytest.param(
            IncidentStatus.INVESTIGATING, IncidentStatus.OPEN, None, None, id="investigating-open"
        ),
    ],
)
def test_next_resolved_at(
    current_status: IncidentStatus,
    new_status: IncidentStatus,
    current_resolved_at: datetime | None,
    expected: datetime | None,
) -> None:
    assert next_resolved_at(current_status, new_status, current_resolved_at, NOW) == expected


def test_next_resolved_at_repairs_a_resolved_incident_without_timestamp() -> None:
    assert next_resolved_at(IncidentStatus.RESOLVED, IncidentStatus.RESOLVED, None, NOW) == NOW


# --- get ------------------------------------------------------------------------------


def test_get_returns_existing_incident() -> None:
    incident = _incident(IncidentStatus.OPEN)
    service, _ = _service(incident)

    assert service.get(incident.id) is incident


def test_get_raises_domain_error_for_unknown_id() -> None:
    service, _ = _service()

    with pytest.raises(IncidentNotFoundError):
        service.get(uuid.uuid4())


# --- update ---------------------------------------------------------------------------


def test_update_to_resolved_sets_resolved_at() -> None:
    incident = _incident(IncidentStatus.OPEN)
    service, session = _service(incident)

    service.update(incident.id, IncidentUpdate(status=IncidentStatus.RESOLVED))

    assert incident.status is IncidentStatus.RESOLVED
    assert incident.resolved_at is not None
    assert incident.resolved_at.tzinfo is not None
    assert session.commits == 1


def test_update_resolved_to_resolved_keeps_resolved_at() -> None:
    incident = _incident(IncidentStatus.RESOLVED, resolved_at=EARLIER)
    service, _ = _service(incident)

    service.update(incident.id, IncidentUpdate(status=IncidentStatus.RESOLVED))

    assert incident.resolved_at == EARLIER


def test_update_reopening_clears_resolved_at() -> None:
    incident = _incident(IncidentStatus.RESOLVED, resolved_at=EARLIER)
    service, _ = _service(incident)

    service.update(incident.id, IncidentUpdate(status=IncidentStatus.INVESTIGATING))

    assert incident.status is IncidentStatus.INVESTIGATING
    assert incident.resolved_at is None


def test_update_without_status_leaves_resolved_at_alone() -> None:
    incident = _incident(IncidentStatus.RESOLVED, resolved_at=EARLIER)
    service, _ = _service(incident)

    service.update(incident.id, IncidentUpdate(title="Disk full on node 3"))

    assert incident.title == "Disk full on node 3"
    assert incident.resolved_at == EARLIER


def test_update_applies_only_fields_that_were_sent() -> None:
    incident = _incident(IncidentStatus.OPEN)
    service, _ = _service(incident)

    service.update(incident.id, IncidentUpdate.model_validate({"severity": "high"}))

    assert incident.severity is IncidentSeverity.HIGH
    assert incident.title == "Disk full"
    assert incident.affected_service == "logging"


def test_update_with_empty_body_is_a_no_op() -> None:
    incident = _incident(IncidentStatus.OPEN)
    service, session = _service(incident)

    result = service.update(incident.id, IncidentUpdate())

    assert result is incident
    assert session.commits == 0


def test_update_raises_domain_error_for_unknown_id() -> None:
    service, session = _service()

    with pytest.raises(IncidentNotFoundError):
        service.update(uuid.uuid4(), IncidentUpdate(status=IncidentStatus.RESOLVED))

    assert session.commits == 0


# --- delete ---------------------------------------------------------------------------


def test_delete_removes_and_commits() -> None:
    incident = _incident(IncidentStatus.OPEN)
    service, session = _service(incident)

    service.delete(incident.id)

    assert session.deleted == [incident]
    assert session.commits == 1


def test_delete_refuses_protected_incident() -> None:
    incident = _incident(IncidentStatus.RESOLVED, resolved_at=EARLIER, is_protected=True)
    service, session = _service(incident)

    with pytest.raises(IncidentProtectedError):
        service.delete(incident.id)

    assert session.deleted == []
    assert session.commits == 0


def test_delete_raises_domain_error_for_unknown_id() -> None:
    service, session = _service()

    with pytest.raises(IncidentNotFoundError):
        service.delete(uuid.uuid4())

    assert session.commits == 0
