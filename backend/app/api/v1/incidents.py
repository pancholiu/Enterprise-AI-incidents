"""Incident management endpoints. Thin layer: validation in, schemas out, logic in the service."""

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import get_incident_service
from app.models.incident import IncidentSeverity, IncidentStatus
from app.schemas.errors import ErrorResponse
from app.schemas.incidents import IncidentCreate, IncidentPage, IncidentRead, IncidentUpdate
from app.services.incidents import IncidentService

# Replaces FastAPI's default `HTTPValidationError` in /docs, which does not match the envelope.
_NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorResponse, "description": "Incident not found"}
}
_INVALID: dict[int | str, dict[str, Any]] = {
    422: {"model": ErrorResponse, "description": "Validation error"}
}
_PROTECTED: dict[int | str, dict[str, Any]] = {
    409: {"model": ErrorResponse, "description": "Incident is protected and cannot be deleted"}
}

router = APIRouter(prefix="/incidents", tags=["incidents"])

Service = Annotated[IncidentService, Depends(get_incident_service)]


@router.post(
    "",
    status_code=201,
    response_model=IncidentRead,
    summary="Create an incident",
    responses=_INVALID,
)
def create_incident(data: IncidentCreate, service: Service) -> IncidentRead:
    return IncidentRead.model_validate(service.create(data))


@router.get(
    "",
    response_model=IncidentPage,
    summary="List incidents, newest first",
    responses=_INVALID,
)
def list_incidents(
    service: Service,
    status: Annotated[IncidentStatus | None, Query()] = None,
    severity: Annotated[IncidentSeverity | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> IncidentPage:
    items, total = service.list(status=status, severity=severity, limit=limit, offset=offset)
    return IncidentPage(
        items=[IncidentRead.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{incident_id}",
    response_model=IncidentRead,
    summary="Get an incident",
    responses={**_NOT_FOUND, **_INVALID},
)
def get_incident(incident_id: uuid.UUID, service: Service) -> IncidentRead:
    return IncidentRead.model_validate(service.get(incident_id))


@router.patch(
    "/{incident_id}",
    response_model=IncidentRead,
    summary="Update an incident",
    responses={**_NOT_FOUND, **_INVALID},
)
def update_incident(incident_id: uuid.UUID, data: IncidentUpdate, service: Service) -> IncidentRead:
    return IncidentRead.model_validate(service.update(incident_id, data))


# 204 makes FastAPI send no body.
@router.delete(
    "/{incident_id}",
    status_code=204,
    summary="Delete an incident permanently",
    responses={**_NOT_FOUND, **_PROTECTED, **_INVALID},
)
def delete_incident(incident_id: uuid.UUID, service: Service) -> None:
    service.delete(incident_id)
