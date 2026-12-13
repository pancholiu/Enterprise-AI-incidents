"""Incident ORM model and its enumerated values."""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, Enum, String, Text, false, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class IncidentSeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class IncidentStatus(StrEnum):
    OPEN = "open"
    INVESTIGATING = "investigating"
    RESOLVED = "resolved"


def _string_enum(enum_cls: type[StrEnum], name: str) -> Enum:
    """VARCHAR + named CHECK constraint instead of a native PostgreSQL ENUM type.

    ``values_callable`` stores the lowercase values ("open"), not the member names ("OPEN").
    ``name`` becomes ``ck_incidents_<name>`` through the naming convention.
    """
    return Enum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=20,
        values_callable=lambda members: [member.value for member in members],
    )


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    severity: Mapped[IncidentSeverity] = mapped_column(
        _string_enum(IncidentSeverity, "severity"), index=True
    )
    status: Mapped[IncidentStatus] = mapped_column(
        _string_enum(IncidentStatus, "status"),
        default=IncidentStatus.OPEN,
        server_default=IncidentStatus.OPEN.value,
        index=True,
    )
    affected_service: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Protected incidents (the seeded sample history) can be read and updated but never deleted.
    # Set only by the seed script: the API schemas do not accept it.
    is_protected: Mapped[bool] = mapped_column(default=False, server_default=false())

    def __repr__(self) -> str:
        return f"Incident(id={self.id!s}, status={self.status.value!r})"
