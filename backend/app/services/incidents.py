"""Incident use cases. Framework-agnostic: no FastAPI imports."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import IncidentNotFoundError, IncidentProtectedError
from app.models.incident import Incident, IncidentSeverity, IncidentStatus
from app.schemas.incidents import IncidentCreate, IncidentUpdate


def next_resolved_at(
    current_status: IncidentStatus,
    new_status: IncidentStatus,
    current_resolved_at: datetime | None,
    now: datetime,
) -> datetime | None:
    """Return the ``resolved_at`` value after a status change.

    - Moving to ``resolved`` sets it to ``now``.
    - ``resolved`` -> ``resolved`` keeps the original timestamp.
    - Any other target status (reopening) clears it.
    """
    if new_status is not IncidentStatus.RESOLVED:
        return None
    if current_status is IncidentStatus.RESOLVED and current_resolved_at is not None:
        return current_resolved_at
    return now


class IncidentService:
    """Owns the unit of work: it commits and refreshes, routers never touch the session."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, data: IncidentCreate) -> Incident:
        incident = Incident(**data.model_dump())
        self._session.add(incident)
        self._session.commit()
        self._session.refresh(incident)
        return incident

    def get(self, incident_id: uuid.UUID) -> Incident:
        incident = self._session.get(Incident, incident_id)
        if incident is None:
            raise IncidentNotFoundError()
        return incident

    def update(self, incident_id: uuid.UUID, data: IncidentUpdate) -> Incident:
        incident = self.get(incident_id)
        changes = data.model_dump(exclude_unset=True)
        if not changes:
            return incident

        if "status" in changes:
            incident.resolved_at = next_resolved_at(
                current_status=incident.status,
                new_status=changes["status"],
                current_resolved_at=incident.resolved_at,
                now=datetime.now(UTC),
            )
        for field, value in changes.items():
            setattr(incident, field, value)

        self._session.commit()
        self._session.refresh(incident)
        return incident

    def delete(self, incident_id: uuid.UUID) -> None:
        """Delete permanently. Protected incidents (the sample history) are refused."""
        incident = self.get(incident_id)
        if incident.is_protected:
            raise IncidentProtectedError()
        self._session.delete(incident)
        self._session.commit()

    # Defined last: inside the class body, the name `list` refers to this method once it
    # exists, so a later signature annotated with `list[...]` would break.
    def list(
        self,
        *,
        status: IncidentStatus | None = None,
        severity: IncidentSeverity | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Incident], int]:
        """Return one page, newest first, and the total number of matching incidents."""
        filters = []
        if status is not None:
            filters.append(Incident.status == status)
        if severity is not None:
            filters.append(Incident.severity == severity)

        # Same filters for both queries, so `total` always matches the page.
        total = self._session.scalar(select(func.count()).select_from(Incident).where(*filters))
        items = self._session.scalars(
            select(Incident)
            .where(*filters)
            .order_by(Incident.created_at.desc(), Incident.id.desc())
            .limit(limit)
            .offset(offset)
        ).all()
        return list(items), total or 0
