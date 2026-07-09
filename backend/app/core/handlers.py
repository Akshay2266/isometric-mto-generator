"""Global exception handlers.

Registering these on the FastAPI app guarantees the API's error contract:
every failure — whether an expected :class:`AppException` or a completely
unexpected one — is serialised as an :class:`ErrorResponse`. Raw stack traces
never reach the client.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.exceptions import AppException
from app.models.common import ErrorResponse
from app.models.responses import FieldError, ValidationErrorResponse

logger = logging.getLogger(__name__)


def _to_response(status_code: int, code: str, message: str, detail: str | None = None) -> JSONResponse:
    payload = ErrorResponse(code=code, message=message, detail=detail)
    return JSONResponse(status_code=status_code, content=payload.model_dump())


def register_exception_handlers(app: FastAPI) -> None:
    """Attach application-wide exception handlers to ``app``."""

    @app.exception_handler(AppException)
    async def handle_app_exception(_: Request, exc: AppException) -> JSONResponse:
        # Expected, classified error — log at WARNING and return its contract.
        logger.warning("Handled %s: %s", exc.code, exc.message)
        return _to_response(exc.status_code, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Malformed request body/params → our structured, per-field envelope,
        # so the error contract is uniform across the whole API.
        errors = [
            FieldError(
                field=".".join(str(part) for part in error["loc"] if part != "body"),
                message=error["msg"],
            )
            for error in exc.errors()
        ]
        payload = ValidationErrorResponse(errors=errors)
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=payload.model_dump(),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(_: Request, exc: Exception) -> JSONResponse:
        # Anything uncaught — log the full trace server-side, return a safe
        # generic message client-side (never leak internals).
        logger.exception("Unhandled exception: %s", exc)
        return _to_response(
            status_code=500,
            code="internal_error",
            message="An unexpected error occurred. Please try again.",
        )
