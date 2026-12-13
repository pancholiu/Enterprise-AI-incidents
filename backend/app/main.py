"""Application factory and ASGI entry point (``uvicorn app.main:app``)."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import health
from app.api.v1.router import api_v1_router
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.request_id import REQUEST_ID_HEADER, RequestIdMiddleware
from app.db.session import create_db_engine


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the FastAPI app. Tests pass their own settings; production reads the environment."""
    settings = settings or get_settings()
    configure_logging(settings.log_level)

    # One engine per app. It connects lazily, so the app boots even if the database is down.
    db_engine = create_db_engine(settings)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
        yield
        db_engine.dispose()

    docs_url, redoc_url, openapi_url = (
        ("/docs", "/redoc", "/openapi.json") if settings.docs_enabled else (None, None, None)
    )
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url=docs_url,
        redoc_url=redoc_url,
        openapi_url=openapi_url,
        lifespan=lifespan,
    )
    app.state.db_engine = db_engine

    # Endpoints receive settings via Depends(get_settings), so point that at this instance.
    app.dependency_overrides[get_settings] = lambda: settings

    # Middleware added last is outermost: RequestIdMiddleware wraps CORS so even preflight
    # responses get a request ID and an access log line.
    # Origins are explicit (validated in Settings, no wildcard) and no credentials are used yet.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", REQUEST_ID_HEADER],
        expose_headers=[REQUEST_ID_HEADER],
    )
    app.add_middleware(RequestIdMiddleware)

    register_exception_handlers(app)

    app.include_router(health.router)
    app.include_router(api_v1_router)
    return app


app = create_app()
