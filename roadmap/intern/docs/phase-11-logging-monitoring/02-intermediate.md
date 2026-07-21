# 🟡 Intermediate — Distributed Tracing & Metrics

> **Difficulty:** Intermediate | **Time:** ~5 hours | **Prerequisites:** Phase 11 Easy completed

---

## Table of Contents

1. [Correlation IDs / Request IDs](#correlation-ids)
2. [OpenTelemetry Introduction](#opentelemetry)
3. [Metrics with Prometheus](#metrics-prometheus)
4. [Health Checks](#health-checks)
5. [Putting It All Together](#putting-it-all-together)
6. [Exercises](#exercises)

---

## 1. Correlation IDs / Request IDs {#correlation-ids}

### The Problem: Debugging in a Multi-Service World

Imagine your app architecture looks like this:

```
User Request
    │
    ▼
[API Gateway]  ──► [Auth Service]
    │
    ▼
[FastAPI Backend] ──► [PostgreSQL]
    │                ──► [Redis Cache]
    │
    ▼
[Email Service]
```

A user reports: "My order confirmation email never arrived."

You open the logs and see:

```
# FastAPI logs
2024-01-15T14:32:01 INFO  Order #12345 created
2024-01-15T14:32:01 INFO  Order #67890 created
2024-01-15T14:32:01 INFO  Order #11111 created

# Email Service logs
2024-01-15T14:32:02 ERROR Failed to send email
2024-01-15T14:32:02 INFO  Email sent successfully
2024-01-15T14:32:02 ERROR Failed to send email
```

Which order's email failed? You have no idea. The logs are from different services, and there's no link between them.

**Correlation IDs solve this.** Every request gets a unique ID (UUID) at the entry point. This ID travels with every log message, every internal service call, every database query. Now you can search for one ID and see the **complete story** across all services.

```
# With Correlation IDs
2024-01-15T14:32:01 INFO  [req=abc-123] Order #12345 created
2024-01-15T14:32:01 INFO  [req=def-456] Order #67890 created
2024-01-15T14:32:01 INFO  [req=ghi-789] Order #11111 created

# Email Service logs
2024-01-15T14:32:02 ERROR [req=abc-123] Failed to send email ← FOUND IT!
2024-01-15T14:32:02 INFO  [req=def-456] Email sent successfully
2024-01-15T14:32:02 ERROR [req=ghi-789] Failed to send email
```

### The X-Request-ID Header Convention

The industry standard is to pass correlation IDs as an HTTP header named `X-Request-ID`.

```
Client → API Gateway → FastAPI
                           └── passes X-Request-ID: abc-123 to all downstream calls
```

If the client sends an `X-Request-ID`, reuse it (so the client can correlate their own logs too). If not, generate one.

### Implementation: CorrelationID Middleware

```python
import logging
import uuid
from typing import Callable

from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class CorrelationIDMiddleware(BaseHTTPMiddleware):
    """
    Add a correlation ID to every request.

    - Reads X-Request-ID from incoming headers (if provided by caller)
    - Generates a new UUID if not provided
    - Attaches the ID to the response headers
    - Stores the ID in request.state so handlers can access it
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Use provided ID or generate a new one
        correlation_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())

        # Store on request state so route handlers can access it
        request.state.correlation_id = correlation_id

        # Process the request
        response = await call_next(request)

        # Echo the correlation ID back in response headers
        response.headers["X-Request-ID"] = correlation_id

        return response
```

### Adding Request ID to Every Log Entry

The tricky part: how do you get the `request_id` into every log call without passing it as a parameter everywhere?

**Solution: Python's `contextvars` module**

```python
import contextvars
import logging
import uuid
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

# Module-level context variable — isolated per async task
request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "request_id", default="no-request"
)


class ContextFilter(logging.Filter):
    """
    Logging filter that injects request_id from context variable
    into every log record automatically.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get()
        return True


class CorrelationIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        correlation_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())[:8]

        # Set the context variable — all log calls in this request will see it
        token = request_id_var.set(correlation_id)

        try:
            request.state.correlation_id = correlation_id
            response = await call_next(request)
            response.headers["X-Request-ID"] = correlation_id
            return response
        finally:
            # Always reset context when request is done
            request_id_var.reset(token)


def setup_logging_with_correlation() -> None:
    """Configure logging to include request_id in every entry."""
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | [%(request_id)s] | %(name)s | %(message)s"
    )

    # Add the filter to inject request_id
    context_filter = ContextFilter()

    handler = logging.StreamHandler()
    handler.setFormatter(formatter)
    handler.addFilter(context_filter)

    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)
```

Now every log line automatically shows the request ID:
```
2024-01-15T14:32:01 | INFO     | [abc-12345] | myapp.auth | User 42 authenticated
2024-01-15T14:32:01 | INFO     | [abc-12345] | myapp.db   | Query returned 1 row in 12ms
2024-01-15T14:32:01 | INFO     | [abc-12345] | myapp.api  | Response: 200 in 15ms
```

### Passing Correlation ID to Downstream Services

When your service calls another service, forward the ID:

```python
import httpx
from fastapi import Request


async def call_email_service(
    email: str,
    template: str,
    request: Request,
) -> dict:
    """Call email service, forwarding correlation ID."""
    correlation_id = request.state.correlation_id

    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://email-service/api/send",
            json={"email": email, "template": template},
            headers={
                "X-Request-ID": correlation_id,  # Forward the ID!
                "Content-Type": "application/json",
            },
            timeout=10.0,
        )
        return response.json()
```

---

## 2. OpenTelemetry Introduction {#opentelemetry}

### What is OpenTelemetry?

OpenTelemetry (OTel) is an **open standard** for collecting observability data — traces, metrics, and logs — from your applications. Before OTel, every vendor (Datadog, Jaeger, Zipkin, AWS X-Ray) had its own SDK. You'd be locked into one vendor's library.

OpenTelemetry solves this:

```
Your App + OTel SDK
        │
        ▼
  OTel Collector  ──► Jaeger     (open source, self-hosted)
                  ──► Zipkin     (open source, self-hosted)
                  ──► Datadog    (commercial)
                  ──► New Relic  (commercial)
                  ──► Honeycomb  (commercial)
```

Write once, export anywhere.

### Core Concepts

#### Trace
The complete journey of a single request through your system.

```
Trace ID: abc-123-def-456-ghi-789
│
├── Span: "HTTP POST /api/orders"         [0ms - 250ms]
│   ├── Span: "authenticate_user"         [2ms - 8ms]
│   ├── Span: "validate_order_data"       [9ms - 15ms]
│   └── Span: "create_order"             [16ms - 240ms]
│       ├── Span: "db.query: INSERT orders"    [16ms - 100ms]
│       ├── Span: "redis.set: order:12345"     [101ms - 115ms]
│       └── Span: "http.post: email-service"  [116ms - 240ms]
```

#### Span
A single unit of work within a trace. Each span has:
- A name
- A start and end time
- A trace ID (which trace it belongs to)
- A parent span ID (which span started this one)
- Attributes (key-value pairs for context)
- Events (timestamped log messages within the span)
- Status (OK, ERROR)

#### Context Propagation
How the trace context (trace ID + current span ID) flows between services — via HTTP headers.

```
Service A makes call to Service B:
Headers include: traceparent: 00-abc123-def456-01
Service B reads the header and creates a child span in the same trace.
```

### Installing OpenTelemetry

```bash
pip install \
  opentelemetry-sdk \
  opentelemetry-instrumentation-fastapi \
  opentelemetry-instrumentation-sqlalchemy \
  opentelemetry-instrumentation-redis \
  opentelemetry-exporter-otlp-proto-grpc \
  opentelemetry-exporter-jaeger
```

### Auto-Instrumentation for FastAPI

```python
from opentelemetry import trace
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from fastapi import FastAPI


def configure_tracing(service_name: str = "my-fastapi-app") -> None:
    """Configure OpenTelemetry tracing with Jaeger export."""

    # Resource identifies your service in traces
    resource = Resource.create({
        "service.name": service_name,
        "service.version": "1.0.0",
        "deployment.environment": "production",
    })

    # Jaeger exporter — sends traces to Jaeger
    jaeger_exporter = JaegerExporter(
        agent_host_name="localhost",
        agent_port=6831,
    )

    # Tracer provider with the exporter
    provider = TracerProvider(resource=resource)
    provider.add_span_processor(BatchSpanProcessor(jaeger_exporter))

    # Set as global tracer provider
    trace.set_tracer_provider(provider)


app = FastAPI()
configure_tracing()

# Auto-instrument FastAPI — creates spans for every request automatically
FastAPIInstrumentor.instrument_app(app)
```

### Manual Span Creation

For operations that aren't automatically instrumented:

```python
from opentelemetry import trace

tracer = trace.get_tracer(__name__)


async def process_order(order_id: int, user_id: int) -> dict:
    """Process an order with manual tracing."""

    # Create a span for this specific operation
    with tracer.start_as_current_span("process_order") as span:
        # Add attributes to the span — these appear in Jaeger UI
        span.set_attribute("order.id", order_id)
        span.set_attribute("user.id", user_id)

        try:
            # Nested span for DB operation
            with tracer.start_as_current_span("db.fetch_order"):
                order = await fetch_order_from_db(order_id)

            # Nested span for payment
            with tracer.start_as_current_span("payment.charge") as payment_span:
                payment_span.set_attribute("payment.amount", order["amount"])
                result = await charge_payment(order)

            # Add an event (timestamped log within the span)
            span.add_event(
                "Order processed successfully",
                attributes={"order.status": "confirmed"},
            )

            return result

        except Exception as exc:
            # Mark span as error
            span.set_status(trace.Status(trace.StatusCode.ERROR, str(exc)))
            span.record_exception(exc)
            raise
```

### Viewing Traces in Jaeger

Run Jaeger locally with Docker:
```bash
docker run -d \
  --name jaeger \
  -p 6831:6831/udp \
  -p 16686:16686 \
  jaegertracing/all-in-one:latest
```

Open `http://localhost:16686` to see your traces.

```
Jaeger UI will show:
─────────────────────────────────────────────────────
Service: my-fastapi-app
Operation: HTTP POST /api/orders
Duration: 250ms

SPANS (5):
  HTTP POST /api/orders             ████████████████████ 250ms
    authenticate_user               ██ 6ms
    validate_order_data             ██ 6ms
    create_order                    ██████████████████ 224ms
      db.query: INSERT orders       ████████ 84ms
      redis.set: order:12345        ██ 14ms
      http.post: email-service      ████████████ 124ms ← slowest!
─────────────────────────────────────────────────────
```

---

## 3. Metrics with Prometheus {#metrics-prometheus}

### What Are Metrics?

Metrics are **numerical measurements** collected over time. They're ideal for:
- Dashboards: "What is the current request rate?"
- Alerts: "Notify me if error rate exceeds 1%"
- Capacity planning: "We're at 80% CPU, plan for more servers"
- SLO tracking: "Are we meeting our latency targets?"

### Metric Types

#### Counter
A value that only ever goes **up** (or resets to 0 on restart).

```python
# Examples:
http_requests_total = 1_450_023   # Total requests since startup
errors_total = 342                 # Total errors since startup
emails_sent_total = 89_432         # Total emails sent
```

Used for: request counts, error counts, events processed.

#### Gauge
A value that can **go up or down**.

```python
# Examples:
active_connections = 47     # Right now, 47 connections
memory_usage_bytes = 1.2e9  # Current memory usage
queue_depth = 234            # Items waiting in queue
cpu_usage_percent = 45.2     # Current CPU usage
```

Used for: current system state, resource utilization, queue depth.

#### Histogram
Tracks the **distribution** of values (e.g., request durations). Enables percentile calculations.

```python
# A histogram of request durations:
# Bucket 0-10ms:    1200 requests
# Bucket 10-50ms:   5400 requests
# Bucket 50-100ms:   800 requests
# Bucket 100-500ms:  150 requests
# Bucket 500ms+:      15 requests

# From this you can calculate:
# p50 (median): 35ms
# p95: 180ms
# p99: 450ms
```

Used for: request durations, response sizes, DB query times.

#### Summary
Pre-calculated percentiles (less flexible than histogram but simpler).

### prometheus-fastapi-instrumentator

The easiest way to add Prometheus metrics to FastAPI:

```bash
pip install prometheus-fastapi-instrumentator
```

```python
from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI()

# One-line setup — adds /metrics endpoint and instruments all requests
Instrumentator().instrument(app).expose(app)
```

This automatically tracks:
- `http_requests_total` — counter by method, path, status code
- `http_request_duration_seconds` — histogram by method, path
- `http_request_size_bytes` — histogram
- `http_response_size_bytes` — histogram

### Custom Metrics

```python
from prometheus_client import Counter, Gauge, Histogram, Summary
from prometheus_fastapi_instrumentator import Instrumentator

# Define custom metrics at module level
order_created_total = Counter(
    "orders_created_total",
    "Total number of orders created",
    ["payment_method", "region"],  # Labels for dimensions
)

active_users_gauge = Gauge(
    "active_users",
    "Number of currently active user sessions",
)

db_query_duration = Histogram(
    "db_query_duration_seconds",
    "Database query duration in seconds",
    ["query_name"],
    buckets=[0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0],
)


# Using custom metrics in route handlers
async def create_order(order_data: dict, region: str = "us-east") -> dict:
    import time

    # Increment counter with labels
    order_created_total.labels(
        payment_method=order_data.get("payment_method", "unknown"),
        region=region,
    ).inc()

    # Time a database operation
    start = time.monotonic()
    result = await db.execute("INSERT INTO orders ...", order_data)
    duration = time.monotonic() - start

    db_query_duration.labels(query_name="insert_order").observe(duration)

    return result
```

### The /metrics Endpoint

Prometheus scrapes your `/metrics` endpoint on a schedule (usually every 15 seconds):

```bash
$ curl http://localhost:8000/metrics

# HELP http_requests_total Total HTTP requests
# TYPE http_requests_total counter
http_requests_total{method="GET",status="200",path="/api/users"} 1450
http_requests_total{method="POST",status="201",path="/api/orders"} 234
http_requests_total{method="GET",status="404",path="/api/users"} 15
http_requests_total{method="POST",status="500",path="/api/orders"} 3

# HELP http_request_duration_seconds HTTP request duration
# TYPE http_request_duration_seconds histogram
http_request_duration_seconds_bucket{le="0.01",method="GET",path="/api/users"} 1200
http_request_duration_seconds_bucket{le="0.05",method="GET",path="/api/users"} 1400
http_request_duration_seconds_bucket{le="0.1", method="GET",path="/api/users"} 1445
http_request_duration_seconds_bucket{le="+Inf",method="GET",path="/api/users"} 1450
http_request_duration_seconds_sum{method="GET",path="/api/users"} 65.234
http_request_duration_seconds_count{method="GET",path="/api/users"} 1450

# HELP orders_created_total Total number of orders created
# TYPE orders_created_total counter
orders_created_total{payment_method="credit_card",region="us-east"} 200
orders_created_total{payment_method="paypal",region="us-east"} 34
```

### Prometheus Configuration

Tell Prometheus where to scrape your app:

```yaml
# prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: "fastapi-app"
    static_configs:
      - targets: ["fastapi:8000"]
    metrics_path: "/metrics"
```

### PromQL Basics

PromQL (Prometheus Query Language) is how you query metrics. Key operations:

```promql
# Total request rate (per second, over last 5 minutes)
rate(http_requests_total[5m])

# Error rate (4xx + 5xx)
rate(http_requests_total{status=~"4..|5.."}[5m])

# Error PERCENTAGE
(
  rate(http_requests_total{status=~"5.."}[5m])
  /
  rate(http_requests_total[5m])
) * 100

# 95th percentile latency
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))

# Request rate by path
sum by (path) (rate(http_requests_total[5m]))

# Active connections (gauge — just the current value)
active_connections

# Average DB query time by query name
rate(db_query_duration_seconds_sum[5m])
/
rate(db_query_duration_seconds_count[5m])
```

**PromQL operators:**
- `rate()` — per-second rate of increase (for counters)
- `irate()` — instant rate (last two data points, more reactive)
- `increase()` — total increase over a time range
- `sum by (label)` — aggregate, group by label
- `histogram_quantile(φ, histogram)` — calculate percentile from histogram
- `{label="value"}` — filter by label
- `{label=~"regex"}` — filter by regex

---

## 4. Health Checks {#health-checks}

### Readiness vs Liveness — A Critical Distinction

In Kubernetes (and any container orchestration), there are two types of health probes:

| | Liveness Probe | Readiness Probe |
|---|---|---|
| **Question** | "Is the app alive?" | "Is the app ready to serve traffic?" |
| **Failure action** | Restart the container | Remove from load balancer rotation |
| **Use case** | Detect deadlocks/crashes | Detect warm-up, dependencies not ready |
| **Should check** | Basic process health | All external dependencies (DB, Redis, etc.) |

**Scenario:**
1. Your app starts. Database is not yet connected (still warming up).
2. **Liveness:** PASS — the process is running
3. **Readiness:** FAIL — can't serve traffic yet
4. Kubernetes doesn't send traffic to this pod.
5. DB connects. Readiness: PASS. Kubernetes routes traffic to this pod.

If you only have one health endpoint and check the DB on the liveness probe — your app will restart if the DB has a momentary blip. That's wrong. The pod is alive; it just temporarily can't reach the DB.

### Implementing Health Checks

```python
import asyncio
import logging
from enum import Enum
from typing import Any

import redis.asyncio as redis
from fastapi import APIRouter, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/health", tags=["health"])


class HealthStatus(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class CheckResult(BaseModel):
    status: HealthStatus
    message: str
    latency_ms: float | None = None


class HealthResponse(BaseModel):
    status: HealthStatus
    checks: dict[str, CheckResult]
    version: str = "1.0.0"


@router.get("/live", summary="Liveness probe")
async def liveness() -> dict[str, str]:
    """
    Kubernetes liveness probe.

    Returns 200 if the process is alive.
    Should NOT check external dependencies.
    If this fails, Kubernetes restarts the container.
    """
    return {"status": "alive"}


@router.get(
    "/ready",
    summary="Readiness probe",
    response_model=HealthResponse,
)
async def readiness(
    db: AsyncSession,        # Injected database session
    redis_client: redis.Redis,  # Injected Redis client
) -> HealthResponse:
    """
    Kubernetes readiness probe.

    Returns 200 only if all dependencies are healthy.
    If this fails, Kubernetes removes the pod from service.
    """
    checks: dict[str, CheckResult] = {}
    overall_healthy = True

    # Check database
    db_check = await check_database(db)
    checks["database"] = db_check
    if db_check.status != HealthStatus.HEALTHY:
        overall_healthy = False

    # Check Redis
    redis_check = await check_redis(redis_client)
    checks["redis"] = redis_check
    if redis_check.status != HealthStatus.HEALTHY:
        overall_healthy = False

    overall_status = HealthStatus.HEALTHY if overall_healthy else HealthStatus.UNHEALTHY

    return HealthResponse(status=overall_status, checks=checks)


@router.get("/", summary="Basic health check")
async def health() -> dict[str, str]:
    """Simple health check — just confirms the API is responding."""
    return {"status": "ok", "service": "my-fastapi-app"}


async def check_database(db: AsyncSession) -> CheckResult:
    """Verify database connectivity."""
    import time

    start = time.monotonic()
    try:
        await db.execute("SELECT 1")
        latency_ms = round((time.monotonic() - start) * 1000, 2)
        return CheckResult(
            status=HealthStatus.HEALTHY,
            message="Database connection OK",
            latency_ms=latency_ms,
        )
    except Exception as exc:
        logger.error("Database health check failed: %s", exc)
        return CheckResult(
            status=HealthStatus.UNHEALTHY,
            message=f"Database connection failed: {type(exc).__name__}",
        )


async def check_redis(redis_client: redis.Redis) -> CheckResult:
    """Verify Redis connectivity."""
    import time

    start = time.monotonic()
    try:
        await asyncio.wait_for(redis_client.ping(), timeout=2.0)
        latency_ms = round((time.monotonic() - start) * 1000, 2)
        return CheckResult(
            status=HealthStatus.HEALTHY,
            message="Redis connection OK",
            latency_ms=latency_ms,
        )
    except asyncio.TimeoutError:
        return CheckResult(
            status=HealthStatus.UNHEALTHY,
            message="Redis ping timed out after 2000ms",
        )
    except Exception as exc:
        logger.error("Redis health check failed: %s", exc)
        return CheckResult(
            status=HealthStatus.UNHEALTHY,
            message=f"Redis connection failed: {type(exc).__name__}",
        )
```

### Sample Response

```json
GET /health/ready → 200 OK

{
  "status": "healthy",
  "checks": {
    "database": {
      "status": "healthy",
      "message": "Database connection OK",
      "latency_ms": 2.34
    },
    "redis": {
      "status": "healthy",
      "message": "Redis connection OK",
      "latency_ms": 0.87
    }
  },
  "version": "1.0.0"
}
```

When something is wrong:
```json
GET /health/ready → 503 Service Unavailable

{
  "status": "unhealthy",
  "checks": {
    "database": {
      "status": "healthy",
      "message": "Database connection OK",
      "latency_ms": 2.34
    },
    "redis": {
      "status": "unhealthy",
      "message": "Redis connection failed: ConnectionRefusedError"
    }
  },
  "version": "1.0.0"
}
```

### Kubernetes Configuration

```yaml
# kubernetes-deployment.yml (excerpt)
apiVersion: apps/v1
kind: Deployment
spec:
  template:
    spec:
      containers:
      - name: fastapi-app
        image: myapp:latest
        ports:
        - containerPort: 8000

        livenessProbe:
          httpGet:
            path: /health/live
            port: 8000
          initialDelaySeconds: 10    # Wait 10s before first probe
          periodSeconds: 30          # Check every 30s
          timeoutSeconds: 5          # Fail if no response in 5s
          failureThreshold: 3        # Restart after 3 failures

        readinessProbe:
          httpGet:
            path: /health/ready
            port: 8000
          initialDelaySeconds: 5     # Check sooner (startup is fast)
          periodSeconds: 10          # Check every 10s
          timeoutSeconds: 5
          failureThreshold: 3        # Remove from LB after 3 failures
          successThreshold: 1        # Restore after 1 success
```

---

## 5. Putting It All Together {#putting-it-all-together}

Here's how all these pieces fit in a single FastAPI application:

```python
# main.py — Complete observable FastAPI app

import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from prometheus_fastapi_instrumentator import Instrumentator

from .logging_config import setup_logging_with_correlation
from .middleware import CorrelationIDMiddleware, RequestLoggingMiddleware
from .routers import health, orders, users
from .tracing import configure_tracing

# Configure logging first — before any other imports that might log
setup_logging_with_correlation()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    # Startup
    logger.info("Application starting", extra={"env": os.getenv("ENV", "development")})
    yield
    # Shutdown
    logger.info("Application shutting down")


app = FastAPI(title="Observable API", lifespan=lifespan)

# 1. Correlation ID middleware (innermost — runs first on request)
app.add_middleware(CorrelationIDMiddleware)

# 2. Request logging middleware
app.add_middleware(RequestLoggingMiddleware)

# 3. Configure distributed tracing
configure_tracing(service_name="my-fastapi-app")
FastAPIInstrumentor.instrument_app(app)

# 4. Prometheus metrics — adds /metrics endpoint
Instrumentator().instrument(app).expose(app)

# 5. Register routers
app.include_router(health.router)
app.include_router(users.router)
app.include_router(orders.router)
```

### The Observable Request Flow

When a request comes in with all of this set up:

```
1. Request arrives: POST /api/orders
2. CorrelationIDMiddleware: assigns request_id = "abc-12345"
3. RequestLoggingMiddleware: logs "→ POST /api/orders [req=abc-12345]"
4. OpenTelemetry: creates root span "HTTP POST /api/orders"
5. Handler runs:
   - Logs use request_id automatically via ContextVar
   - DB calls create child spans automatically
   - Custom spans for business logic
6. Prometheus: records request count and duration
7. Response sent
8. RequestLoggingMiddleware: logs "← POST /api/orders [req=abc-12345] 201 in 45ms"
9. X-Request-ID: abc-12345 returned in response headers
```

---

## 6. Exercises {#exercises}

### Exercise 1 — Correlation IDs
Add `CorrelationIDMiddleware` to your FastAPI app. Make 5 requests and verify that:
- Each request has a unique `X-Request-ID` in the response
- All log lines for a single request share the same `request_id`

### Exercise 2 — Custom Metrics
Create a custom `Counter` metric for user registrations. Increment it every time a user registers. View the `/metrics` endpoint and verify it appears.

### Exercise 3 — Health Checks
Implement all three health endpoints (`/health`, `/health/live`, `/health/ready`). Simulate a DB failure (stop the DB container) and verify that `/health/ready` returns 503 while `/health/live` still returns 200.

### Exercise 4 — PromQL Practice
Run Prometheus and your app with Docker Compose. Execute these PromQL queries in the Prometheus UI (`http://localhost:9090`):
1. Current request rate: `rate(http_requests_total[5m])`
2. P95 latency: `histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))`
3. Error percentage: `(rate(http_requests_total{status=~"5.."}[5m]) / rate(http_requests_total[5m])) * 100`

### Exercise 5 — OpenTelemetry (Stretch)
Run Jaeger locally. Install `opentelemetry-instrumentation-fastapi` and configure it. Make a request and find the trace in the Jaeger UI (`http://localhost:16686`).

---

## Summary

| Component | Purpose | Tool |
|-----------|---------|------|
| Correlation IDs | Link logs across services/requests | `contextvars` + middleware |
| Distributed Tracing | Understand request flow and timing | OpenTelemetry + Jaeger |
| Metrics | Monitor system health and performance | Prometheus + PromQL |
| Health Checks | Signal readiness to load balancers | Custom FastAPI router |

---

> **Next:** [03-advanced.md — Production Observability Stack](./03-advanced.md)
