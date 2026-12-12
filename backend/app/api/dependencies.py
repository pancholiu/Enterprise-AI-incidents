"""Shared FastAPI dependencies."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.health import HealthService
from app.services.incidents import IncidentService


def get_health_service(session: Annotated[Session, Depends(get_db)]) -> HealthService:
    return HealthService(session)


def get_incident_service(session: Annotated[Session, Depends(get_db)]) -> IncidentService:
    return IncidentService(session)
