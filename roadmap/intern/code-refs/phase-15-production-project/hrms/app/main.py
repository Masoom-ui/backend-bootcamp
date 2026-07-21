"""
FastAPI application entry point.

This file is the heart of the application. It wires together:
  - The FastAPI application instance with metadata
  - Lifespan (startup/shutdown logic)
  - All routers
  - Middleware stack
  - Global exception handlers

WHY lifespan instead of @app.on_event?
  lifespan is the modern approach (FastAPI 0.93+). It uses a single
  async context manager, making startup/shutdown logic easy to read
  and test. The old @app.on_event("startup") decorator is deprecated.
"""
from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from typing import AsyncGenerator

import structlog
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import get_settings
from app.core.database import engine
from app.core.logging import configure_logging
from app.core.redis import close_redis, init_redis
from app.models.base import Base
from app.routers import (
    attendance,
    auth,
    departments,
    documents,
    health,
    leave,
    notifications,
    projects,
    users,
)

settings = get_settings()
logger = structlog.get_logger(__name__)


# ─── Lifespan ──────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan handler.

    Everything before `yield` runs on startup.
    Everything after `yield` runs on shutdown.

    WHY store resources on app.state?
      app.state is the FastAPI-idiomatic way to share application-level
      resources (like connection pools) across requests without using
      global variables. Dependencies can access it via `request.app.state`.
    """
    # ── Startup ──────────────────────────────────────────────────────────────
    configure_logging(settings.log_level)
    logger.info("hrms_starting", environment=settings.app_env, version=settings.app_version)

    # Initialize Redis connection pool
    app.state.redis = await init_redis(settings)
    logger.info("redis_connected")

    # Verify database connectivity (don't create tables here — use Alembic)
    async with engine.connect() as conn:
        await conn.execute(__import__("sqlalchemy").text("SELECT 1"))
    logger.info("database_connected")

    logger.info("hrms_ready")
    yield

    # ── Shutdown ──────────────────────────────────────────────────────────────
    logger.info("hrms_shutting_down")
    await close_redis(app.state.redis)
    await engine.dispose()
    logger.info("hrms_stopped")


# ─── Application Factory ───────────────────────────────────────────────────────

def create_app() -> FastAPI:
    """
    Application factory.

    Using a factory function (instead of a module-level `app = FastAPI(...)`)
    makes it easier to create multiple app instances for testing.
    """
    application = FastAPI(
        title="HRMS — Enterprise HR Management System",
        description="""
Complete HR management platform covering:
- Authentication with JWT and refresh token rotation
- Role-based access control (RBAC)
- Leave management and approval workflows
- Attendance tracking
- Project and task management
- Document management
- Real-time notifications
        """,
        version=settings.app_version,
        docs_url="/docs" if settings.debug else None,        # Disable Swagger in production
        redoc_url="/redoc" if settings.debug else None,
        openapi_url="/openapi.json" if settings.debug else None,
        lifespan=lifespan,
    )

    _register_middleware(application)
    _register_routers(application)
    _register_exception_handlers(application)

    if settings.prometheus_enabled:
        _register_metrics(application)

    return application


# ─── Middleware ────────────────────────────────────────────────────────────────

def _register_middleware(app: FastAPI) -> None:
    """
    Register middleware in reverse order.

    FastAPI middleware runs in LIFO order (last registered = first to run).
    We register in reverse priority so the first-registered middleware
    is the outermost wrapper.

    Middleware execution order (request):
      SecurityHeaders → RequestID → RequestLogging → RateLimiting → CORS → Route Handler

    Middleware execution order (response — reversed):
      Route Handler → CORS → RateLimiting → RequestLogging → RequestID → SecurityHeaders
    """

    # CORS — must be registered before security headers middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        expose_headers=["X-Request-ID", "X-RateLimit-Limit", "X-RateLimit-Remaining"],
    )

    # Request ID — attach a UUID to every request for log correlation
    app.add_middleware(BaseHTTPMiddleware, dispatch=_request_id_middleware)

    # Structured request logging
    app.add_middleware(BaseHTTPMiddleware, dispatch=_request_logging_middleware)

    # Security headers — add HSTS, X-Frame-Options, etc.
    app.add_middleware(BaseHTTPMiddleware, dispatch=_security_headers_middleware)


async def _request_id_middleware(request: Request, call_next):
    """
    Attach a unique request ID to every request.

    The ID is:
    1. Used as a structlog context variable (all logs within this request include it)
    2. Returned in the X-Request-ID response header (for client-side debugging)
    3. Checked from the incoming X-Request-ID header first (allows clients to set their own)
    """
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    structlog.contextvars.bind_contextvars(request_id=request_id)

    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id

    structlog.contextvars.clear_contextvars()
    return response


async def _request_logging_middleware(request: Request, call_next):
    """Log every request with method, path, status code, and duration."""
    import time

    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000

    log = logger.bind(
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        duration_ms=round(duration_ms, 2),
        client_ip=request.client.host if request.client else None,
    )

    if response.status_code >= 500:
        log.error("request_error")
    elif response.status_code >= 400:
        log.warning("request_client_error")
    else:
        log.info("request_ok")

    return response


async def _security_headers_middleware(request: Request, call_next):
    """
    Add security headers to every response.

    These headers instruct the browser on how to handle the response safely.
    They defend against XSS, clickjacking, and MIME sniffing attacks.
    """
    response = await call_next(request)

    # Prevent embedding in iframes (clickjacking protection)
    response.headers["X-Frame-Options"] = "DENY"

    # Prevent MIME type sniffing
    response.headers["X-Content-Type-Options"] = "nosniff"

    # Control referrer information sent with requests
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

    # Permissions policy — disable browser features we don't need
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"

    # Content Security Policy — only in production (breaks Swagger in dev)
    if not settings.debug:
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self'; "
            "img-src 'self' data: https:; "
            "font-src 'self'; "
            "object-src 'none'; "
            "frame-ancestors 'none';"
        )

    # HSTS — tell browsers to always use HTTPS (only in production)
    if settings.app_env == "production":
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains; preload"
        )

    return response


# ─── Routers ───────────────────────────────────────────────────────────────────

def _register_routers(app: FastAPI) -> None:
    """Register all API routers with their prefixes and tags."""
    API_PREFIX = "/api/v1"

    app.include_router(health.router)                                       # /health, /health/ready
    app.include_router(auth.router, prefix=f"{API_PREFIX}/auth", tags=["Authentication"])
    app.include_router(users.router, prefix=f"{API_PREFIX}/users", tags=["Users"])
    app.include_router(departments.router, prefix=f"{API_PREFIX}/departments", tags=["Departments"])
    app.include_router(leave.router, prefix=f"{API_PREFIX}/leave", tags=["Leave Management"])
    app.include_router(attendance.router, prefix=f"{API_PREFIX}/attendance", tags=["Attendance"])
    app.include_router(projects.router, prefix=f"{API_PREFIX}/projects", tags=["Projects"])
    app.include_router(documents.router, prefix=f"{API_PREFIX}/documents", tags=["Documents"])
    app.include_router(notifications.router, prefix=f"{API_PREFIX}/notifications", tags=["Notifications"])


# ─── Exception Handlers ────────────────────────────────────────────────────────

def _register_exception_handlers(app: FastAPI) -> None:
    """
    Register global exception handlers.

    WHY global handlers instead of try/except in each route?
      Global handlers ensure consistent error response format across the
      entire API. Without them, unhandled exceptions return HTML error
      pages or inconsistent JSON structures.
    """

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """Convert Pydantic validation errors to a consistent format."""
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"detail": exc.errors(), "code": "VALIDATION_ERROR"},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        """
        Catch-all for unexpected exceptions.

        In production, return a generic error (don't leak stack traces).
        Log the full exception for debugging.
        """
        logger.exception(
            "unhandled_exception",
            exc_type=type(exc).__name__,
            path=request.url.path,
            method=request.method,
        )

        if settings.debug:
            raise exc  # Re-raise in development so we see the traceback

        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "detail": "An unexpected error occurred.",
                "code": "INTERNAL_ERROR",
            },
        )


# ─── Metrics ──────────────────────────────────────────────────────────────────

def _register_metrics(app: FastAPI) -> None:
    """
    Register Prometheus metrics endpoint.

    prometheus-fastapi-instrumentator automatically tracks:
    - http_requests_total (counter by method, path, status)
    - http_request_duration_seconds (histogram)
    - http_requests_in_progress (gauge)
    """
    instrumentator = Instrumentator(
        should_group_status_codes=False,
        excluded_handlers=["/health", "/metrics"],
    )
    instrumentator.instrument(app).expose(app, endpoint="/metrics")


# ─── App Instance ──────────────────────────────────────────────────────────────

app = create_app()
