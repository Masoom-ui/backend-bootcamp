"""
code-refs/phase-04-fastapi/main.py

Complete FastAPI application demonstrating production patterns:
- Lifespan events (startup/shutdown)
- Router imports with prefix and tags
- Custom middleware (timing, request ID, logging)
- Global exception handlers
- CORS configuration
- Pydantic settings
- Well-commented throughout

Run with:
    uvicorn code_refs.phase_04_fastapi.main:app --reload
    
    Or from the code-refs/phase-04-fastapi directory:
    uvicorn main:app --reload
"""

from __future__ import annotations

import logging
import time
import traceback
import uuid
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

# ---------------------------------------------------------------------------
# Logging configuration
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)

logger = logging.getLogger("app")

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "FastAPI Production Demo"
    app_version: str = "1.0.0"
    environment: str = "development"
    debug: bool = False

    # Security
    secret_key: str = "change-this-to-a-real-secret-key-in-production-min32"

    # CORS
    allowed_origins: list[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
    ]

    # Rate limiting (placeholder — real implementation uses Redis)
    rate_limit_requests: int = 100
    rate_limit_window_seconds: int = 60


def get_settings() -> Settings:
    """Return the settings instance. Use @lru_cache in production."""
    return Settings()


settings = get_settings()

# ---------------------------------------------------------------------------
# Custom Exceptions
# ---------------------------------------------------------------------------


class AppException(Exception):
    """Base exception for all application-level errors."""

    def __init__(self, message: str, status_code: int = 500) -> None:
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class ResourceNotFoundError(AppException):
    """Raised when a requested resource does not exist."""

    def __init__(self, resource: str, identifier: int | str) -> None:
        self.resource = resource
        self.identifier = identifier
        super().__init__(
            message=f"{resource} with identifier '{identifier}' was not found.",
            status_code=404,
        )


class PermissionDeniedError(AppException):
    """Raised when the caller lacks permission for an operation."""

    def __init__(self, action: str) -> None:
        super().__init__(
            message=f"You do not have permission to perform: {action}",
            status_code=403,
        )


class ConflictError(AppException):
    """Raised when a resource conflict exists (e.g., duplicate email)."""

    def __init__(self, message: str) -> None:
        super().__init__(message=message, status_code=409)


# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Assigns a unique request ID to every request."""

    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response


class TimingMiddleware(BaseHTTPMiddleware):
    """Adds request processing time to every response header."""

    async def dispatch(self, request: Request, call_next) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000
        response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
        return response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Logs every request and its outcome with timing."""

    async def dispatch(self, request: Request, call_next) -> Response:
        start = time.perf_counter()
        request_id = getattr(request.state, "request_id", "unknown")

        logger.info(
            "→ %s %s (id=%s, ip=%s)",
            request.method,
            request.url.path,
            request_id,
            request.client.host if request.client else "unknown",
        )

        response = await call_next(request)

        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "← %s %s → %d in %.0fms (id=%s)",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
            request_id,
        )

        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Adds security headers to all responses."""

    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)

        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # Only add HSTS on HTTPS
        if request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains; preload"
            )

        return response


# ---------------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application startup and shutdown logic.

    Code before 'yield' runs once at startup.
    Code after 'yield' runs once at shutdown (guaranteed).
    """
    logger.info("=" * 50)
    logger.info("Starting %s v%s", settings.app_name, settings.app_version)
    logger.info("Environment: %s", settings.environment)
    logger.info("=" * 50)

    # ---- Startup: Initialise resources ----

    # In a real app, you would:
    # 1. Create async DB engine and connection pool
    # 2. Connect to Redis
    # 3. Load ML models
    # 4. Start background job schedulers

    # Store shared state on app.state for access in routes
    app.state.startup_time = time.time()

    logger.info("All resources initialised — ready to serve requests")

    yield  # ← Application runs here

    # ---- Shutdown: Clean up resources ----
    logger.info("Shutting down...")

    # In a real app, you would:
    # 1. Close DB connection pool: await engine.dispose()
    # 2. Close Redis: await redis.aclose()
    # 3. Stop schedulers

    uptime_seconds = time.time() - app.state.startup_time
    logger.info("Server ran for %.0f seconds. Goodbye.", uptime_seconds)


# ---------------------------------------------------------------------------
# Application Factory
# ---------------------------------------------------------------------------


def create_app() -> FastAPI:
    """
    Factory function that creates and configures the FastAPI application.

    Using a factory makes it easy to create multiple instances with different
    configurations (e.g., for testing).
    """
    # Only expose docs in non-production environments
    is_production = settings.environment == "production"

    _app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Production-grade FastAPI demonstration.\n\n"
            "## Authentication\n"
            "Most endpoints require a Bearer token in the `Authorization` header.\n\n"
            "## Versioning\n"
            "All endpoints are prefixed with `/api/v1`."
        ),
        lifespan=lifespan,
        docs_url=None if is_production else "/docs",
        redoc_url=None if is_production else "/redoc",
        openapi_url=None if is_production else "/openapi.json",
    )

    # ---- Register Middleware (last added = outermost)
    # Order: SecurityHeaders → RequestLogging → TimingMiddleware → RequestID → CORS → route

    _app.add_middleware(SecurityHeadersMiddleware)
    _app.add_middleware(RequestLoggingMiddleware)
    _app.add_middleware(TimingMiddleware)
    _app.add_middleware(RequestIDMiddleware)
    _app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-Process-Time-Ms"],
        max_age=600,
    )

    # ---- Register Exception Handlers
    _register_exception_handlers(_app)

    # ---- Register Routers
    _register_routers(_app)

    return _app


def _register_exception_handlers(app: FastAPI) -> None:
    """Register all global exception handlers."""

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        """Transform Pydantic's 422 validation errors into a cleaner format."""
        errors = []
        for error in exc.errors():
            field_path = ".".join(
                str(loc) for loc in error["loc"] if loc not in ("body", "query", "path")
            )
            errors.append(
                {
                    "field": field_path or "body",
                    "type": error["type"],
                    "message": error["msg"],
                }
            )

        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "type": "https://errors.example.com/validation-error",
                "title": "Validation Error",
                "status": 422,
                "detail": "The request contains invalid data.",
                "errors": errors,
            },
        )

    @app.exception_handler(ResourceNotFoundError)
    async def not_found_handler(
        request: Request,
        exc: ResourceNotFoundError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={
                "type": "https://errors.example.com/not-found",
                "title": f"{exc.resource} Not Found",
                "status": 404,
                "detail": exc.message,
                "instance": str(request.url.path),
            },
        )

    @app.exception_handler(PermissionDeniedError)
    async def permission_denied_handler(
        request: Request,
        exc: PermissionDeniedError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={
                "type": "https://errors.example.com/forbidden",
                "title": "Forbidden",
                "status": 403,
                "detail": exc.message,
            },
        )

    @app.exception_handler(ConflictError)
    async def conflict_handler(
        request: Request,
        exc: ConflictError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={
                "type": "https://errors.example.com/conflict",
                "title": "Conflict",
                "status": 409,
                "detail": exc.message,
            },
        )

    @app.exception_handler(AppException)
    async def app_exception_handler(
        request: Request,
        exc: AppException,
    ) -> JSONResponse:
        """Catch any AppException not handled by a more specific handler."""
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "type": "https://errors.example.com/error",
                "title": "Error",
                "status": exc.status_code,
                "detail": exc.message,
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request,
        exc: Exception,
    ) -> JSONResponse:
        """
        Catch-all for unhandled exceptions.
        Logs full traceback server-side, returns generic message to client.
        """
        request_id = getattr(request.state, "request_id", "unknown")

        logger.error(
            "UNHANDLED EXCEPTION — %s %s (id=%s)\n%s",
            request.method,
            request.url.path,
            request_id,
            traceback.format_exc(),
        )

        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "type": "https://errors.example.com/internal-error",
                "title": "Internal Server Error",
                "status": 500,
                "detail": "An unexpected error occurred. Please try again.",
                "request_id": request_id,
            },
        )


def _register_routers(app: FastAPI) -> None:
    """Import and register all routers."""
    # Import inline to avoid circular imports
    # In a real project these would be top-level imports
    try:
        from .routers import users  # type: ignore[import-not-found]

        app.include_router(
            users.router,
            prefix="/api/v1/users",
            tags=["Users"],
        )
    except ImportError:
        logger.warning("users router not found — skipping")


# ---------------------------------------------------------------------------
# Application Instance
# ---------------------------------------------------------------------------

app = create_app()


# ---------------------------------------------------------------------------
# Base Routes (not in a router — top-level utility endpoints)
# ---------------------------------------------------------------------------


@app.get("/", include_in_schema=False)
async def root() -> dict[str, str]:
    return {
        "message": f"Welcome to {settings.app_name}",
        "docs": "/docs",
        "version": settings.app_version,
    }


@app.get(
    "/health",
    tags=["System"],
    summary="Health check",
    description="Returns the health status of the application. Used by load balancers.",
)
async def health_check(request: Request) -> dict[str, str | float]:
    uptime = time.time() - getattr(request.app.state, "startup_time", time.time())
    return {
        "status": "healthy",
        "version": settings.app_version,
        "environment": settings.environment,
        "uptime_seconds": round(uptime, 2),
    }


@app.get(
    "/ready",
    tags=["System"],
    summary="Readiness check",
    description="Returns whether the application is ready to serve traffic (all dependencies connected).",
)
async def readiness_check() -> dict[str, str]:
    # In a real app, check: db.ping(), redis.ping(), etc.
    return {"status": "ready"}
