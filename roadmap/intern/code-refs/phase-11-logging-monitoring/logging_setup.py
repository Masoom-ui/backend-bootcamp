"""
logging_setup.py
~~~~~~~~~~~~~~~~
Complete structured logging configuration for a FastAPI application.

Features:
- JSON-structured log output (production-ready)
- Pretty console output (development)
- Request ID injection via contextvars
- Logger factory function
- Environment-based configuration

Usage:
    from logging_setup import configure_logging, get_logger

    configure_logging()
    logger = get_logger(__name__)
    logger.info("Application started", env="production", version="1.0.0")
"""

from __future__ import annotations

import contextvars
import logging
import os
import sys
from typing import Any

# ── Context variable for request-scoped correlation IDs ────────────────────────
# Using contextvars ensures isolation between concurrent async requests.
# Each async task has its own copy of this variable.
request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "request_id",
    default="no-request-id",
)


# ── Context injection filter ───────────────────────────────────────────────────

class RequestIDFilter(logging.Filter):
    """
    Logging filter that injects the current request ID into every log record.

    This filter is attached to handlers so that all log entries automatically
    include the request_id without the caller needing to pass it explicitly.
    """

    def filter(self, record: logging.LogRecord) -> bool:  # noqa: A003
        record.request_id = request_id_var.get()
        return True


# ── Custom JSON formatter ──────────────────────────────────────────────────────

class JSONFormatter(logging.Formatter):
    """
    Formats log records as single-line JSON strings.

    Every log entry contains:
    - timestamp   : ISO 8601 string in UTC
    - level       : log level name (lower-cased)
    - message     : the log message
    - module      : logger name (usually __name__ of the caller)
    - line        : source line number
    - function    : calling function name
    - request_id  : correlation ID from contextvars (if set)
    - process_id  : OS process ID
    + any extra fields passed via `extra={...}` keyword argument

    Example output:
        {"timestamp":"2024-01-15T14:32:01.123Z","level":"info",
         "message":"User logged in","module":"app.auth","line":47,
         "function":"authenticate","request_id":"abc-12345","user_id":42}
    """

    def format(self, record: logging.LogRecord) -> str:
        import json
        import traceback

        data: dict[str, Any] = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z",
            "level": record.levelname.lower(),
            "message": record.getMessage(),
            "module": record.name,
            "line": record.lineno,
            "function": record.funcName,
            "request_id": getattr(record, "request_id", "no-request-id"),
            "process_id": record.process,
        }

        # Include exception traceback if present
        if record.exc_info:
            data["exception"] = self.formatException(record.exc_info)

        if record.exc_text:
            data["exception_text"] = record.exc_text

        if record.stack_info:
            data["stack_info"] = self.formatStack(record.stack_info)

        # Merge any extra fields from logger.info("msg", extra={"key": "val"})
        # Exclude standard LogRecord attributes to avoid duplication
        _standard_attrs = {
            "name", "msg", "args", "levelname", "levelno", "pathname",
            "filename", "module", "exc_info", "exc_text", "stack_info",
            "lineno", "funcName", "created", "msecs", "relativeCreated",
            "thread", "threadName", "processName", "process", "message",
            "taskName", "request_id",
        }
        for key, value in record.__dict__.items():
            if key not in _standard_attrs:
                data[key] = value

        return json.dumps(data, default=str, ensure_ascii=False)


# ── Human-readable formatter for development ──────────────────────────────────

class DevFormatter(logging.Formatter):
    """
    Colorized, human-readable formatter for local development.
    Only used when ENV != "production".
    """

    COLORS = {
        "DEBUG":    "\033[36m",   # Cyan
        "INFO":     "\033[32m",   # Green
        "WARNING":  "\033[33m",   # Yellow
        "ERROR":    "\033[31m",   # Red
        "CRITICAL": "\033[35m",   # Magenta
    }
    RESET = "\033[0m"

    def format(self, record: logging.LogRecord) -> str:
        color = self.COLORS.get(record.levelname, "")
        reset = self.RESET
        request_id = getattr(record, "request_id", "-------")

        # Format: HH:MM:SS | LEVEL    | [req-id] | module:line | message
        base = (
            f"{self.formatTime(record, '%H:%M:%S')} "
            f"| {color}{record.levelname:<8}{reset} "
            f"| [{request_id[:7]}] "
            f"| {record.name}:{record.lineno} "
            f"| {record.getMessage()}"
        )

        if record.exc_info:
            base += "\n" + self.formatException(record.exc_info)

        return base


# ── Main configuration function ────────────────────────────────────────────────

def configure_logging(
    level: str | None = None,
    json_logs: bool | None = None,
) -> None:
    """
    Configure application-wide logging.

    Call this ONCE at application startup, before any other imports
    that might trigger logging.

    Args:
        level:     Log level string. Defaults to LOG_LEVEL env var or "INFO".
        json_logs: If True, use JSON formatter. Defaults to True when
                   ENV=="production", False otherwise.

    Environment variables:
        LOG_LEVEL  : Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        ENV        : Application environment (development, staging, production)
    """
    env = os.getenv("ENV", "development")
    log_level_str = level or os.getenv("LOG_LEVEL", "INFO")
    log_level = getattr(logging, log_level_str.upper(), logging.INFO)

    use_json = json_logs if json_logs is not None else (env == "production")

    # Choose formatter
    formatter: logging.Formatter
    if use_json:
        formatter = JSONFormatter()
    else:
        formatter = DevFormatter()

    # Create console handler
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)
    handler.setFormatter(formatter)
    handler.addFilter(RequestIDFilter())

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Remove any existing handlers to avoid duplicate logs
    root_logger.handlers.clear()
    root_logger.addHandler(handler)

    # ── Silence noisy third-party loggers ──
    # These are verbose at DEBUG/INFO and rarely provide useful signal
    _noisy_loggers = [
        "uvicorn.access",       # Uvicorn request logs (we have our own middleware)
        "sqlalchemy.engine",    # Raw SQL queries
        "sqlalchemy.pool",      # Connection pool chatter
        "httpx",                # HTTP client debug logs
        "httpcore",             # Lower-level HTTP
        "asyncio",              # Event loop internals
        "multipart",            # Form parsing
        "passlib",              # Auth library
    ]
    for logger_name in _noisy_loggers:
        logging.getLogger(logger_name).setLevel(logging.WARNING)

    # But keep SQLAlchemy warnings
    logging.getLogger("sqlalchemy.exc").setLevel(logging.WARNING)


# ── Logger factory ─────────────────────────────────────────────────────────────

def get_logger(name: str) -> logging.Logger:
    """
    Get a named logger.

    Convenience wrapper around logging.getLogger().
    Always use this instead of logging.getLogger() directly so that
    future changes (e.g., switching to structlog) are centralized.

    Args:
        name: Logger name. Use __name__ from the calling module.

    Returns:
        Configured logging.Logger instance.

    Example:
        logger = get_logger(__name__)
        logger.info("Service started", extra={"port": 8000})
    """
    return logging.getLogger(name)


# ── Demonstration / manual testing ────────────────────────────────────────────

if __name__ == "__main__":
    # Demo: run this file directly to see log output

    print("=" * 60)
    print("  DEVELOPMENT MODE (colorized, human-readable)")
    print("=" * 60)
    os.environ["ENV"] = "development"
    os.environ["LOG_LEVEL"] = "DEBUG"
    configure_logging()

    logger = get_logger(__name__)

    logger.debug("Debug: cache lookup for user_id=42, result=MISS")
    logger.info("Info: User 42 authenticated successfully")
    logger.info("Info: Order created", extra={"order_id": 12345, "amount": 99.99})
    logger.warning("Warning: Disk usage at 78%% on server-1")
    logger.error("Error: Payment processing failed for order #12345")

    try:
        result = 1 / 0
    except ZeroDivisionError:
        logger.error("Error: Division by zero caught", exc_info=True)

    logger.critical("Critical: Database connection pool exhausted")

    print()
    print("=" * 60)
    print("  PRODUCTION MODE (JSON output)")
    print("=" * 60)
    os.environ["ENV"] = "production"
    configure_logging()

    logger2 = get_logger("app.auth")

    # Set a mock request ID
    token = request_id_var.set("req-abc-12345")

    logger2.info("User logged in", extra={"user_id": 42, "ip": "192.168.1.100"})
    logger2.warning("Slow query detected", extra={"query_name": "get_orders", "duration_ms": 1250})
    logger2.error("Payment failed", extra={"order_id": 67890, "error_code": "INSUFFICIENT_FUNDS"})

    request_id_var.reset(token)

    logger2.info("Request completed (request_id reset to default)")
