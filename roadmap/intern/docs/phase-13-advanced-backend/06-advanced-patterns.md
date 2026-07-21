# Multi-tenancy, Rate Limiting, API Versioning & Microservices

## Table of Contents
- [Multi-Tenant Architecture](#multi-tenant-architecture)
- [Rate Limiting — Deep Dive](#rate-limiting-deep-dive)
- [API Versioning](#api-versioning)
- [Microservices Overview](#microservices-overview)

---

## Multi-Tenant Architecture

### What Is Multi-Tenancy?

Multi-tenancy is a software architecture where a single application serves multiple customers ("tenants"), with each tenant's data isolated from others. This is the foundation of SaaS (Software-as-a-Service).

Think of a Google Workspace: thousands of companies use the same software, but Company A cannot see Company B's emails, documents, or users. They are all "tenants" of the same multi-tenant system.

Why it matters:
- You run one application instead of N instances
- Cheaper (shared infrastructure)
- Easier to update (one deployment updates all tenants)
- Harder to implement correctly — isolation is your responsibility

---

### Strategy 1: Shared Database, Shared Schema (Row-Level Isolation)

All tenants share the same tables. Each row has a `tenant_id` column.

```sql
CREATE TABLE users (
    id          SERIAL PRIMARY KEY,
    tenant_id   UUID NOT NULL REFERENCES tenants(id),
    email       VARCHAR UNIQUE NOT NULL,
    name        VARCHAR NOT NULL,
    created_at  TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_users_tenant ON users(tenant_id);
```

Every query must filter by `tenant_id`:

```python
async def get_users(db: AsyncSession, tenant_id: UUID) -> list[User]:
    result = await db.execute(
        select(User).where(User.tenant_id == tenant_id)
    )
    return result.scalars().all()
```

**The critical problem:** A developer forgetting `WHERE tenant_id = ?` will leak data across tenants. This is a catastrophic security bug.

**Solution — PostgreSQL Row-Level Security:**
```sql
ALTER TABLE users ENABLE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON users
    USING (tenant_id = current_setting('app.current_tenant')::UUID);
```

Now PostgreSQL itself enforces isolation at the database level:
```python
async def set_tenant_context(db: AsyncSession, tenant_id: UUID):
    await db.execute(text(f"SET app.current_tenant = '{tenant_id}'"))
```

**Pros:** Simple schema, cheap, easy to add new tenants.  
**Cons:** Data is co-located — a bad query can leak across tenants. Harder to delete or export one tenant's data.

---

### Strategy 2: Shared Database, Separate Schemas

Each tenant gets their own PostgreSQL schema (`mydb.tenant_acme.users`, `mydb.tenant_beta.users`).

```python
async def create_tenant_schema(db: AsyncSession, tenant_slug: str):
    schema_name = f"tenant_{tenant_slug}"
    await db.execute(text(f"CREATE SCHEMA {schema_name}"))
    # Run migrations for this schema
    await run_migrations(schema=schema_name)

async def get_tenant_db_session(tenant_slug: str) -> AsyncSession:
    engine = create_async_engine(settings.DATABASE_URL)
    async with AsyncSession(engine) as session:
        # Set search_path so all queries use this tenant's schema
        await session.execute(text(f"SET search_path TO tenant_{tenant_slug}, public"))
        yield session
```

**Pros:** Stronger isolation than row-level, easier to export/delete tenant data.  
**Cons:** Migration complexity (must run migrations for every tenant schema), more DB objects.

---

### Strategy 3: Separate Databases Per Tenant

Each tenant has a completely separate database instance.

```python
TENANT_DATABASE_URLS = {
    "acme": "postgresql+asyncpg://user:pass@db-acme/acme_db",
    "beta": "postgresql+asyncpg://user:pass@db-beta/beta_db",
}

def get_tenant_engine(tenant_id: str) -> AsyncEngine:
    url = TENANT_DATABASE_URLS.get(tenant_id)
    if not url:
        raise HTTPException(400, "Unknown tenant")
    return create_async_engine(url)
```

**Pros:** Maximum isolation, compliance-friendly (GDPR data residency), independent scaling.  
**Cons:** Expensive, complex to manage many databases, migrations are operationally complex.

---

### Tenant Identification

How does the API know which tenant a request belongs to?

**Subdomain:** `acme.myapp.com` vs `beta.myapp.com`
```python
async def get_tenant_from_subdomain(request: Request) -> Tenant:
    host = request.headers.get("host", "")
    subdomain = host.split(".")[0]
    return await tenant_service.get_by_slug(subdomain)
```

**Request Header:** `X-Tenant-ID: acme`
```python
async def get_tenant_from_header(request: Request) -> Tenant:
    tenant_id = request.headers.get("X-Tenant-ID")
    if not tenant_id:
        raise HTTPException(400, "X-Tenant-ID header required")
    return await tenant_service.get(tenant_id)
```

**JWT Claim:** Include `tenant_id` in the JWT payload.
```python
# JWT payload: {"sub": "user_123", "tenant_id": "acme", "exp": ...}
async def get_current_tenant(token: str = Depends(oauth2_scheme)) -> Tenant:
    payload = decode_jwt(token)
    return await tenant_service.get(payload["tenant_id"])
```

---

### FastAPI Tenant Middleware

```python
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

class TenantMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Resolve tenant from subdomain
        host = request.headers.get("host", "")
        subdomain = host.split(".")[0] if "." in host else None

        if subdomain and subdomain not in ("www", "api"):
            tenant = await tenant_service.get_by_slug(subdomain)
            if not tenant:
                return JSONResponse({"detail": "Unknown tenant"}, status_code=404)
            request.state.tenant = tenant
        else:
            request.state.tenant = None

        return await call_next(request)

app.add_middleware(TenantMiddleware)
```

---

## Rate Limiting — Deep Dive

### Why Rate Limiting?

Without rate limiting:
- A single user can send 10,000 requests per second and take your API down for everyone
- Scrapers can harvest your entire database in minutes
- A buggy client can accidentally DDoS your own API
- Brute-force attacks on auth endpoints become trivial

Rate limiting is a defense layer, not just a courtesy.

---

### Algorithm 1: Token Bucket

Imagine a bucket that can hold N tokens. Tokens are added at a fixed rate (e.g., 10/second). Each request consumes one token. If the bucket is empty, the request is rejected.

```
Bucket capacity: 100 tokens
Refill rate: 10 tokens/second

t=0:   Bucket has 100 tokens
t=0:   100 requests arrive → all consume tokens → bucket empty
t=0.5: 5 tokens added (refill)
t=0.5: 5 requests arrive → succeed
t=0.5: 6th request → rejected (bucket empty)
```

**Characteristic:** Allows short bursts up to bucket size, then enforces average rate.

```python
import time
import redis.asyncio as aioredis

async def token_bucket_check(
    redis: aioredis.Redis,
    key: str,
    capacity: int,
    refill_rate: float,  # tokens per second
) -> bool:
    """Returns True if request is allowed, False if rate-limited."""
    now = time.time()
    pipe = redis.pipeline()

    # Get current bucket state
    bucket = await redis.hgetall(key)
    tokens = float(bucket.get("tokens", capacity))
    last_refill = float(bucket.get("last_refill", now))

    # Calculate tokens to add since last check
    elapsed = now - last_refill
    tokens = min(capacity, tokens + elapsed * refill_rate)

    if tokens < 1:
        return False  # Rate limited

    # Consume one token
    pipe.hset(key, "tokens", tokens - 1)
    pipe.hset(key, "last_refill", now)
    pipe.expire(key, int(capacity / refill_rate) + 1)
    await pipe.execute()
    return True
```

---

### Algorithm 2: Sliding Window Counter

Tracks the exact number of requests in the last N seconds, regardless of when they were sent.

```python
async def sliding_window_check(
    redis: aioredis.Redis,
    key: str,
    limit: int,
    window_seconds: int,
) -> tuple[bool, int]:
    """Returns (allowed, current_count)."""
    now = time.time()
    window_start = now - window_seconds

    pipe = redis.pipeline()
    # Remove old entries outside the window
    pipe.zremrangebyscore(key, "-inf", window_start)
    # Count entries in window
    pipe.zcard(key)
    # Add current request with timestamp as score
    pipe.zadd(key, {f"{now}:{id(now)}": now})
    # Set key expiry
    pipe.expire(key, window_seconds + 1)
    results = await pipe.execute()

    count = results[1]
    allowed = count < limit

    if not allowed:
        # Remove the just-added entry since we are rejecting
        await redis.zremrangebyscore(key, now, now)

    return allowed, count
```

---

### Algorithm 3: Leaky Bucket

Requests flow into a "bucket" and are processed at a fixed rate. If the bucket overflows, requests are dropped. This guarantees a completely steady output rate regardless of bursts.

Used in traffic shaping at the network level. In web APIs, it is less common than token bucket or sliding window.

---

### slowapi Integration

`slowapi` is a rate-limiting library for FastAPI/Starlette, inspired by Flask-Limiter:

```bash
pip install slowapi
```

```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import FastAPI, Request

limiter = Limiter(key_func=get_remote_address)
app = FastAPI()
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.get("/login")
@limiter.limit("5/minute")           # 5 login attempts per minute per IP
async def login(request: Request, credentials: LoginCredentials):
    ...

@app.get("/api/data")
@limiter.limit("100/minute;1000/hour")  # Multiple limits
async def get_data(request: Request):
    ...
```

Per-user rate limiting (requires auth dependency):

```python
def get_user_identifier(request: Request) -> str:
    user = getattr(request.state, "user", None)
    if user:
        return f"user:{user.id}"
    return get_remote_address(request)

user_limiter = Limiter(key_func=get_user_identifier)
```

---

### Redis-Backed Distributed Rate Limiting

For multi-instance deployments, rate limiting state must be in Redis:

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

# Redis-backed storage
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri="redis://localhost:6379",
)
```

This ensures that rate limit counters are shared across all API instances.

---

## API Versioning

### Why API Versioning Matters

Once you publish an API and clients depend on it, you cannot change it without breaking those clients. API versioning gives you the ability to evolve your API while maintaining backward compatibility.

The biggest mistake: **not versioning from day one**. Adding versioning after the fact is painful.

---

### Strategy 1: URI Versioning

The version is in the URL path. Most common, most visible.

```
/api/v1/users
/api/v2/users
/api/v1/products
```

```python
from fastapi import FastAPI, APIRouter

app = FastAPI()

v1_router = APIRouter(prefix="/api/v1")
v2_router = APIRouter(prefix="/api/v2")

@v1_router.get("/users")
async def list_users_v1():
    return {"version": "v1", "users": [...]}

@v2_router.get("/users")
async def list_users_v2():
    # v2 returns paginated response
    return {"version": "v2", "items": [...], "total": 42, "page": 1}

app.include_router(v1_router)
app.include_router(v2_router)
```

**Pros:** Simple, explicit, easy to test with curl.  
**Cons:** URLs feel "dirty" to purists; same resource has two URLs.

---

### Strategy 2: Header Versioning

Version is passed in a request header.

```
GET /api/users
API-Version: 2
```

```python
from fastapi import Header, HTTPException

@router.get("/users")
async def list_users(api_version: str = Header("1", alias="API-Version")):
    if api_version == "2":
        return await list_users_v2()
    elif api_version == "1":
        return await list_users_v1()
    else:
        raise HTTPException(400, f"Unsupported API version: {api_version}")
```

**Pros:** Clean URLs.  
**Cons:** Not visible in URL — harder to test, debug, and share links; requires custom middleware for full support.

---

### Strategy 3: Accept Header Versioning

Use HTTP content negotiation:

```
GET /api/users
Accept: application/vnd.myapp.v2+json
```

```python
@router.get("/users")
async def list_users(accept: str = Header("application/json")):
    if "v2" in accept:
        return await list_users_v2()
    return await list_users_v1()
```

This is the most "RESTful" approach but rarely used in practice because of complexity.

---

### Deprecation Headers

When deprecating an old version, warn clients in advance:

```python
from fastapi import Response
import datetime

@v1_router.get("/users")
async def list_users_v1(response: Response):
    # Add deprecation headers
    response.headers["Deprecation"] = "true"
    response.headers["Sunset"] = "Sat, 01 Jan 2026 00:00:00 GMT"
    response.headers["Link"] = '</api/v2/users>; rel="successor-version"'
    return await _get_users_v1()
```

Client developers can parse these headers and update their code before the deadline.

---

## Microservices Overview

### Monolith vs Microservices Tradeoffs

**Monolith:** One application, one deployment, one database.

| Monolith Pros | Monolith Cons |
|---|---|
| Simple to develop and debug | Hard to scale parts independently |
| Easy to deploy | Large codebase becomes complex |
| Simple transactions across domains | Deployment requires re-deploying everything |
| Low operational overhead | Technology lock-in (all one language) |

**Microservices:** Many small services, each responsible for one domain.

| Microservices Pros | Microservices Cons |
|---|---|
| Scale each service independently | Network calls between services add latency |
| Independent deployments | Distributed transactions are very hard |
| Technology diversity | Operational complexity (N services to monitor) |
| Small, focused codebases | Service discovery and load balancing needed |

> **Advice:** Start with a monolith. Extract to microservices when you have a proven, specific bottleneck — not before. Most startups that go microservices from day one regret it.

---

### Service Discovery

In microservices, services need to find each other. Service discovery is the mechanism.

**Client-side discovery:** Each service queries a service registry (Consul, etcd) to find the address of other services.

**Server-side discovery:** A load balancer (Nginx, Envoy, AWS ALB) handles routing; services just call a stable name.

```python
# Client-side: resolve service address from registry
import consul

c = consul.Consul()
_, data = c.catalog.service("user-service")
user_service_url = f"http://{data[0]['ServiceAddress']}:{data[0]['ServicePort']}"
```

---

### API Gateway Pattern

An API Gateway is a single entry point for all clients. It handles:
- Authentication
- Rate limiting
- Request routing to microservices
- Response aggregation
- SSL termination

```
Client
  │
  ▼
API Gateway (Kong, Traefik, AWS API Gateway, custom FastAPI gateway)
  ├──► /api/users    → User Service
  ├──► /api/orders   → Order Service
  ├──► /api/payments → Payment Service
  └──► /api/search   → Search Service
```

---

### Circuit Breaker Pattern

When Service A calls Service B, and Service B is slow or down, Service A should fail fast rather than waiting for a timeout and tying up its own resources.

A Circuit Breaker sits between the caller and the called service:

- **Closed (normal):** Requests flow through
- **Open (failure):** Requests fail immediately without calling the service
- **Half-Open (testing):** Allows a test request through; if it succeeds, closes circuit

```bash
pip install circuitbreaker
```

```python
from circuitbreaker import circuit

@circuit(failure_threshold=5, recovery_timeout=30)
async def call_payment_service(order_id: int) -> dict:
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://payment-service/charge",
            json={"order_id": order_id},
            timeout=5.0,
        )
        response.raise_for_status()
        return response.json()
```

If `call_payment_service` fails 5 times, the circuit opens. For the next 30 seconds, calls fail immediately with `CircuitBreakerError` without hitting the payment service.

---

### Saga Pattern for Distributed Transactions

In microservices, a business transaction spans multiple services. You cannot use a database transaction across services.

The **Saga pattern** breaks a distributed transaction into a sequence of local transactions, each with a compensating action (rollback).

```
Place Order Saga:
1. Reserve inventory (Inventory Service)      ← if fails: done
2. Charge payment (Payment Service)           ← if fails: release inventory
3. Create shipment (Shipment Service)         ← if fails: refund payment + release inventory
4. Send confirmation email (Email Service)    ← if fails: cancel shipment + refund + release

Each step publishes an event. Failure triggers compensating transactions.
```

This is complex. Only implement sagas when you have actually moved to microservices.

---

### Event-Driven Architecture Overview

Instead of services calling each other synchronously (REST/gRPC), they communicate by publishing and consuming events.

```
User Service                         Order Service
     │                                    │
     │ publishes: user.created              │
     │ ──────────────────────────────►     │ subscribes: user.created
     │                                    │ → create welcome discount
     │
     │ publishes: user.deleted
     │ ──────────────────────────────►     │ subscribes: user.deleted
                                          │ → cancel pending orders
```

**Benefits:** Services are decoupled, resilient to downstream failure, easy to add new consumers without changing the publisher.

**Tradeoffs:** Eventual consistency, harder to debug, more operational complexity.

Event brokers: Kafka (highest throughput, replay), RabbitMQ (routing, enterprise), Redis Streams (simple, already in your stack).

---

## Summary

| Pattern | When to use |
|---|---|
| Row-level multi-tenancy | Small-medium SaaS, simple isolation requirements |
| Schema-per-tenant | Medium SaaS, need easier data export per tenant |
| DB-per-tenant | Enterprise SaaS, compliance, data residency requirements |
| Token Bucket rate limiting | APIs that allow bursting |
| Sliding Window rate limiting | Strict per-window limits |
| URI versioning | Public APIs, start here |
| API Gateway | When you have multiple services to route and secure |
| Circuit Breaker | Any synchronous inter-service call |
| Saga | Distributed transactions across microservices |
| Event-Driven | Loose coupling, multiple consumers of same event |

---

*Phase 13 complete. Proceed to [Phase 14: Best Practices](../phase-14-best-practices/README.md)*
