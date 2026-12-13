"""Response model for the application info endpoint."""

from pydantic import BaseModel


class InfoResponse(BaseModel):
    name: str
    version: str
    environment: str
