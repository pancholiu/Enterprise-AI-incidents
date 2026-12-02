"""Application info endpoint."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.schemas.info import InfoResponse

router = APIRouter(tags=["info"])


@router.get("/info", response_model=InfoResponse)
def get_info(settings: Annotated[Settings, Depends(get_settings)]) -> InfoResponse:
    return InfoResponse(
        name=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
    )
