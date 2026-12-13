"""Aggregate router for version 1 of the business API."""

from fastapi import APIRouter

from app.api.v1 import incidents, info

API_V1_PREFIX = "/api/v1"

api_v1_router = APIRouter(prefix=API_V1_PREFIX)
api_v1_router.include_router(info.router)
api_v1_router.include_router(incidents.router)
