"""Domain error base class and global exception handlers producing the error envelope."""

import logging
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.request_id import REQUEST_ID_HEADER
from app.schemas.errors import ErrorDetail, ErrorResponse, FieldError

logger = logging.getLogger(__name__)

_HTTP_ERROR_CODES = {
    HTTPStatus.NOT_FOUND: ("not_found", "The requested resource was not found."),
    HTTPStatus.METHOD_NOT_ALLOWED: (
        "method_not_allowed",
        "The HTTP method is not allowed for this resource.",
    ),
}


class AppError(Exception):
    """Base class for domain errors. Subclasses set a stable code, message and status."""

    status_code: int = 500
    code: str = "app_error"
    message: str = "An unexpected error occurred."

    def __init__(
        self,
        message: str | None = None,
        *,
        code: str | None = None,
        status_code: int | None = None,
    ) -> None:
        self.message = message or self.message
        self.code = code or self.code
        self.status_code = status_code or self.status_code
        super().__init__(self.message)


class IncidentNotFoundError(AppError):
    status_code = 404
    code = "incident_not_found"
    message = "The requested incident was not found."


class IncidentProtectedError(AppError):
    """409, not 403: the refusal comes from the incident's state, not from who is asking."""

    status_code = 409
    code = "incident_protected"
    message = "This incident is protected sample data and cannot be deleted."


def _error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    headers: dict[str, str] | None = None,
    details: list[FieldError] | None = None,
) -> JSONResponse:
    # The 500 handler runs outside RequestIdMiddleware, where the ContextVar is already reset,
    # so the ID is read from request.state, which lives in the ASGI scope.
    request_id = getattr(request.state, "request_id", None)
    body = ErrorResponse(
        error=ErrorDetail(code=code, message=message, request_id=request_id, details=details)
    )
    # Only `details` is dropped when empty, so `request_id: null` keeps its current shape.
    exclude = {"error": {"details"}} if details is None else None
    return JSONResponse(
        status_code=status_code, content=body.model_dump(exclude=exclude), headers=headers
    )


async def _handle_app_error(request: Request, exc: AppError) -> JSONResponse:
    return _error_response(request, exc.status_code, exc.code, exc.message)


async def _handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    code, message = _HTTP_ERROR_CODES.get(
        exc.status_code, ("http_error", "The request could not be processed.")
    )
    # Keep protocol headers such as `Allow`, but never forward exc.detail to the client.
    return _error_response(request, exc.status_code, code, message, dict(exc.headers or {}))


async def _handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    # exc.errors() also carries `input` and `ctx`, which can echo submitted values,
    # so only the location and the message are copied.
    details = [
        FieldError(field=".".join(str(part) for part in error["loc"]), message=error["msg"])
        for error in exc.errors()
    ]
    return _error_response(
        request, 422, "validation_error", "The request is invalid.", details=details
    )


async def _handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    logger.error("unhandled exception", exc_info=exc)
    # This response is sent by ServerErrorMiddleware, outside RequestIdMiddleware, so the
    # middleware cannot add the header and it is set here.
    request_id = getattr(request.state, "request_id", None)
    headers = {REQUEST_ID_HEADER: request_id} if request_id else None
    return _error_response(
        request, 500, "internal_error", "An internal error occurred.", headers=headers
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _handle_app_error)
    app.add_exception_handler(StarletteHTTPException, _handle_http_exception)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(Exception, _handle_unexpected_error)
