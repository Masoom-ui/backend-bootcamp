"""
middleware.py
~~~~~~~~~~~~~
FastAPI middleware collection for observability.

Middleware stacks (register in this order in main.py):
    1. CorrelationIDMiddleware   – assign/propagate X-Request-ID
    2. RequestLoggingMiddleware  – log every request/response
    3. MetricsMiddleware         – Prometheus counters/histograms

Usage:
    from middleware import (
        CorrelationIDMiddleware,
        RequestLoggingMiddleware,
        MetricsMiddleware,
    )

    app = FastAPI()
    app.add_middleware(MetricsMiddleware)        # outermost (runs last)
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(CorrelationIDMiddleware)  # innermost (runs first)

Note: Starlette applies middleware in *reverse* order of registration.
      Add innermost middleware last so it processes the request first.
"""

from __future__ import annotations

import logging
import time
import uuid
from typing import Callable

from fastapi import Request, Response
from prometheus_client import Counter, Gauge, Histogram
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from logging_setup import request_id_var

logger = logging.getLogger(__name__)

# ── Sensitive paths that should not be logged in detail ───────────────────────
_REDACT_PATHS: frozenset[str] = frozenset({
    "/auth/login",
    "/auth/token",
    "/auth/refresh",
    "/users/password",
})

# ── Paths to exclude from access logs entirely (e.g. health checks) ───────────
_SKIP_LOG_PATHS: frozenset[str] = frozenset({
    "/health",
    "/health/live",
    "/health/ready",
    "/metrics",
    "/favicon.ico",
})


# ── Prometheus metric definitions ─────────────────────────────────────────────
# Define these at module level so they're singletons across the process.

HTTP_REQUESTS_TOTAL = Counter(
    name="http_requests_total",
    documentation="Total number of HTTP requests received",
    labelnames=["method", "path", "status_code"],
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    name="http_request_duration_seconds",
    documentation="HTTP request duration in seconds",
    labelnames=["method", "path"],
    # Buckets tuned for a typical API:
    # 1ms, 5ms, 10ms, 25ms, 50ms, 100ms, 250ms, 500ms, 1s, 2.5s, 5s
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)

HTTP_ACTIVE_REQUESTS = Gauge(
    name="http_active_requests",
    documentation="Number of HTTP requests currently being processed",
    labelnames=["method", "path"],
)

HTTP_REQUEST_SIZE_BYTES = Histogram(
    name="http_request_size_bytes",
    documentation="HTTP request body size in bytes",
    labelnames=["method", "path"],
    buckets=(64, 256, 1024, 4096, 16384, 65536, 262144, 1048576),
)

HTTP_RESPONSE_SIZE_BYTES = Histogram(
    name="http_response_size_bytes",
    documentation="HTTP response body size in bytes",
    labelnames=["method", "path", "status_code"],
    buckets=(64, 256, 1024, 4096, 16384, 65536, 262144, 1048576),
)


# ── 1. CorrelationIDMiddleware ─────────────────────────────────────────────────

class CorrelationIDMiddleware(BaseHTTPMiddleware):
    """
    Assign a unique correlation ID to every incoming request.

    Behaviour:
    - If the request already carries an ``X-Request-ID`` header,
      that value is used (so the caller can trace end-to-end).
    - Otherwise a new UUID4 is generated.
    - The ID is stored in:
        * ``request.state.correlation_id`` (for route handlers)
        * ``request_id_var`` context variable (for automatic log injection)
    - The ID is echoed back in the response ``X-Request-ID`` header.

    Args:
        app:      The ASGI application.
        header:   Header name to read/write. Default ``X-Request-ID``.
        id_length: Length of the generated UUID prefix when no ID is provided.
                   Full UUID = 36 chars; 8 chars is enough for log correlation.
    """

    def __init__(
        self,
        app: ASGIApp,
        header: str = "X-Request-ID",
        id_length: int = 8,
    ) -> None:
        super().__init__(app)
        self.header = header
        self.id_length = id_length

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Prefer caller-supplied ID so the chain can be correlated end-to-end
        correlation_id = (
            request.headers.get(self.header)
            or str(uuid.uuid4())[: self.id_length]
        )

        # Store for route handlers
        request.state.correlation_id = correlation_id

        # Set context variable — automatically injected into all log records
        # by RequestIDFilter in logging_setup.py
        token = request_id_var.set(correlation_id)
        try:
            response = await call_next(request)
        finally:
            request_id_var.reset(token)

        response.headers[self.header] = correlation_id
        return response


# ── 2. RequestLoggingMiddleware ────────────────────────────────────────────────

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Log every HTTP request and response with:
    - HTTP method and path
    - Response status code
    - Request duration in milliseconds
    - Client IP address
    - User-Agent header
    - Correlation ID (injected automatically via ContextVar filter)

    Paths listed in ``_SKIP_LOG_PATHS`` are silenced to reduce noise.
    Paths listed in ``_REDACT_PATHS`` are logged without query string.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        path = request.url.path

        # Skip noisy health / metrics endpoints
        if path in _SKIP_LOG_PATHS:
            return await call_next(request)

        start_time = time.monotonic()
        client_ip = self._get_client_ip(request)

        # Redact query parameters for sensitive paths
        display_path = path if path in _REDACT_PATHS else str(request.url.path)
        query = "" if path in _REDACT_PATHS else str(request.url.query)

        logger.info(
            "Request started: %s %s",
            request.method,
            display_path,
            extra={
                "http_method": request.method,
                "http_path": display_path,
                "http_query": query,
                "client_ip": client_ip,
                "user_agent": request.headers.get("user-agent", ""),
            },
        )

        status_code = 500  # Default — overwritten on successful response
        try:
            response = await call_next(request)
            status_code = response.status_code
        except Exception as exc:
            duration_ms = round((time.monotonic() - start_time) * 1000, 2)
            logger.error(
                "Request raised unhandled exception: %s %s — %s",
                request.method,
                display_path,
                type(exc).__name__,
                exc_info=True,
                extra={
                    "http_method": request.method,
                    "http_path": display_path,
                    "duration_ms": duration_ms,
                    "status_code": 500,
                },
            )
            raise

        duration_ms = round((time.monotonic() - start_time) * 1000, 2)

        # Choose log level based on status code
        if status_code >= 500:
            log_fn = logger.error
        elif status_code >= 400:
            log_fn = logger.warning
        else:
            log_fn = logger.info

        log_fn(
            "Request completed: %s %s → %d in %.2fms",
            request.method,
            display_path,
            status_code,
            duration_ms,
            extra={
                "http_method": request.method,
                "http_path": display_path,
                "status_code": status_code,
                "duration_ms": duration_ms,
            },
        )

        return response

    @staticmethod
    def _get_client_ip(request: Request) -> str:
        """Extract real client IP, respecting X-Forwarded-For from proxies."""
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            # X-Forwarded-For: client, proxy1, proxy2 — take the first (client)
            return forwarded_for.split(",")[0].strip()
        if request.client:
            return request.client.host
        return "unknown"


# ── 3. MetricsMiddleware ───────────────────────────────────────────────────────

class MetricsMiddleware(BaseHTTPMiddleware):
    """
    Prometheus metrics middleware.

    Records for every request:
    - ``http_requests_total``           — counter (method, path, status_code)
    - ``http_request_duration_seconds`` — histogram (method, path)
    - ``http_active_requests``          — gauge (method, path)
    - ``http_request_size_bytes``       — histogram (method, path)
    - ``http_response_size_bytes``      — histogram (method, path, status_code)

    Path normalisation:
    Paths with dynamic segments like ``/users/42`` are normalised to
    ``/users/{id}`` so that Prometheus doesn't create one label per user ID.
    Override ``_normalise_path`` if you need different behaviour.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        method = request.method
        raw_path = request.url.path
        path = self._normalise_path(raw_path)

        # Track in-flight requests
        HTTP_ACTIVE_REQUESTS.labels(method=method, path=path).inc()

        # Record request body size (from Content-Length header if present)
        content_length_str = request.headers.get("content-length", "0")
        try:
            request_size = int(content_length_str)
        except ValueError:
            request_size = 0
        if request_size > 0:
            HTTP_REQUEST_SIZE_BYTES.labels(method=method, path=path).observe(request_size)

        start_time = time.monotonic()
        status_code = 500

        try:
            response = await call_next(request)
            status_code = response.status_code
        finally:
            duration = time.monotonic() - start_time

            # Decrement active requests counter
            HTTP_ACTIVE_REQUESTS.labels(method=method, path=path).dec()

            # Increment request counter
            HTTP_REQUESTS_TOTAL.labels(
                method=method,
                path=path,
                status_code=str(status_code),
            ).inc()

            # Record duration
            HTTP_REQUEST_DURATION_SECONDS.labels(method=method, path=path).observe(duration)

        # Record response size
        response_size_str = response.headers.get("content-length", "0")
        try:
            response_size = int(response_size_str)
        except ValueError:
            response_size = 0
        if response_size > 0:
            HTTP_RESPONSE_SIZE_BYTES.labels(
                method=method,
                path=path,
                status_code=str(status_code),
            ).observe(response_size)

        return response

    @staticmethod
    def _normalise_path(path: str) -> str:
        """
        Normalise URL paths to prevent high-cardinality Prometheus labels.

        Examples:
            /users/42       → /users/{id}
            /orders/abc-123 → /orders/{id}
            /api/v1/users/42/orders/7 → /api/v1/users/{id}/orders/{id}
        """
        import re

        # Replace numeric segments
        path = re.sub(r"/\d+", "/{id}", path)
        # Replace UUID-like segments
        path = re.sub(
            r"/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
            "/{id}",
            path,
            flags=re.IGNORECASE,
        )
        return path
