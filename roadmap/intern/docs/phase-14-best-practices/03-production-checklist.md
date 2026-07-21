# Production Readiness Checklist

> **How to use this document:** Before every deployment to production, work through the relevant sections. For a new project going to production for the first time, complete every section. For incremental deployments, focus on sections affected by your changes.

---

## Security Checklist

Security failures are not just technical embarrassments. They can destroy a company, expose user data, and create legal liability. Every item here maps to a real attack vector.

### Authentication & Authorization
- [ ] **Passwords hashed with bcrypt, Argon2, or scrypt** — Never MD5, SHA1, or SHA256 alone. These are fast hashing algorithms designed for data integrity, not password security.
- [ ] **JWT tokens have a short expiry** (15–60 minutes for access tokens). Long-lived access tokens give attackers a large window if stolen.
- [ ] **Refresh tokens are rotated** on each use. If a refresh token is stolen and used, the legitimate user's next refresh will fail, revealing the compromise.
- [ ] **Refresh tokens are stored as hashed values** in the database. Store the hash; send the plain token. (Same principle as passwords.)
- [ ] **All sensitive endpoints require authentication**. Do not rely on "security through obscurity" — assume attackers can enumerate your endpoints.
- [ ] **Authorization checks use object-level permission** (IDOR prevention). `GET /orders/{id}` must verify `order.user_id == current_user.id`, not just that the user is authenticated.
- [ ] **Admin endpoints require explicit admin role check**, not just authentication.
- [ ] **Logout invalidates the token** (token blocklist in Redis or short-lived tokens).

### Input Validation
- [ ] **All request inputs are validated via Pydantic**. Every `str` field has a `max_length`. Every `int` has a `ge` and/or `le`. This prevents buffer attacks and unexpected sizes.
- [ ] **File uploads validate MIME type from file bytes**, not from the `Content-Type` header (client-provided, untrustworthy).
- [ ] **File upload size limits enforced** before reading the full file into memory.
- [ ] **Uploaded filenames sanitized** — use UUID-based names; never use user-provided filenames as filesystem paths.
- [ ] **SQL injection impossible** — you are using an ORM with parameterized queries, not string-concatenated SQL.
- [ ] **No raw SQL with user input** without explicit parameterization.

### Network & Configuration
- [ ] **HTTPS enforced** — HTTP redirects to HTTPS; HSTS header set.
- [ ] **CORS configured correctly** — `ALLOWED_ORIGINS` does not include `*` in production. Explicit list of allowed origins.
- [ ] **`SECRET_KEY` is cryptographically random**, at least 32 bytes, and stored as an environment variable (never in source code).
- [ ] **No credentials in source code**. Check with: `git log -p | grep -i "password\|secret\|api_key"` before pushing.
- [ ] **`.env` file is in `.gitignore`**.
- [ ] **Environment variables validated at startup** (using pydantic-settings). App crashes immediately with a clear message if required config is missing.
- [ ] **Rate limiting on authentication endpoints** (login, password reset, email verification). Brute-force attacks on these are common.
- [ ] **Rate limiting on all public endpoints** to prevent scraping and DDoS.

### Data Security
- [ ] **PII data encrypted at rest** if required by compliance (GDPR, HIPAA).
- [ ] **Sensitive fields never returned in API responses** (passwords, internal IDs, PII not needed by client).
- [ ] **Database not publicly accessible** — only reachable from the application servers.
- [ ] **Redis not publicly accessible** — only reachable from the application servers.
- [ ] **S3 bucket is private** — files accessible only via presigned URLs.

---

## Performance Checklist

Performance problems are invisible until they are catastrophic. These items prevent the most common production performance failures.

### Database
- [ ] **N+1 query patterns eliminated** — use `selectinload()` or `joinedload()` for related data. Run with `echo=True` in development to see every query.
- [ ] **Database indexes on all frequently queried columns** — especially: foreign keys, `WHERE` clause columns, `ORDER BY` columns.
- [ ] **Pagination on all list endpoints** — no endpoint returns an unbounded list. Maximum page size enforced.
- [ ] **Database connection pool configured correctly** — pool size matches number of application threads/workers.
- [ ] **Long-running queries have timeouts** — `statement_timeout` set in PostgreSQL to prevent runaway queries from blocking the connection pool.
- [ ] **Migrations tested on a copy of production data** before applying to production.

### Caching
- [ ] **Redis cache on frequently read, rarely changed data** (user profiles, product listings, configuration).
- [ ] **Cache invalidation implemented** for all cached data — cache is invalidated on writes.
- [ ] **Cache TTLs are set** — no key lives forever.
- [ ] **API response caching** for expensive, idempotent GET endpoints.

### Application
- [ ] **All I/O is async** — no `time.sleep()`, no synchronous `requests.get()`, no synchronous file reads inside async route handlers.
- [ ] **File uploads streamed** — not read entirely into memory before processing.
- [ ] **Background tasks used** for all work that does not need to complete within the HTTP request cycle.
- [ ] **Response compression enabled** (gzip) — significant bandwidth savings for large JSON responses.
- [ ] **Static files served from CDN**, not from the application server.

### Infrastructure
- [ ] **Auto-scaling configured** — application scales horizontally under load.
- [ ] **Resource limits set** on containers (CPU, memory) — prevents one service from starving others.
- [ ] **Load balancer health checks configured** — unhealthy instances removed from rotation automatically.
- [ ] **Database read replicas for read-heavy workloads** — route SELECT queries to replicas.

---

## Reliability Checklist

A reliable system fails gracefully, recovers automatically, and degrades gracefully when dependencies fail.

### Retries and Idempotency
- [ ] **All external API calls have retries** with exponential backoff.
  ```python
  # Good retry pattern
  import tenacity

  @tenacity.retry(
      stop=tenacity.stop_after_attempt(3),
      wait=tenacity.wait_exponential(multiplier=1, min=1, max=10),
      retry=tenacity.retry_if_exception_type((httpx.TimeoutException, httpx.ConnectError)),
  )
  async def call_external_api(payload: dict) -> dict:
      async with httpx.AsyncClient() as client:
          response = await client.post("https://api.example.com/data", json=payload, timeout=10.0)
          response.raise_for_status()
          return response.json()
  ```
- [ ] **Idempotency keys on all mutating operations** that may be retried (payments, order creation, email sends). If the same operation is submitted twice (network retry), only one should execute.
  ```python
  # Client sends X-Idempotency-Key header
  # Server checks Redis: has this key been processed?
  # Yes → return cached result
  # No → process, store result under key, return result
  ```
- [ ] **Database mutations are idempotent** where possible — use `INSERT ... ON CONFLICT DO NOTHING` instead of checking then inserting.
- [ ] **Celery tasks are idempotent** — safe to retry without side effects.

### Circuit Breakers
- [ ] **Circuit breaker on all synchronous external service calls** (payment service, email service, push notification service).
  ```python
  from circuitbreaker import circuit

  @circuit(failure_threshold=5, recovery_timeout=30)
  async def charge_payment(amount: int, token: str) -> dict:
      ...
  ```
- [ ] **Fallback behaviour defined** for each circuit breaker — what does your app do when payments are unavailable? (Queue for retry? Show error to user? Fall back to a different provider?)

### Graceful Shutdown
- [ ] **SIGTERM handler implemented** — application completes in-flight requests before shutting down.
  ```python
  @asynccontextmanager
  async def lifespan(app: FastAPI):
      # Startup
      app.state.redis = await get_redis_client()
      yield
      # Shutdown — called on SIGTERM
      # FastAPI handles in-flight requests; we clean up resources
      await app.state.redis.aclose()
      await engine.dispose()
  ```
- [ ] **Container orchestrator pre-stop hooks** give the app time to drain connections.
  ```yaml
  # Kubernetes
  lifecycle:
    preStop:
      exec:
        command: ["sleep", "5"]  # Give load balancer time to remove pod
  terminationGracePeriodSeconds: 30
  ```
- [ ] **Celery workers stop cleanly** — `--without-heartbeat` and `--without-mingle` for faster shutdown; workers complete current task then stop.

### Database
- [ ] **Database migrations are reversible** — every `alembic upgrade` has a corresponding `alembic downgrade`.
- [ ] **Migration tested in staging** before production.
- [ ] **Database backups verified** — not just backed up, but tested restoration.
- [ ] **Connection pool has reconnect logic** — handles transient database disconnects.

### Distributed Systems
- [ ] **No global state stored in application memory** — state that must be shared across instances goes in Redis or the database.
- [ ] **Celery Beat runs as exactly one instance** — multiple Beat instances will double-trigger scheduled tasks.
- [ ] **Eventual consistency is handled** — if your system processes events asynchronously, the UI must handle states like "pending", "processing", "complete".

---

## Observability Checklist

You cannot fix what you cannot see. Observability means: when something goes wrong in production, you can diagnose it in minutes, not hours.

### Logging
- [ ] **Structured logging (JSON format)** — machine-parseable. Every log line is a JSON object.
  ```python
  import structlog

  logger = structlog.get_logger()
  logger.info("user_created", user_id=user.id, email=user.email)
  # Output: {"event": "user_created", "user_id": 123, "email": "a@b.com", "timestamp": "..."}
  ```
- [ ] **Request ID propagated through all log lines** — every request gets a UUID; every log line for that request includes it. Makes it trivial to trace a request through logs.
- [ ] **Error logs include stack traces**.
- [ ] **No sensitive data in logs** — no passwords, tokens, credit card numbers, PII.
- [ ] **Log levels used correctly** — DEBUG for development, INFO for business events, WARNING for recoverable problems, ERROR for failures.

### Metrics
- [ ] **Request rate, latency, and error rate tracked** (the "golden signals" of SRE).
- [ ] **Database query latency tracked** — slow queries are the most common production problem.
- [ ] **Cache hit rate tracked** — low hit rate means cache is not effective.
- [ ] **Background job queue depth tracked** — a growing queue means workers are falling behind.

### Tracing
- [ ] **Distributed tracing configured** (OpenTelemetry, Jaeger, or Datadog APM) for multi-service deployments — trace a request as it flows across services.

### Alerting
- [ ] **Alerts on error rate spike** (e.g., > 1% error rate for 5 minutes).
- [ ] **Alerts on p99 latency spike** (e.g., > 2 seconds for 5 minutes).
- [ ] **Alerts on disk space** (database server, log storage).
- [ ] **Dead man's switch** for critical scheduled jobs — alert if they stop running.

---

## Documentation Checklist

- [ ] **README has setup instructions** that work from a clean machine.
- [ ] **`.env.example` committed** with all required variables (no values, just names + descriptions).
- [ ] **All API endpoints documented** with `summary`, `description`, and `responses` in FastAPI.
- [ ] **All Pydantic schemas have field descriptions and examples**.
- [ ] **`CHANGELOG.md` updated** with every release (or auto-generated from Conventional Commits).
- [ ] **Architecture decision records (ADRs)** for significant design decisions — why did you choose Redis over Memcached? Why Celery over FastAPI BackgroundTasks?
- [ ] **Runbook for common operational tasks** — how to rotate the SECRET_KEY, how to run a migration, how to clear the cache.
- [ ] **Incident response playbook** — what to do when the API goes down at 3 AM.
- [ ] **API versioning documented** — what changed between v1 and v2, migration guide for clients.
- [ ] **Local development setup verified** by someone other than the author.

---

## Deployment Checklist

### Pre-Deployment
- [ ] **All tests pass** on the CI pipeline.
- [ ] **Staging environment matches production** configuration as closely as possible.
- [ ] **Feature tested in staging** by QA or the developer.
- [ ] **Database migrations reviewed** — irreversible migrations (e.g., `DROP COLUMN`) require special care.
- [ ] **Rollback plan documented** — what is the exact sequence of steps to revert this deployment?
- [ ] **Dependencies audited** — `pip audit` or `safety check` for known vulnerabilities.

### Deployment Process
- [ ] **Zero-downtime deployment strategy** — blue/green or rolling deployment. Never a hard restart that drops connections.
- [ ] **Database migrations run separately from application deployment** — deploy migration, verify, then deploy application.
- [ ] **Health check endpoint available** at `/health` — returns 200 when app is ready to serve traffic.
  ```python
  @app.get("/health", include_in_schema=False)
  async def health_check(db: AsyncSession = Depends(get_db)):
      try:
          await db.execute(text("SELECT 1"))
          return {"status": "healthy", "version": settings.APP_VERSION}
      except Exception as e:
          raise HTTPException(503, "Database unavailable")
  ```
- [ ] **Liveness vs readiness probes differentiated** (Kubernetes): liveness = is the app running? readiness = is it ready for traffic?
- [ ] **Environment variables updated** before new code is deployed (if config changes are needed).
- [ ] **SSL certificates valid** and not expiring soon.

### Post-Deployment
- [ ] **Monitor error rate** for 15 minutes after deployment.
- [ ] **Verify key user journeys** (login, main feature, payment) work end-to-end.
- [ ] **Check background job queues** — are workers processing tasks? Is queue depth growing?
- [ ] **Alert channels monitored** — be available for 30 minutes post-deployment.

---

## Retry Strategies with Exponential Backoff

### Why Exponential Backoff?

When a service fails and you immediately retry, you add load to an already-struggling service. If 1000 clients all retry at the same time, you create a thundering herd that keeps the service down.

Exponential backoff spreads retries over time, giving the service a chance to recover.

```
Attempt 1: Immediate
Attempt 2: Wait 1 second
Attempt 3: Wait 2 seconds
Attempt 4: Wait 4 seconds
Attempt 5: Wait 8 seconds (then give up)
```

With jitter (randomness added to prevent all clients retrying at the same time):
```
Attempt 2: Wait 1 ± 0.3 seconds
Attempt 3: Wait 2 ± 0.6 seconds
Attempt 4: Wait 4 ± 1.2 seconds
```

### Implementation with tenacity

```python
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
    wait_random_exponential,
    before_sleep_log,
)
import logging

logger = logging.getLogger(__name__)

@retry(
    stop=stop_after_attempt(5),
    wait=wait_random_exponential(multiplier=1, min=1, max=60),
    retry=retry_if_exception_type((httpx.TimeoutException, httpx.ConnectError)),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,  # Re-raise the last exception after all retries exhausted
)
async def resilient_api_call(endpoint: str, payload: dict) -> dict:
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(endpoint, json=payload)
        response.raise_for_status()
        return response.json()
```

---

## Idempotency Keys

An operation is idempotent if performing it multiple times has the same effect as performing it once.

This matters because:
- Network timeouts mean clients do not know if their request was received
- Clients retry — you might process the same request twice
- For money, orders, and emails, double-processing is catastrophic

### Pattern

```python
from fastapi import Header
import hashlib
import redis.asyncio as aioredis

async def ensure_idempotent(
    idempotency_key: str | None,
    redis: aioredis.Redis,
    ttl: int = 86400,  # 24 hours
) -> dict | None:
    """
    Returns cached result if this key was already processed.
    Returns None if this is a fresh request.
    """
    if not idempotency_key:
        return None  # Not using idempotency

    cache_key = f"idempotency:{idempotency_key}"
    cached = await redis.get(cache_key)
    if cached:
        return json.loads(cached)
    return None

async def mark_idempotent(
    idempotency_key: str,
    result: dict,
    redis: aioredis.Redis,
    ttl: int = 86400,
) -> None:
    """Store the result so duplicate requests return the same response."""
    cache_key = f"idempotency:{idempotency_key}"
    await redis.set(cache_key, json.dumps(result), ex=ttl)

# Usage in a payment endpoint
@router.post("/payments")
async def create_payment(
    payment_data: PaymentCreate,
    idempotency_key: str | None = Header(None, alias="X-Idempotency-Key"),
    redis: aioredis.Redis = Depends(get_redis),
):
    # Check if already processed
    cached_result = await ensure_idempotent(idempotency_key, redis)
    if cached_result:
        return cached_result  # Return exact same response as original

    # Process payment
    result = await payment_service.charge(payment_data)

    # Cache result
    if idempotency_key:
        await mark_idempotent(idempotency_key, result.model_dump(), redis)

    return result
```

---

## Quick Reference Summary

| Category | Most Commonly Missed |
|---|---|
| Security | IDOR checks on every object-level access |
| Security | S3 bucket not private |
| Performance | N+1 queries (use `echo=True` to find them) |
| Performance | Missing database indexes |
| Reliability | No retry logic on external calls |
| Reliability | Tasks not idempotent |
| Reliability | No graceful shutdown |
| Observability | No structured logging |
| Observability | No request ID in logs |
| Deployment | No health check endpoint |
| Deployment | No rollback plan |

---

*Phase 14 complete. You are now equipped for production-grade backend development.*
