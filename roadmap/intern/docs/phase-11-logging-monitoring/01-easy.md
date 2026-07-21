# 🟢 Easy — Logging in Python & FastAPI

> **Difficulty:** Beginner | **Time:** ~3 hours | **Prerequisites:** Basic Python, FastAPI app running

---

## Table of Contents

1. [Why Logging Matters (A Story)](#why-logging-matters)
2. [Python's Built-in Logging Module](#pythons-built-in-logging-module)
3. [Log Levels — When to Use Each](#log-levels)
4. [Logger, Handler, Formatter](#logger-handler-formatter)
5. [Basic Configuration](#basic-configuration)
6. [Named Loggers](#named-loggers)
7. [Log to File vs Console](#log-to-file-vs-console)
8. [Structured Logging](#structured-logging)
9. [FastAPI Logging Middleware](#fastapi-logging-middleware)
10. [What You Should Never Log](#never-log)
11. [Complete Working Example](#complete-working-example)
12. [Exercises](#exercises)

---

## 1. Why Logging Matters — A Story {#why-logging-matters}

It was a Monday morning. The on-call engineer — let's call him Marcus — got a Slack message:

> **Support:** "Hey, we're getting a flood of complaints. Users can't check out. Payments are failing."

Marcus opened the app. Tried to checkout. Got a `500 Internal Server Error`. Generic. Useless.

He SSH'd into the production server.

```bash
$ cat /var/log/app.log
# ... empty
```

The app had no logs. Not a single line. Just `print()` statements that had been commented out.

Marcus spent **two days** adding `print()` statements, deploying, watching, removing, trying again. It was like debugging in a dark room with a tiny flashlight.

Finally, after 48 hours: the bug was a missing `await` on an async database call. Under low load it "worked" because the event loop happened to run in the right order. Under production load it failed every time.

**One line of log** — `logger.error("Database call failed", exc_info=True)` — would have shown the traceback immediately.

**48 hours of debugging → 2 minutes** with proper logging.

---

## 2. Python's Built-in Logging Module {#pythons-built-in-logging-module}

Python ships with a powerful `logging` module. No installation needed. Yet most beginners use `print()` instead. Here's why that's a mistake in production:

| `print()` | `logging` |
|-----------|-----------|
| Always outputs | Can be silenced by level |
| No timestamp | Automatic timestamp |
| No severity | DEBUG / INFO / WARNING / ERROR / CRITICAL |
| No context | Module name, line number, function |
| Goes to stdout only | Console, file, network, multiple destinations |
| Can't be disabled in prod | Toggle debug logs without code changes |

### Your First Logger

```python
import logging

# The WRONG way (beginners do this)
print("Server started")
print(f"Processing request: {request_data}")

# The RIGHT way
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

logger.info("Server started")
logger.info("Processing request: %s", request_data)
```

Output:
```
INFO:__main__:Server started
INFO:__main__:Processing request: {'user_id': 42}
```

---

## 3. Log Levels — When to Use Each {#log-levels}

Python has five standard log levels, in order of severity:

```
DEBUG < INFO < WARNING < ERROR < CRITICAL
  10     20      30       40       50
```

When you set a log level, you see **that level and everything above it**.

- Set level to `INFO` → you see INFO, WARNING, ERROR, CRITICAL (not DEBUG)
- Set level to `ERROR` → you only see ERROR and CRITICAL

### The Five Levels Explained

#### `DEBUG` — Level 10
Detailed diagnostic information. **Only used during development.**

```python
logger.debug("Entering authenticate_user() with user_id=%s", user_id)
logger.debug("Cache lookup result: %s", cache_result)
logger.debug("SQL query: %s, params: %s", query, params)
```

> Use for: variable values, function entry/exit, SQL queries, cache hits/misses.
> **NEVER** enable DEBUG in production — it's too noisy and can expose sensitive data.

#### `INFO` — Level 20
Confirmation that things are working as expected. **Standard level for production.**

```python
logger.info("Application started on port %s", port)
logger.info("User %s logged in successfully", user_id)
logger.info("Order #%s created for customer %s", order_id, customer_id)
logger.info("Email sent to %s", email_address)
```

> Use for: significant business events, service lifecycle (start/stop), user actions.
> This is your "tell me what happened" level.

#### `WARNING` — Level 30
Something unexpected happened, but the app is still working. **Investigate later.**

```python
logger.warning("Deprecated endpoint /api/v1/users called by %s", client_ip)
logger.warning("Cache miss rate is high: %.1f%%", miss_rate * 100)
logger.warning("Response time is slow: %dms (threshold: 500ms)", duration_ms)
logger.warning("Disk usage at 80%% on %s", server_name)
```

> Use for: unusual but non-critical situations, deprecated features being used,
> performance degradation (not yet critical), retryable failures.

#### `ERROR` — Level 40
A serious problem. A specific operation failed. **Needs attention.**

```python
logger.error("Failed to send email to %s: %s", email, str(e))
logger.error("Database query failed after 3 retries", exc_info=True)
logger.error("Payment processing failed for order #%s", order_id, exc_info=True)
```

> Use for: exceptions that are caught but represent real failures, operations that failed
> after retries, external API errors.
> Always pass `exc_info=True` to capture the full traceback.

#### `CRITICAL` — Level 50
The system is going down. **Page someone now.**

```python
logger.critical("Database connection pool exhausted — all queries will fail")
logger.critical("Configuration file missing — cannot start application")
logger.critical("Out of memory — system unstable")
```

> Use for: unrecoverable errors, situations where the application cannot function,
> security breaches. These should trigger an immediate PagerDuty/OpsGenie alert.

### Quick Decision Guide

```
"Is this useful only when I'm debugging?"          → DEBUG
"Did something important happen normally?"         → INFO
"Something odd but not broken?"                    → WARNING
"An operation failed?"                             → ERROR
"The app might die / is dying?"                    → CRITICAL
```

---

## 4. Logger, Handler, Formatter {#logger-handler-formatter}

The Python logging system has three key components:

```
┌─────────────────────────────────────────────────────────┐
│                    LOGGING ARCHITECTURE                  │
│                                                         │
│  Your Code                                              │
│    │                                                    │
│    ▼                                                    │
│  Logger ──────────────────────────────────────────────► │
│  (named, e.g. "myapp.auth")                            │
│    │                                                    │
│    ├──► Handler 1 (StreamHandler → Console)            │
│    │         └──► Formatter ("%(levelname)s: %(msg)s") │
│    │                                                    │
│    └──► Handler 2 (FileHandler → app.log)              │
│              └──► Formatter (JSON format)               │
└─────────────────────────────────────────────────────────┘
```

### Logger
The main object your code interacts with. Named loggers create a hierarchy.

```python
import logging

# Root logger (avoid using this directly)
root_logger = logging.getLogger()

# Named logger (prefer this)
logger = logging.getLogger("myapp")
auth_logger = logging.getLogger("myapp.auth")
db_logger = logging.getLogger("myapp.database")

# Best practice: use __name__ — it automatically uses the module path
logger = logging.getLogger(__name__)
# In myapp/auth.py → logger name is "myapp.auth"
# In myapp/database.py → logger name is "myapp.database"
```

**Logger hierarchy:** `myapp.auth` is a child of `myapp`, which is a child of root.
If `myapp` has a handler, `myapp.auth` messages propagate up to it automatically.

### Handler
Determines WHERE log records go (console, file, network, etc.)

```python
import logging

# StreamHandler → writes to console (stdout or stderr)
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.DEBUG)

# FileHandler → writes to a file
file_handler = logging.FileHandler("app.log")
file_handler.setLevel(logging.WARNING)  # Only warnings+ go to file

# RotatingFileHandler → rotates log files at a size limit
from logging.handlers import RotatingFileHandler
rotating_handler = RotatingFileHandler(
    "app.log",
    maxBytes=10 * 1024 * 1024,  # 10 MB per file
    backupCount=5,               # Keep 5 old files
)

# TimedRotatingFileHandler → rotates daily
from logging.handlers import TimedRotatingFileHandler
daily_handler = TimedRotatingFileHandler(
    "app.log",
    when="midnight",
    interval=1,
    backupCount=30,  # Keep 30 days of logs
)
```

### Formatter
Controls the FORMAT of log messages — what information appears and how.

```python
import logging

# Simple text formatter
simple_formatter = logging.Formatter(
    fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
# Output: 2024-01-15 14:32:01 - myapp.auth - ERROR - Login failed for user 42

# Detailed formatter with file and line number
detailed_formatter = logging.Formatter(
    "%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d | %(message)s"
)
# Output: 2024-01-15 14:32:01 | ERROR    | myapp.auth:47 | Login failed for user 42
```

**Common format variables:**

| Variable | Meaning | Example |
|----------|---------|---------|
| `%(asctime)s` | Human-readable timestamp | `2024-01-15 14:32:01` |
| `%(created)f` | Unix timestamp float | `1705330321.123` |
| `%(name)s` | Logger name | `myapp.auth` |
| `%(levelname)s` | Log level string | `ERROR` |
| `%(levelno)d` | Log level number | `40` |
| `%(module)s` | Module filename | `auth` |
| `%(filename)s` | Full filename | `auth.py` |
| `%(lineno)d` | Source line number | `47` |
| `%(funcName)s` | Function name | `authenticate_user` |
| `%(message)s` | The log message | `Login failed for user 42` |
| `%(process)d` | Process ID | `12345` |
| `%(thread)d` | Thread ID | `139820928` |

---

## 5. Basic Configuration {#basic-configuration}

### The Simplest Setup

```python
import logging

# Configure the root logger — affects all loggers
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)
logger.info("Application started")
```

### More Complete Setup

```python
import logging
import sys


def setup_logging(level: str = "INFO") -> None:
    """Configure application logging."""
    log_level = getattr(logging, level.upper(), logging.INFO)

    # Create formatter
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    root_logger.addHandler(console_handler)

    # Silence noisy third-party loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)


# Call once at startup
setup_logging(level="INFO")
```

### Environment-Based Level

```python
import os
import logging

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(level=getattr(logging, LOG_LEVEL))
```

Then in your `.env` file:
```
LOG_LEVEL=DEBUG   # development
LOG_LEVEL=INFO    # production
```

---

## 6. Named Loggers — The Right Way {#named-loggers}

Always use `logging.getLogger(__name__)`. Here's why:

```python
# myapp/main.py
import logging
logger = logging.getLogger(__name__)
# logger.name == "myapp.main"

# myapp/auth/router.py
import logging
logger = logging.getLogger(__name__)
# logger.name == "myapp.auth.router"

# myapp/database/connection.py
import logging
logger = logging.getLogger(__name__)
# logger.name == "myapp.database.connection"
```

Benefits:
- Every log line shows exactly which module it came from
- You can configure different levels for different modules
- You can silence noisy modules while keeping others verbose

```python
# Silence all SQLAlchemy debug logs but keep your own
logging.getLogger("sqlalchemy").setLevel(logging.WARNING)
logging.getLogger("myapp").setLevel(logging.DEBUG)
```

---

## 7. Log to File vs Console {#log-to-file-vs-console}

```python
import logging
import sys
from logging.handlers import RotatingFileHandler


def setup_dual_logging() -> None:
    """Log INFO+ to console, WARNING+ to file."""
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)

    # Format for console (human-readable)
    console_fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )

    # Format for file (more detailed)
    file_fmt = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s:%(lineno)d | %(funcName)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )

    # Console: INFO and above
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(console_fmt)

    # File: WARNING and above, rotates at 10MB, keeps 5 files
    file_handler = RotatingFileHandler(
        "logs/app.log",
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.WARNING)
    file_handler.setFormatter(file_fmt)

    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
```

---

## 8. Structured Logging {#structured-logging}

### The Problem with Plain Text Logs

Here are two versions of the same log entry:

**Plain text:**
```
2024-01-15 14:32:01 - myapp.auth - ERROR - Login failed for user john@example.com from IP 192.168.1.100
```

Now imagine you have 10 million log lines and you need to answer:
- "How many failed logins happened in the last hour?"
- "Which IP addresses have the most failed logins?"
- "What's the failure rate by user?"

With plain text you have to write regex patterns to parse each line. It's fragile and slow.

**Structured JSON:**
```json
{
  "timestamp": "2024-01-15T14:32:01.123Z",
  "level": "ERROR",
  "message": "Login failed",
  "module": "myapp.auth",
  "line": 47,
  "user_email": "john@example.com",
  "client_ip": "192.168.1.100",
  "attempt_count": 3,
  "request_id": "req-abc-123"
}
```

Now log aggregation tools (Elasticsearch, Loki, Datadog) can:
- Query: `level:ERROR AND attempt_count:>2`
- Group by: `client_ip`
- Chart: failed logins per hour
- Alert: more than 100 failed logins from same IP in 5 minutes

### Why JSON Logs Win in Production

```
Plain text → Parse with regex → Slow, error-prone, brittle
JSON       → Parse natively   → Fast, reliable, queryable
```

Every serious production system uses structured (JSON) logging. You will thank yourself later.

### Option 1: `python-json-logger`

The simplest path to JSON logging:

```bash
pip install python-json-logger
```

```python
import logging
from pythonjsonlogger import jsonlogger


def setup_json_logging() -> None:
    """Configure structured JSON logging."""
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    handler = logging.StreamHandler()

    # JSON formatter — all fields become JSON keys
    formatter = jsonlogger.JsonFormatter(
        fmt="%(asctime)s %(name)s %(levelname)s %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
        rename_fields={"asctime": "timestamp", "levelname": "level"},
    )

    handler.setFormatter(formatter)
    logger.addHandler(handler)
```

Output:
```json
{"timestamp": "2024-01-15T14:32:01", "name": "myapp.auth", "level": "ERROR", "message": "Login failed"}
```

### Option 2: `structlog` (Recommended)

`structlog` is more powerful — it makes adding context to every log entry trivial:

```bash
pip install structlog
```

```python
import structlog
import logging

# Configure structlog
structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        structlog.dev.set_exc_info,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(),
)

# Get a logger
logger = structlog.get_logger()

# Usage — keyword arguments become JSON fields!
logger.info("User logged in", user_id=42, email="john@example.com")
logger.error(
    "Payment failed",
    order_id=12345,
    amount=99.99,
    error_code="INSUFFICIENT_FUNDS",
    exc_info=True,
)
```

Output:
```json
{"timestamp": "2024-01-15T14:32:01.123Z", "level": "info", "event": "User logged in", "user_id": 42, "email": "john@example.com"}
{"timestamp": "2024-01-15T14:32:05.456Z", "level": "error", "event": "Payment failed", "order_id": 12345, "amount": 99.99, "error_code": "INSUFFICIENT_FUNDS"}
```

### What Every Log Entry Should Have

At minimum, include these fields in every log entry:

| Field | Type | Example | Why |
|-------|------|---------|-----|
| `timestamp` | ISO 8601 string | `2024-01-15T14:32:01Z` | When did it happen? |
| `level` | string | `"error"` | How severe? |
| `message` / `event` | string | `"Login failed"` | What happened? |
| `module` | string | `"myapp.auth"` | Where in code? |
| `request_id` | UUID string | `"req-abc-123"` | Which request? |
| `environment` | string | `"production"` | Which env? |

Additional fields per context:
- User actions: `user_id`, `session_id`
- HTTP: `method`, `path`, `status_code`, `duration_ms`
- Database: `query_name`, `duration_ms`, `row_count`
- External calls: `service`, `endpoint`, `status_code`

---

## 9. FastAPI Logging Middleware {#fastapi-logging-middleware}

### Logging Every Request and Response

```python
import logging
import time
import uuid
from typing import Callable

from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log every HTTP request and response with timing."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Generate a unique ID for this request
        request_id = str(uuid.uuid4())[:8]

        # Record start time
        start_time = time.monotonic()

        # Log incoming request
        logger.info(
            "Request started",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "query": str(request.url.query),
                "client_ip": request.client.host if request.client else "unknown",
                "user_agent": request.headers.get("user-agent", ""),
            },
        )

        # Process the request
        response = await call_next(request)

        # Calculate duration
        duration_ms = (time.monotonic() - start_time) * 1000

        # Log response
        logger.info(
            "Request completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": round(duration_ms, 2),
            },
        )

        # Add request ID to response headers
        response.headers["X-Request-ID"] = request_id

        return response


# Register the middleware
app = FastAPI()
app.add_middleware(RequestLoggingMiddleware)
```

### Uvicorn Access Logs

Uvicorn has its own access log format. Configure it with a custom log config:

```python
import uvicorn

# Custom log config for uvicorn
log_config = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "()": "uvicorn.logging.DefaultFormatter",
            "fmt": "%(asctime)s | %(levelname)-8s | %(message)s",
            "use_colors": True,
        },
        "access": {
            "()": "uvicorn.logging.AccessFormatter",
            "fmt": '%(asctime)s | ACCESS | %(client_addr)s - "%(request_line)s" %(status_code)s',
        },
    },
    "handlers": {
        "default": {"formatter": "default", "class": "logging.StreamHandler"},
        "access": {"formatter": "access", "class": "logging.StreamHandler"},
    },
    "loggers": {
        "uvicorn": {"handlers": ["default"], "level": "INFO"},
        "uvicorn.error": {"level": "INFO"},
        "uvicorn.access": {"handlers": ["access"], "level": "INFO", "propagate": False},
    },
}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, log_config=log_config)
```

---

## 10. What You Should Never Log {#never-log}

This is a compliance and security requirement. Logging sensitive data can result in:
- GDPR violations (heavy fines)
- Security breaches (logs are often less protected than databases)
- Loss of user trust

### NEVER Log These

```python
# ❌ NEVER LOG THESE

# Passwords
logger.info("User %s logged in with password %s", username, password)

# API keys and tokens
logger.debug("Calling payment API with key: %s", api_key)
logger.info("JWT token: %s", token)

# Credit card numbers
logger.info("Processing card: %s", card_number)

# Social Security Numbers
logger.info("User SSN: %s", ssn)

# Full email addresses (sometimes)
logger.debug("Password reset for %s", email)  # Use user_id instead

# Personal health information
logger.info("User diagnosis: %s", medical_info)
```

### Safe Alternatives

```python
# ✅ DO THIS INSTEAD

# Use IDs, not sensitive values
logger.info("User %s logged in successfully", user_id)  # Not username/password

# Mask sensitive fields
def mask_card(card: str) -> str:
    return f"****-****-****-{card[-4:]}"

logger.info("Processing card: %s", mask_card(card_number))
# Output: Processing card: ****-****-****-4242

# Never log auth headers
logger.debug(
    "Outgoing request to %s %s",
    method, url
    # DO NOT include headers dict
)

# Sanitize request bodies before logging
SENSITIVE_FIELDS = {"password", "token", "secret", "api_key", "card_number", "ssn"}

def sanitize_dict(data: dict) -> dict:
    return {
        k: "***REDACTED***" if k.lower() in SENSITIVE_FIELDS else v
        for k, v in data.items()
    }
```

---

## 11. Complete Working Example {#complete-working-example}

Here's a complete FastAPI application with proper logging set up from the start:

```python
# main.py
import logging
import os
import sys
import time
import uuid
from typing import Callable

import uvicorn
from fastapi import FastAPI, HTTPException, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware


# ── Logging Setup ──────────────────────────────────────────────────────────────

def configure_logging() -> None:
    """Configure application-wide logging."""
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level, logging.INFO))
    root_logger.addHandler(handler)

    # Silence noisy third-party loggers
    for noisy_logger in ("uvicorn.access", "sqlalchemy.engine", "httpx"):
        logging.getLogger(noisy_logger).setLevel(logging.WARNING)


configure_logging()
logger = logging.getLogger(__name__)


# ── Middleware ─────────────────────────────────────────────────────────────────

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4())[:8])
        start = time.monotonic()

        logger.info(
            "→ %s %s [req=%s]",
            request.method,
            request.url.path,
            request_id,
        )

        try:
            response = await call_next(request)
        except Exception as exc:
            duration_ms = round((time.monotonic() - start) * 1000, 2)
            logger.error(
                "✗ %s %s [req=%s] EXCEPTION after %sms: %s",
                request.method,
                request.url.path,
                request_id,
                duration_ms,
                str(exc),
                exc_info=True,
            )
            raise

        duration_ms = round((time.monotonic() - start) * 1000, 2)
        log_fn = logger.warning if response.status_code >= 400 else logger.info
        log_fn(
            "← %s %s [req=%s] %d in %sms",
            request.method,
            request.url.path,
            request_id,
            response.status_code,
            duration_ms,
        )

        response.headers["X-Request-ID"] = request_id
        return response


# ── Application ────────────────────────────────────────────────────────────────

app = FastAPI(title="Logged FastAPI App")
app.add_middleware(RequestLoggingMiddleware)


@app.on_event("startup")
async def on_startup() -> None:
    logger.info("Application starting up")


@app.on_event("shutdown")
async def on_shutdown() -> None:
    logger.info("Application shutting down")


@app.get("/")
async def root() -> dict:
    logger.debug("Root endpoint called")
    return {"message": "Hello World"}


@app.get("/users/{user_id}")
async def get_user(user_id: int) -> dict:
    logger.info("Fetching user", extra={"user_id": user_id})

    if user_id <= 0:
        logger.warning("Invalid user_id requested: %d", user_id)
        raise HTTPException(status_code=400, detail="Invalid user ID")

    # Simulating a not-found case
    if user_id > 1000:
        logger.info("User not found: %d", user_id)
        raise HTTPException(status_code=404, detail="User not found")

    return {"id": user_id, "name": f"User {user_id}"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

### Sample Output

```
2024-01-15T14:32:01 | INFO     | __main__:73 | Application starting up
2024-01-15T14:32:05 | INFO     | __main__:43 | → GET /users/42 [req=abc12345]
2024-01-15T14:32:05 | INFO     | __main__:81 | Fetching user
2024-01-15T14:32:05 | INFO     | __main__:55 | ← GET /users/42 [req=abc12345] 200 in 1.23ms
2024-01-15T14:32:06 | INFO     | __main__:43 | → GET /users/99999 [req=def67890]
2024-01-15T14:32:06 | INFO     | __main__:55 | ← GET /users/99999 [req=def67890] 404 in 0.89ms
```

---

## 12. Exercises {#exercises}

### Exercise 1 — Basic Setup
Set up `logging.basicConfig` in your FastAPI app and add at least one log statement per endpoint. Run the app and observe the output.

### Exercise 2 — Log Levels
Add a configuration that reads `LOG_LEVEL` from an environment variable. Test it by setting `LOG_LEVEL=DEBUG` and `LOG_LEVEL=WARNING` and observe the difference.

### Exercise 3 — Middleware
Add `RequestLoggingMiddleware` to your FastAPI app. Make at least 5 different requests and observe the structured log output.

### Exercise 4 — Structured Logging
Install `python-json-logger`. Replace the default formatter with JSON output. Use `jq` to parse the output:
```bash
python main.py | python -m json.tool
# or
python main.py | jq '.'
```

### Exercise 5 — What Not to Log
Review your existing API code. Find any place where sensitive data might be logged. Fix it.

---

## Summary

| Concept | Key Takeaway |
|---------|-------------|
| Log levels | DEBUG=dev only, INFO=normal production, WARNING=unusual, ERROR=operation failed, CRITICAL=system down |
| Named loggers | Always use `logging.getLogger(__name__)` |
| Structured logs | Use JSON — it's queryable at scale |
| Middleware | Log every request/response with timing |
| Never log | Passwords, tokens, card numbers, SSNs, PII |

---

> **Next:** [02-intermediate.md — Distributed Tracing & Metrics](./02-intermediate.md)
