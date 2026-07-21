"""
error_handlers.py — Global FastAPI Exception Handlers

Registers exception handlers that convert application exceptions into
consistent, structured HTTP error responses.

All error responses follow the same JSON shape:
{
    "error": {
        "code": "MACHINE_READABLE_CODE",
        "message": "Human-readable description",
        "details": {...}  // optional, for validation errors and context
    },
    "request_id": "uuid-for-log-correlation"
}

Registration:
    from app.core.error_handlers import register_exception_handlers
    register_exception_handlers(app)
"""

from __future__ import annotations

import logging
import traceback
import uuid
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .exceptions import AppError, RateLimitError

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Error Response Builder
# ---------------------------------------------------------------------------


def build_error_response(
    request: Request,
    status_code: int,
    error_code: str,
    message: str,
    details: dict[str, Any] | None = None,
    request_id: str | None = None,
) -> JSONResponse:
    """
    Construct a standardised error JSON response.

    Args:
        request:     The incoming FastAPI request (used to extract request_id).
        status_code: HTTP status code.
        error_code:  Machine-readable error identifier.
        message:     Human-readable description.
        details:     Optional additional context.
        request_id:  Correlation ID for log tracing.

    Returns:
        JSONResponse with the standard error body.
    """
    # Prefer request_id from request state (set by middleware), fall back to new UUID
    rid = request_id or getattr(request.state, "request_id", None) or str(uuid.uuid4())

    body: dict[str, Any] = {
        "error": {
            "code": error_code,
            "message": message,
        },
        "request_id": rid,
    }

    if details:
        body["error"]["details"] = details

    return JSONResponse(status_code=status_code, content=body)


# ---------------------------------------------------------------------------
# Handler: AppError (our custom exception hierarchy)
# ---------------------------------------------------------------------------


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    """
    Handle all exceptions derived from AppError.

    Logs at the appropriate level based on exc.log_level and returns
    a structured error response.
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))

    log_extra = {
        "request_id": request_id,
        "error_code": exc.error_code,
        "status_code": exc.status_code,
        "path": str(request.url),
        "method": request.method,
    }

    if exc.log_level == "error":
        logger.error(
            "AppError: %s | %s | %s",
            exc.error_code,
            exc.message,
            exc.details,
            extra=log_extra,
        )
    elif exc.log_level == "warning":
        logger.warning(
            "AppError: %s | %s",
            exc.error_code,
            exc.message,
            extra=log_extra,
        )
    else:
        logger.info("AppError: %s | %s", exc.error_code, exc.message, extra=log_extra)

    response = build_error_response(
        request=request,
        status_code=exc.status_code,
        error_code=exc.error_code,
        message=exc.message,
        details=exc.details if exc.details else None,
        request_id=request_id,
    )

    # For rate limit errors, add Retry-After header
    if isinstance(exc, RateLimitError):
        response.headers["Retry-After"] = str(exc.retry_after)

    return response


# ---------------------------------------------------------------------------
# Handler: Starlette/FastAPI HTTPException
# ---------------------------------------------------------------------------


async def http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    """
    Handle FastAPI/Starlette's built-in HTTPException.

    Converts to the standard error response shape.
    Commonly raised by Depends() failures, 404 from APIRouter, etc.
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))

    # Map status codes to machine-readable codes
    code_map = {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
        408: "REQUEST_TIMEOUT",
        409: "CONFLICT",
        413: "PAYLOAD_TOO_LARGE",
        415: "UNSUPPORTED_MEDIA_TYPE",
        422: "UNPROCESSABLE_ENTITY",
        429: "RATE_LIMITED",
        500: "INTERNAL_SERVER_ERROR",
        502: "BAD_GATEWAY",
        503: "SERVICE_UNAVAILABLE",
    }

    error_code = code_map.get(exc.status_code, f"HTTP_{exc.status_code}")
    message = exc.detail if isinstance(exc.detail, str) else str(exc.detail)

    if exc.status_code >= 500:
        logger.error(
            "HTTP %d: %s | path=%s",
            exc.status_code,
            message,
            request.url,
            extra={"request_id": request_id},
        )
    else:
        logger.info(
            "HTTP %d: %s | path=%s",
            exc.status_code,
            message,
            request.url,
            extra={"request_id": request_id},
        )

    headers = getattr(exc, "headers", None) or {}
    response = build_error_response(
        request=request,
        status_code=exc.status_code,
        error_code=error_code,
        message=message,
        request_id=request_id,
    )
    response.headers.update(headers)
    return response


# ---------------------------------------------------------------------------
# Handler: RequestValidationError (Pydantic validation failures)
# ---------------------------------------------------------------------------


async def request_validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """
    Handle Pydantic validation errors (422 Unprocessable Entity).

    Converts Pydantic's error format into our standard shape with
    field-level error details.

    Response body example:
    {
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "Request validation failed",
            "details": {
                "errors": [
                    {"field": "email", "message": "value is not a valid email address"},
                    {"field": "password", "message": "ensure this value has at least 8 characters"}
                ]
            }
        },
        "request_id": "..."
    }
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))

    # Format Pydantic errors into human-readable field errors
    field_errors = []
    for error in exc.errors():
        loc = error.get("loc", [])
        # loc is a tuple like ('body', 'email') — skip 'body'/'query'/'path' prefix
        field_parts = [str(part) for part in loc if str(part) not in ("body", "query", "path")]
        field = ".".join(field_parts) if field_parts else "unknown"

        field_errors.append({
            "field": field,
            "message": error.get("msg", "Invalid value"),
            "type": error.get("type", "validation_error"),
        })

    logger.info(
        "Validation error on %s %s: %d field(s)",
        request.method,
        request.url.path,
        len(field_errors),
        extra={"request_id": request_id},
    )

    return build_error_response(
        request=request,
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        error_code="VALIDATION_ERROR",
        message="Request validation failed",
        details={"errors": field_errors},
        request_id=request_id,
    )


# ---------------------------------------------------------------------------
# Handler: Unhandled Exception (fallback)
# ---------------------------------------------------------------------------


async def unhandled_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """
    Catch-all handler for unhandled exceptions.

    Logs the full stack trace and returns a generic 500 response.
    NEVER expose internal error details to the client in production.
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))

    logger.error(
        "Unhandled exception: %s | path=%s | method=%s\n%s",
        type(exc).__name__,
        request.url,
        request.method,
        traceback.format_exc(),
        extra={"request_id": request_id},
    )

    # In production: report to Sentry or similar
    # try:
    #     import sentry_sdk
    #     sentry_sdk.capture_exception(exc)
    # except Exception:
    #     pass

    return build_error_response(
        request=request,
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        error_code="INTERNAL_SERVER_ERROR",
        message="An unexpected error occurred. Please try again later.",
        # IMPORTANT: do NOT include exc details in production response
        request_id=request_id,
    )


# ---------------------------------------------------------------------------
# Request ID Middleware
# ---------------------------------------------------------------------------


from starlette.middleware.base import BaseHTTPMiddleware


class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Middleware that assigns a unique ID to every request.

    The ID is:
    - Stored in request.state.request_id (available to handlers and services)
    - Added to the response as X-Request-ID header (for client-side tracing)
    - Included in all error responses

    If the client sends an X-Request-ID header, that value is used instead
    of generating a new one (allows end-to-end request tracing).
    """

    async def dispatch(self, request: Request, call_next):
        # Use client-provided ID or generate a new one
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id

        response = await call_next(request)

        # Echo request ID back in response header
        response.headers["X-Request-ID"] = request_id
        return response


# ---------------------------------------------------------------------------
# Registration Helper
# ---------------------------------------------------------------------------


def register_exception_handlers(app: FastAPI) -> None:
    """
    Register all exception handlers on a FastAPI application.

    Call this once during application setup:

        from app.core.error_handlers import register_exception_handlers, RequestIDMiddleware
        register_exception_handlers(app)
        app.add_middleware(RequestIDMiddleware)

    Order matters: more specific exceptions must be registered before
    more general ones. FastAPI checks handlers in registration order.
    """
    # Our custom exceptions
    app.add_exception_handler(AppError, app_error_handler)  # type: ignore[arg-type]

    # Pydantic validation errors (422)
    app.add_exception_handler(RequestValidationError, request_validation_error_handler)

    # Built-in HTTP exceptions (404, 401, etc.)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)

    # Catch-all for any unhandled Python exceptions → 500
    app.add_exception_handler(Exception, unhandled_exception_handler)

    logger.info("Exception handlers registered")


# ---------------------------------------------------------------------------
# Example: main.py integration
# ---------------------------------------------------------------------------

# from contextlib import asynccontextmanager
# from fastapi import FastAPI
# from app.core.error_handlers import register_exception_handlers, RequestIDMiddleware
#
# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     yield
#
# app = FastAPI(lifespan=lifespan)
#
# # Order matters: middleware first, then exception handlers
# app.add_middleware(RequestIDMiddleware)
# register_exception_handlers(app)
#
# # Now exceptions from routes produce structured responses:
# #
# # UserNotFoundError → HTTP 404 {"error": {"code": "USER_NOT_FOUND", ...}}
# # DuplicateEmailError → HTTP 409 {"error": {"code": "DUPLICATE_EMAIL", ...}}
# # Pydantic error → HTTP 422 {"error": {"code": "VALIDATION_ERROR", "details": {"errors": [...]}}}
# # Unhandled → HTTP 500 {"error": {"code": "INTERNAL_SERVER_ERROR", ...}}
