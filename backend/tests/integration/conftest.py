"""Fixtures for tests against a real PostgreSQL.

They run only when ``TEST_DATABASE_URL`` is set. If it is set but the database is
unreachable, the tests fail instead of skipping, so CI cannot pass by accident.

The database must already be migrated (``alembic upgrade head``); these fixtures never
create or drop tables.
"""

import os
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, func, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.main import create_app
from app.models import Incident
from tests.conftest import make_settings


@pytest.fixture(scope="session")
def test_database_url() -> str:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set")
    return url


@pytest.fixture
def db_client(test_database_url: str) -> Iterator[TestClient]:
    """App wired to the real engine, with no transaction wrapping. Used by ``/ready``."""
    # The context manager runs the lifespan, so the engine is disposed afterwards.
    with TestClient(create_app(make_settings(database_url=test_database_url))) as client:
        yield client


@pytest.fixture(scope="session")
def test_engine(test_database_url: str) -> Iterator[Engine]:
    engine = create_engine(test_database_url)
    yield engine

    # Every test rolls back, so nothing may survive the suite.
    with engine.connect() as connection:
        leftover = connection.scalar(select(func.count()).select_from(Incident))
    engine.dispose()
    assert leftover == 0, f"{leftover} incident(s) leaked out of the test transactions"


@pytest.fixture
def db_session(test_engine: Engine) -> Iterator[Session]:
    """A session inside an outer transaction that is always rolled back (decision 7).

    ``create_savepoint`` turns the service's ``commit()`` into a SAVEPOINT release, so the
    code under test behaves as in production while the outer transaction stays open.

    Caveat: PostgreSQL's ``now()`` is the *transaction* start time, so every row written in
    one test gets the same ``created_at``/``updated_at``. Tests that need distinct
    timestamps set them explicitly.
    """
    with test_engine.connect() as connection:
        transaction = connection.begin()
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            session.close()
            transaction.rollback()


@pytest.fixture
def api_client(test_database_url: str, db_session: Session) -> Iterator[TestClient]:
    """App whose requests all share ``db_session``, so their writes are rolled back."""
    app = create_app(make_settings(database_url=test_database_url))
    app.dependency_overrides[get_db] = lambda: db_session
    with TestClient(app) as client:
        yield client
