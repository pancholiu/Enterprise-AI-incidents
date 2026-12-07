"""Unversioned probes: liveness (``/health``) and readiness (``/ready``)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.api.dependencies import get_health_service
from app.schemas.health import ReadinessChecks, ReadinessResponse
from app.services.health import HealthService

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    """Liveness: the process is up. Deliberately independent of the database."""
    return {"status": "ok"}


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    responses={503: {"model": ReadinessResponse,
                     "description": "Database unavailable"}},
)
def ready(
    response: Response,
    service: Annotated[HealthService, Depends(get_health_service)],
) -> ReadinessResponse:
    """Readiness: dependencies are reachable. The 503 uses the probe shape, not the envelope."""
    if service.is_database_ready():
        return ReadinessResponse(status="ready", checks=ReadinessChecks(database="ok"))

    response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return ReadinessResponse(status="not_ready", checks=ReadinessChecks(database="unavailable"))
