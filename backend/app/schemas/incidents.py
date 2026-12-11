"""Request and response schemas for the incident management API."""

import uuid
from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator

from app.models.incident import IncidentSeverity, IncidentStatus

# Whitespace is stripped before the length check, so "   " fails min_length.
Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=3, max_length=200)
]
Description = Annotated[
    str, StringConstraints(strip_whitespace=True,
                           min_length=1, max_length=10_000)
]
AffectedService = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]


class _InputModel(BaseModel):
    """Base for client payloads: unknown fields (e.g. ``resolved_at``) are a 422."""

    model_config = ConfigDict(extra="forbid")


class IncidentCreate(_InputModel):
    title: Title
    description: Description
    severity: IncidentSeverity
    affected_service: AffectedService


class IncidentUpdate(_InputModel):
    """Partial update. Only fields present in the body are applied (``exclude_unset``)."""

    title: Title | None = None
    description: Description | None = None
    severity: IncidentSeverity | None = None
    status: IncidentStatus | None = None
    affected_service: AffectedService | None = None

    # Defaults are not validated, so this only rejects a null the client sent explicitly.
    @field_validator("*", mode="before")
    @classmethod
    def _reject_explicit_null(cls, value: Any) -> Any:
        if value is None:
            raise ValueError("Field cannot be null.")
        return value


class IncidentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str
    severity: IncidentSeverity
    status: IncidentStatus
    affected_service: str
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None


class IncidentPage(BaseModel):
    items: list[IncidentRead]
    total: int
    limit: int
    offset: int
