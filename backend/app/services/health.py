"""Readiness checks. Framework-agnostic: no FastAPI imports."""

import logging

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class HealthService:
    def __init__(self, session: Session) -> None:
        self._session = session

    def is_database_ready(self) -> bool:
        """Run ``SELECT 1``. Failures are logged here and never propagate to the caller."""
        try:
            self._session.execute(text("SELECT 1"))
        except SQLAlchemyError:
            logger.exception("Database readiness check failed")
            return False
        return True
