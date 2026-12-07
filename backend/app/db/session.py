"""Engine creation and per-request database sessions."""

from collections.abc import Iterator

from fastapi import Request
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.core.config import Settings


def create_db_engine(settings: Settings) -> Engine:
    """Build the engine. No connection is opened until it is first used."""
    return create_engine(
        settings.database_url.get_secret_value(),
        # Replace pooled connections that died, e.g. after a database restart.
        pool_pre_ping=True,
        # Without a timeout, an unreachable database can hang a request.
        connect_args={"connect_timeout": settings.database_connect_timeout},
    )


def get_db(request: Request) -> Iterator[Session]:
    """FastAPI dependency: one session per request, always closed. Callers commit explicitly."""
    with Session(request.app.state.db_engine) as session:
        yield session
