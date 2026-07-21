"""
FastAPI Security Middleware
===========================
Production-ready security middleware collection for FastAPI applications.

Components:
- SecurityHeadersMiddleware  : Adds OWASP-recommended security headers to every response
- RequestIDMiddleware        : Assigns unique trace IDs to every request
- RateLimitingSetup          : slowapi-based rate limiting (per-IP and per-user)
- SQL injection prevention   : Parameterized query helpers
- Input sanitization helpers : HTML sanitization, filename sanitization

Usage:
    from app.security_middleware import setup_security
    setup_security(app)
"""

from __future__ import annotations

import html
import logging
import os
import re
import secrets
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Optional

import bleach
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address
from sqlalchemy import text
from sqlalchemy.orm import Session
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Rate Limiting
# ---------------------------------------------------------------------------


def get_rate_limit_key(request: Request) -> str:
    """
    Key function for rate limiter.

    Priority:
    1. Authenticated user ID (prevents one user's abuse from affecting others on shared IPs)
    2. IP address (for anonymous requests)

    The user_id is expected to be set on request.state by an auth middleware
    that runs before the rate limiter.
    """
    user_id: Optional[int] = getattr(request.state, "user_id", None)
    if user_id is not None:
        return f"user:{user_id}"
    client_host = request.client.host if request.client else "unknown"
    return f"ip:{client_host}"


# Limiter instance — import this in your routers and apply @limiter.limit()
limiter = Limiter(
    key_func=get_rate_limit_key,
    # For multi-instance deployments, use Redis:
    # storage_uri="redis://redis-host:6379",
    default_limits=["1000/hour"],  # Fallback limit for any decorated endpoint
)


def setup_rate_limiting(app: FastAPI) -> None:
    """Attach the rate limiter to the FastAPI application."""
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    app.add_middleware(SlowAPIMiddleware)
    logger.info("Rate limiting middleware enabled")


# Rate limit presets — use these in your route decorators
RATE_LIMIT_AUTH = "5/minute"        # Login, register, password reset
RATE_LIMIT_STRICT = "20/minute"     # Sensitive operations
RATE_LIMIT_STANDARD = "100/minute"  # Normal API endpoints
RATE_LIMIT_GENEROUS = "500/minute"  # Read-heavy public endpoints


# ---------------------------------------------------------------------------
# Security Headers Middleware
# ---------------------------------------------------------------------------


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Adds OWASP-recommended security headers to every HTTP response.

    Headers added:
    - X-Content-Type-Options    : Prevents MIME-type sniffing
    - X-Frame-Options           : Prevents clickjacking via iframes
    - Strict-Transport-Security : Forces HTTPS connections
    - Content-Security-Policy   : Controls resource loading origins
    - Referrer-Policy           : Limits referrer header leakage
    - Permissions-Policy        : Restricts browser feature access
    - Cache-Control             : Prevents caching of sensitive API responses
    
    Headers removed:
    - Server                    : Hides server software identity
    - X-Powered-By              : Hides framework identity
    """

    HEADERS_TO_REMOVE = ("Server", "X-Powered-By")

    def __init__(self, app: FastAPI, csp_report_uri: Optional[str] = None) -> None:
        super().__init__(app)
        self._csp_report_uri = csp_report_uri

    def _build_csp(self) -> str:
        """
        Build Content-Security-Policy header value.
        
        Customize these directives for your application's actual resource origins.
        Using 'unsafe-inline' or 'unsafe-eval' weakens CSP significantly — avoid if possible.
        """
        directives = [
            "default-src 'self'",
            "script-src 'self'",
            "style-src 'self' 'unsafe-inline'",   # Needed for many CSS frameworks
            "img-src 'self' data: https:",          # Allow data: URIs and any HTTPS images
            "font-src 'self' https://fonts.gstatic.com",
            "connect-src 'self'",                   # XHR/Fetch/WebSocket sources
            "media-src 'self'",
            "object-src 'none'",                    # Block Flash, Silverlight, etc.
            "frame-ancestors 'none'",               # No iframes (stricter than X-Frame-Options)
            "base-uri 'self'",                      # Prevent base tag injection
            "form-action 'self'",                   # Forms may only submit to same origin
        ]
        if self._csp_report_uri:
            directives.append(f"report-uri {self._csp_report_uri}")
        return "; ".join(directives)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response: Response = await call_next(request)

        # Prevent MIME sniffing — forces browser to use declared Content-Type
        response.headers["X-Content-Type-Options"] = "nosniff"

        # Clickjacking protection — prevents embedding in iframes
        response.headers["X-Frame-Options"] = "DENY"

        # Force HTTPS for 2 years; include all subdomains; submit to preload list
        response.headers["Strict-Transport-Security"] = (
            "max-age=63072000; includeSubDomains; preload"
        )

        # Content Security Policy
        response.headers["Content-Security-Policy"] = self._build_csp()

        # Limit referrer information sent to external sites
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # Restrict browser features this app uses
        response.headers["Permissions-Policy"] = (
            "geolocation=(), microphone=(), camera=(), "
            "payment=(), usb=(), interest-cohort=()"
        )

        # API responses should never be cached by intermediaries
        # Client-side caching is controlled per-endpoint via Cache-Control headers
        if "Cache-Control" not in response.headers:
            response.headers["Cache-Control"] = "no-store"

        # Remove headers that expose implementation details
        for header in self.HEADERS_TO_REMOVE:
            response.headers.pop(header, None)

        return response


# ---------------------------------------------------------------------------
# Request ID Middleware
# ---------------------------------------------------------------------------


class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Assigns a unique UUID to every request for distributed tracing.

    The request ID is:
    - Read from the incoming X-Request-ID header (if present — for forwarded IDs)
    - Generated freshly if not present
    - Attached to request.state.request_id
    - Echoed back in the response X-Request-ID header

    Use request.state.request_id in your route handlers and audit logs to correlate
    all log lines from a single request.
    """

    REQUEST_ID_HEADER = "X-Request-ID"
    _UUID_PATTERN = re.compile(
        r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
        re.IGNORECASE
    )

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        incoming_id = request.headers.get(self.REQUEST_ID_HEADER, "")

        # Only trust incoming IDs that are valid UUIDs — reject arbitrary strings
        if self._UUID_PATTERN.match(incoming_id):
            request_id = incoming_id
        else:
            request_id = str(uuid.uuid4())

        request.state.request_id = request_id

        response: Response = await call_next(request)
        response.headers[self.REQUEST_ID_HEADER] = request_id
        return response


# ---------------------------------------------------------------------------
# Request Timing Middleware
# ---------------------------------------------------------------------------


class RequestTimingMiddleware(BaseHTTPMiddleware):
    """
    Measures and logs the duration of every request.
    Adds X-Process-Time header to responses (useful for performance monitoring).
    Logs slow requests (>1 second) at WARNING level.
    """

    SLOW_REQUEST_THRESHOLD_SECONDS = 1.0

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start_time = time.perf_counter()
        response: Response = await call_next(request)
        duration = time.perf_counter() - start_time

        response.headers["X-Process-Time"] = f"{duration:.4f}"

        log_args = {
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "duration_s": round(duration, 4),
            "request_id": getattr(request.state, "request_id", None),
        }

        if duration > self.SLOW_REQUEST_THRESHOLD_SECONDS:
            logger.warning("Slow request detected: %s", log_args)
        else:
            logger.debug("Request completed: %s", log_args)

        return response


# ---------------------------------------------------------------------------
# SQL Injection Prevention Helpers
# ---------------------------------------------------------------------------


def safe_text_query(sql: str, params: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    """
    Wrap a raw SQL string in SQLAlchemy's text() with bound parameters.

    Example:
        stmt, params = safe_text_query(
            "SELECT id, email FROM users WHERE email = :email AND active = :active",
            {"email": user_email, "active": True}
        )
        results = db.execute(stmt, params).fetchall()

    IMPORTANT: The SQL string itself must be a string literal — never build it
    dynamically using f-strings or string concatenation. Only the VALUES in params
    may be dynamic.
    """
    return text(sql), params


def validate_column_name(column: str, allowed: set[str]) -> str:
    """
    Safely validate a user-supplied column name against an allowlist.

    Column names cannot be parameterized in SQL (only values can be), so we
    must allowlist them explicitly before using them in ORDER BY, GROUP BY, etc.

    Example:
        sort_col = validate_column_name(request_sort, {"created_at", "username", "email"})
        query = db.query(User).order_by(text(f"users.{sort_col} DESC"))
    """
    if column not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid column '{column}'. Allowed: {sorted(allowed)}"
        )
    return column


def paginate(
    query: Any,
    page: int = 1,
    page_size: int = 20,
    max_page_size: int = 100
) -> Any:
    """
    Apply safe pagination to a SQLAlchemy query.
    Clamps page_size to max_page_size to prevent DoS via large LIMIT values.
    """
    page = max(1, page)
    page_size = min(max(1, page_size), max_page_size)
    offset = (page - 1) * page_size
    return query.offset(offset).limit(page_size)


# ---------------------------------------------------------------------------
# Input Sanitization Helpers
# ---------------------------------------------------------------------------


# Tags allowed when storing user-generated HTML (blog posts, comments, etc.)
_ALLOWED_TAGS = [
    "p", "br", "b", "i", "em", "strong", "a",
    "ul", "ol", "li", "h1", "h2", "h3", "h4",
    "blockquote", "code", "pre",
]
_ALLOWED_ATTRIBUTES: dict[str, list[str]] = {
    "a": ["href", "title", "rel"],
}
_ALLOWED_PROTOCOLS = ["http", "https", "mailto"]


def sanitize_html(raw: str, strip_all: bool = False) -> str:
    """
    Remove unsafe HTML from user input using bleach.

    Args:
        raw:       Raw HTML string from user
        strip_all: If True, strip ALL HTML tags (plain text only). Use for names,
                   titles, etc. If False, allow safe subset for rich content.

    Returns:
        Sanitized string safe to store and render.
    """
    if strip_all:
        return bleach.clean(raw, tags=[], strip=True)
    return bleach.clean(
        raw,
        tags=_ALLOWED_TAGS,
        attributes=_ALLOWED_ATTRIBUTES,
        protocols=_ALLOWED_PROTOCOLS,
        strip=True,
        strip_comments=True,
    )


def escape_plain_text(text_input: str) -> str:
    """
    HTML-escape a plain-text string for safe inclusion in HTML responses.
    Use this instead of sanitize_html when you know the input should be plain text.
    """
    return html.escape(text_input, quote=True)


_PATH_TRAVERSAL_PATTERN = re.compile(r'[/\\]|\.\.')
_SAFE_FILENAME_PATTERN = re.compile(r'^[a-zA-Z0-9._-]+$')


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a user-supplied filename.

    - Rejects path traversal sequences (../, ..\, etc.)
    - Rejects filenames with directory separators
    - Allows only safe characters: alphanumeric, dots, underscores, hyphens
    - Generates a safe random name if sanitization produces an empty string

    Returns:
        A safe filename string (no directory component).
    """
    # Extract just the base filename, discard any directory components
    basename = Path(filename).name

    if _PATH_TRAVERSAL_PATTERN.search(basename):
        raise ValueError(f"Filename '{filename}' contains path traversal sequences")

    if not _SAFE_FILENAME_PATTERN.match(basename):
        # Generate random safe name, preserving extension if valid
        ext = Path(basename).suffix
        safe_ext = ext if re.match(r'^\.[a-zA-Z0-9]+$', ext) else ""
        return f"{secrets.token_hex(16)}{safe_ext}"

    return basename


def sanitize_redirect_url(url: str, allowed_hosts: set[str]) -> str:
    """
    Validate a redirect URL to prevent open redirect vulnerabilities.

    Open redirect: attacker sends users to /login?next=https://evil.com
    Application redirects to evil.com after login → phishing opportunity.

    Only allows relative URLs or URLs whose host is in the allowlist.
    """
    from urllib.parse import urlparse

    if not url:
        return "/"

    parsed = urlparse(url)

    # Relative URLs are always safe
    if not parsed.scheme and not parsed.netloc:
        # Extra check: reject protocol-relative URLs like //evil.com
        if url.startswith("//"):
            return "/"
        return url

    if parsed.netloc in allowed_hosts:
        return url

    logger.warning("Blocked open redirect attempt to: %s", url)
    return "/"


# ---------------------------------------------------------------------------
# Application Setup
# ---------------------------------------------------------------------------


def setup_security(app: FastAPI, csp_report_uri: Optional[str] = None) -> None:
    """
    Apply all security middleware to a FastAPI application.

    Call this once in your app factory, before adding routes.

    Args:
        app:            The FastAPI application instance
        csp_report_uri: Optional URI for CSP violation reports
                        (e.g., "https://csp-report.myapp.com/report")
    """
    # Order matters! Middleware is executed in reverse registration order.
    # RequestTimingMiddleware wraps everything (outermost)
    # RequestIDMiddleware runs next (so ID is available for all inner middleware)
    # SecurityHeadersMiddleware runs last (closest to the response)

    app.add_middleware(RequestTimingMiddleware)
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(
        SecurityHeadersMiddleware,
        csp_report_uri=csp_report_uri
    )
    setup_rate_limiting(app)

    logger.info("Security middleware stack initialized")


# Example of full application setup:
#
# from fastapi import FastAPI
# from app.security_middleware import setup_security, limiter, RATE_LIMIT_AUTH
#
# app = FastAPI()
# setup_security(app)
#
# @app.post("/auth/login")
# @limiter.limit(RATE_LIMIT_AUTH)
# async def login(request: Request, ...):
#     ...
