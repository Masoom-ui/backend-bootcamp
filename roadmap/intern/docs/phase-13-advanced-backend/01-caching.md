# Caching with Redis

## Table of Contents
- [Easy: The Mental Model](#easy-the-mental-model)
- [Intermediate: Cache Patterns in FastAPI](#intermediate-cache-patterns-in-fastapi)
- [Advanced: Cache Invalidation, Data Structures, Clustering](#advanced-cache-invalidation-data-structures-clustering)

---

## Easy: The Mental Model

### What is Caching?

Think about how your brain works when someone asks you "What is the capital of France?"

You do not go to a library, find a geography textbook, look up the index, turn to the relevant page, and read the answer. You already know it is Paris. It is stored somewhere easily accessible. You return the answer in milliseconds.

Your brain caches facts. Caching in software is the same idea: **store the result of expensive work somewhere fast so you do not have to redo that work every time**.

Without a cache:
```
User Request → API → Database Query (50ms) → Response
```

With a cache:
```
User Request → API → Redis Lookup (0.5ms) → Response   ← cache hit
User Request → API → Redis Lookup (miss) → DB (50ms) → Redis Store → Response  ← cache miss
```

The first request after a cache miss is still slow. Every subsequent request is 100x faster.

---

### Why Caching Matters in Production

Consider a user profile endpoint. If your app has 50,000 active users and each user views their profile 10 times per day, that is 500,000 database reads per day just for profiles. If profile data changes once a day on average, 499,999 of those reads are returning identical data.

Without caching: 500,000 database queries per day for profiles  
With caching (5 minute TTL): roughly 50,000 cache misses, 450,000 cache hits

That is a **90% reduction in database load** from a single endpoint.

At scale, caching is not an optimization — it is a survival strategy. Databases are expensive and slow compared to in-memory stores. Redis can handle **1 million operations per second** on a single instance. PostgreSQL handles tens of thousands.

**Real-world impact:**
- Twitter stores timelines in Redis to serve tweets in under 10ms
- GitHub uses Redis for session storage
- Shopify uses Redis to cache storefront data

---

### Redis vs Memcached: When to Use Which

| Feature | Redis | Memcached |
|---|---|---|
| Data structures | Rich (strings, hashes, lists, sets, sorted sets, streams) | Strings only |
| Persistence | Yes (RDB and AOF) | No |
| Replication | Yes | No |
| Pub/Sub | Yes | No |
| Lua scripting | Yes | No |
| Cluster support | Redis Cluster | Only via client-side sharding |
| Use case | General purpose, sessions, queues, pub/sub | Simple key-value cache only |

**When to choose Memcached:**
- You only need simple string caching
- You want the absolute simplest operational footprint
- Your cache is purely ephemeral and you never need persistence

**When to choose Redis (almost always):**
- You need any data structure beyond strings
- You want persistence (cache survives Redis restart)
- You need Pub/Sub for real-time features
- You want to use Redis as both cache AND message broker

> **Rule of thumb:** Choose Redis. You will outgrow Memcached quickly and Redis does everything Memcached does plus much more.

---

### Installing the Redis Client

```bash
# Async Redis client (recommended for FastAPI)
pip install "redis[asyncio]" hiredis

# hiredis is a C extension that makes parsing Redis responses much faster
# Always install it in production — it is a free 2-5x speedup
```

The `redis` package now includes async support. `redis[asyncio]` installs `redis` with async extras.

---

### Basic Redis Operations

Connect to Redis and try these fundamentals:

```python
import asyncio
import redis.asyncio as aioredis

async def redis_basics():
    # Connect to Redis
    client = aioredis.from_url("redis://localhost:6379", decode_responses=True)

    # SET — store a value
    await client.set("greeting", "Hello, World!")

    # GET — retrieve a value
    value = await client.get("greeting")
    print(value)  # "Hello, World!"

    # SET with expiry (TTL in seconds)
    await client.set("session:abc123", "user_data", ex=3600)  # expires in 1 hour

    # EXPIRE — set TTL on existing key
    await client.expire("greeting", 60)  # expires in 60 seconds

    # TTL — check remaining time
    remaining = await client.ttl("greeting")
    print(f"Expires in {remaining} seconds")

    # DEL — remove a key
    await client.delete("greeting")

    # EXISTS — check if key exists
    exists = await client.exists("greeting")
    print(exists)  # 0 (False)

    # MSET / MGET — set/get multiple keys at once
    await client.mset({"key1": "val1", "key2": "val2"})
    values = await client.mget("key1", "key2", "key3")
    print(values)  # ["val1", "val2", None]

    await client.aclose()
```

---

### Key Naming Conventions

Redis keys are just strings, but naming them well is critical for maintainability. The universal convention is **colon-separated namespacing**:

```
{resource_type}:{identifier}:{sub_resource}
```

Examples:
```
user:123:profile          → cached profile for user 123
user:123:permissions      → cached permission set for user 123
session:abc123def         → session data for session ID abc123def
api:GET:/users:page=1     → cached API response
rate_limit:user:123       → rate limit counter for user 123
job:report:456:status     → status of background job 456
leaderboard:global        → sorted set for global leaderboard
```

**Anti-patterns to avoid:**
```python
# BAD — no namespace, will collide with other keys
await client.set("profile", user_data)

# BAD — unclear what 123 refers to
await client.set("123", user_data)

# BAD — spaces in key names cause parsing issues
await client.set("user profile 123", user_data)

# GOOD — clear, namespaced, predictable
await client.set("user:123:profile", user_data)
```

Use a helper to construct keys consistently:
```python
def cache_key(*parts: str) -> str:
    return ":".join(str(p) for p in parts)

key = cache_key("user", user_id, "profile")   # "user:123:profile"
```

---

## Intermediate: Cache Patterns in FastAPI

### The Cache-Aside Pattern (Most Common)

Cache-Aside is the pattern you will use 80% of the time. The application manages the cache explicitly:

```
1. Request arrives
2. Check cache → HIT? Return cached data immediately
3. MISS? → Query database
4. Store result in cache with TTL
5. Return result
```

```
         ┌─────────────────────────────────────────┐
Request  │                                         │
────────►│  Application                            │
         │                                         │
         │  1. GET cache["user:123:profile"]        │
         │         │                               │
         │    HIT  │  MISS                         │
         │    ◄────┤                               │
         │         │                               │
         │         ▼                               │
         │  2. SELECT * FROM users WHERE id=123    │
         │         │                               │
         │         ▼                               │
         │  3. SET cache["user:123:profile"] = {}  │
         │         │                               │
         │         ▼                               │
◄────────│  4. Return profile                      │
         └─────────────────────────────────────────┘
```

Implementation in FastAPI:

```python
import json
from typing import Optional
import redis.asyncio as aioredis
from fastapi import APIRouter, Depends

router = APIRouter()

async def get_redis() -> aioredis.Redis:
    client = aioredis.from_url("redis://localhost:6379", decode_responses=True)
    try:
        yield client
    finally:
        await client.aclose()

@router.get("/users/{user_id}")
async def get_user_profile(
    user_id: int,
    redis: aioredis.Redis = Depends(get_redis),
    db: AsyncSession = Depends(get_db),
):
    cache_key = f"user:{user_id}:profile"

    # Step 1: Check cache
    cached = await redis.get(cache_key)
    if cached:
        return json.loads(cached)  # cache HIT — return immediately

    # Step 2: Cache MISS — query database
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    profile_data = UserResponse.model_validate(user).model_dump()

    # Step 3: Store in cache with 5-minute TTL
    await redis.set(cache_key, json.dumps(profile_data), ex=300)

    # Step 4: Return data
    return profile_data
```

---

### Write-Through Pattern

In Write-Through, every database write also writes to cache. Cache is always up-to-date.

```
Write request → Application → Write to DB → Write to Cache → Return
```

```python
async def update_user_profile(
    user_id: int,
    update_data: UserUpdate,
    redis: aioredis.Redis = Depends(get_redis),
    db: AsyncSession = Depends(get_db),
):
    # Update database
    user = await db.get(User, user_id)
    for field, value in update_data.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    await db.commit()
    await db.refresh(user)

    # Write-through: update cache immediately
    profile_data = UserResponse.model_validate(user).model_dump()
    cache_key = f"user:{user_id}:profile"
    await redis.set(cache_key, json.dumps(profile_data), ex=300)

    return profile_data
```

**Pros:** Cache is always consistent with DB.  
**Cons:** Every write is slower (must write to both). Cache fills up with rarely-read data.

---

### Write-Behind (Write-Back) Pattern

Write to cache first, then asynchronously flush to database. Fastest for writes, but risky — if cache crashes before flush, data is lost.

```
Write request → Cache → Return (fast!) → Background task → DB
```

This pattern is rarely used for user-facing data in web applications. It is common in IoT, gaming leaderboards, and analytics — places where losing a few writes is acceptable.

---

### Cache-Through Pattern

The cache sits between the application and database. The application never talks to the database directly — only to the cache, which handles loading from DB when needed. This requires a cache library that supports it (like Spring's @Cacheable in Java). In Python, you typically implement Cache-Aside and call it done.

---

### Implementing Cache-Aside in FastAPI with Async Redis

The full production pattern with a shared Redis client:

```python
# app/core/redis.py
import redis.asyncio as aioredis
from app.core.config import settings

redis_client: aioredis.Redis | None = None

async def get_redis_client() -> aioredis.Redis:
    global redis_client
    if redis_client is None:
        redis_client = aioredis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            max_connections=20,
        )
    return redis_client

async def close_redis():
    global redis_client
    if redis_client:
        await redis_client.aclose()
        redis_client = None
```

Wire it into the FastAPI lifespan:

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.core.redis import get_redis_client, close_redis

@asynccontextmanager
async def lifespan(app: FastAPI):
    await get_redis_client()  # Initialize on startup
    yield
    await close_redis()       # Clean up on shutdown

app = FastAPI(lifespan=lifespan)
```

---

### TTL Strategy — How Long Should Data Live?

TTL (Time-To-Live) is how long a cached value exists before it is automatically expired.

| Data type | Recommended TTL | Reasoning |
|---|---|---|
| User profile | 5–15 minutes | Changes infrequently, staleness acceptable |
| User permissions | 1–5 minutes | Security sensitive — should not be too stale |
| Product listings | 10–30 minutes | Changes occasionally |
| Homepage data | 5 minutes | Shared across many users |
| Search results | 2–5 minutes | Data changes, freshness matters |
| Rate limit counters | Per-window (60s) | Must expire with the window |
| Session tokens | Match JWT expiry | Should expire when session does |
| Static reference data (countries) | 24 hours | Changes almost never |

**Rules of thumb:**
1. Shorter TTL = more cache misses = more DB load = fresher data
2. Longer TTL = fewer cache misses = less DB load = staler data
3. If data correctness is critical, shorten TTL or use event-based invalidation
4. If data is read often but changed rarely, use a longer TTL

---

### Distributed Cache — Multiple App Instances, One Redis

When you run multiple FastAPI instances (e.g., 4 containers behind a load balancer), they all share the same Redis. This is why Redis-based caching works at scale.

```
        ┌──────────────┐
        │  Load Balancer│
        └──────┬───────┘
               │
    ┌──────────┼──────────┐
    │          │          │
    ▼          ▼          ▼
┌────────┐ ┌────────┐ ┌────────┐
│FastAPI │ │FastAPI │ │FastAPI │
│instance│ │instance│ │instance│
└────┬───┘ └────┬───┘ └────┬───┘
     └──────────┼──────────┘
                │
         ┌──────▼──────┐
         │    Redis    │
         │  (shared)   │
         └─────────────┘
```

User hits instance 1, their data is cached. User's next request hits instance 3 — still gets the cached data. This is the power of a distributed cache.

---

## Advanced: Cache Invalidation, Data Structures, Clustering

### Cache Invalidation — "The Hardest Problem in Computer Science"

Phil Karlton famously said: *"There are only two hard things in computer science: cache invalidation and naming things."*

The problem: cached data becomes stale. If a user updates their profile, the cache still has the old data. Until the TTL expires, reads return wrong data.

**Strategy 1: Time-Based Expiry**

Simply set a TTL and accept that data may be up to `TTL` seconds stale. This is fine for most cases.

```python
# Accept up to 5 minutes of staleness
await redis.set(f"user:{user_id}:profile", data, ex=300)
```

**Strategy 2: Event-Based Invalidation**

When data changes, explicitly delete the cache entry.

```python
async def update_user_profile(user_id: int, update_data: UserUpdate, ...):
    # Update DB
    await user_service.update(user_id, update_data)

    # Invalidate cache immediately
    await redis.delete(f"user:{user_id}:profile")
    # Next read will be a cache miss and will re-populate from DB
```

This ensures reads are always fresh after a write. The tradeoff: one extra cache miss per write (the first read after update hits the DB).

**Strategy 3: Cache Tags / Groups**

When multiple keys should be invalidated together (e.g., all cache for a user), use tags:

```python
# Store tag memberships as Redis sets
async def cache_with_tag(key: str, value: str, tag: str, ttl: int):
    pipe = redis.pipeline()
    pipe.set(key, value, ex=ttl)
    pipe.sadd(f"tag:{tag}", key)      # Add key to tag set
    pipe.expire(f"tag:{tag}", ttl)    # Tag set expires too
    await pipe.execute()

async def invalidate_tag(tag: str):
    keys = await redis.smembers(f"tag:{tag}")
    if keys:
        await redis.delete(*keys)
    await redis.delete(f"tag:{tag}")

# Usage
await cache_with_tag("user:123:profile", data, tag="user:123", ttl=300)
await cache_with_tag("user:123:posts", data, tag="user:123", ttl=300)

# Invalidate all user:123 cache at once
await invalidate_tag("user:123")
```

---

### Redis Data Structures

Redis is not just a key-value store. It has rich data structures, each optimized for specific patterns:

**String** — Basic key-value. For single values, counters, serialized JSON.
```python
await redis.set("user:123:name", "Alice")
await redis.incr("counter:api_calls")        # atomic increment
await redis.incrby("counter:api_calls", 10)  # increment by N
```

**Hash** — Field-value pairs within one key. Like a mini-dict. Efficient for objects.
```python
await redis.hset("user:123", mapping={"name": "Alice", "email": "a@b.com"})
await redis.hget("user:123", "name")          # "Alice"
await redis.hgetall("user:123")               # {"name": "Alice", "email": "..."}
await redis.hincrby("user:123", "login_count", 1)
```

**List** — Ordered list, push/pop from either end. Use for queues and activity feeds.
```python
await redis.lpush("notifications:123", "You have a new message")
await redis.lrange("notifications:123", 0, 9)   # Get first 10
await redis.rpop("queue:emails")                 # Pop from right (FIFO queue)
```

**Set** — Unordered, unique members. Use for tags, followers, online users.
```python
await redis.sadd("online_users", "123", "456", "789")
await redis.sismember("online_users", "123")     # True/False
await redis.smembers("online_users")             # All members
await redis.srem("online_users", "123")          # Remove
```

**Sorted Set (ZSet)** — Like a set but each member has a score. Ordered by score. Use for leaderboards, rate limiting.
```python
await redis.zadd("leaderboard", {"alice": 9500, "bob": 8200, "carol": 9800})
await redis.zrange("leaderboard", 0, 9, withscores=True, rev=True)  # Top 10
await redis.zincrby("leaderboard", 100, "alice")   # Add 100 to alice's score
await redis.zrank("leaderboard", "alice")           # alice's rank (0-indexed)
```

**Stream** — Append-only log. Use for event sourcing and message streaming.
```python
await redis.xadd("events:user_actions", {"user_id": "123", "action": "login"})
await redis.xread(streams={"events:user_actions": "0"}, count=100)
```

---

### Caching Strategies for Common Patterns

**Rate Limiting with Sorted Set Sliding Window:**
```python
import time

async def is_rate_limited(user_id: int, limit: int, window_seconds: int) -> bool:
    key = f"rate_limit:{user_id}"
    now = time.time()
    window_start = now - window_seconds

    pipe = redis.pipeline()
    # Remove old entries outside the window
    pipe.zremrangebyscore(key, 0, window_start)
    # Count remaining entries
    pipe.zcard(key)
    # Add current request
    pipe.zadd(key, {str(now): now})
    # Set expiry
    pipe.expire(key, window_seconds)
    results = await pipe.execute()

    request_count = results[1]
    return request_count >= limit
```

**Session Storage:**
```python
async def store_session(session_id: str, user_data: dict, ttl: int = 3600):
    await redis.hset(f"session:{session_id}", mapping=user_data)
    await redis.expire(f"session:{session_id}", ttl)

async def get_session(session_id: str) -> dict | None:
    data = await redis.hgetall(f"session:{session_id}")
    return data if data else None
```

---

### Redis Persistence: RDB vs AOF

Redis is in-memory, but it can persist to disk in two ways:

**RDB (Redis Database Backup)** — Point-in-time snapshots. Redis forks a process and writes the entire dataset to disk periodically. Fast to restore, compact file. Risk: data between snapshots is lost if Redis crashes.

```
save 900 1     # Save if at least 1 key changed in 900 seconds
save 300 10    # Save if at least 10 keys changed in 300 seconds
save 60 10000  # Save if at least 10000 keys changed in 60 seconds
```

**AOF (Append Only File)** — Logs every write command. Replay on restart to reconstruct state. Slower, larger files, but near-zero data loss.

```
appendonly yes
appendfsync everysec  # Flush to disk every second (balance of safety/performance)
```

**Production recommendation:** Use both (`appendonly yes` + `save` config). AOF provides safety, RDB provides fast restarts.

---

### Redis Sentinel vs Redis Cluster

**Redis Sentinel** — High availability for a single Redis master with replicas.
- 1 master + N replicas
- Sentinels monitor master and promote a replica if master fails
- No horizontal scaling — single master handles all writes
- Use when: you need HA but data fits on one node

**Redis Cluster** — Horizontal sharding across multiple masters.
- Data split across N shards using consistent hashing
- Each shard has its own replicas
- Can handle datasets larger than one machine's RAM
- Use when: data exceeds single-node capacity or you need multi-master writes

For most web applications, **Redis Sentinel** is sufficient. Redis Cluster is for large-scale systems with tens of GBs of cached data.

```
Sentinel topology:
  
  [Sentinel 1]  [Sentinel 2]  [Sentinel 3]
       │               │               │
       └───────────────┼───────────────┘
                       │
              ┌────────▼────────┐
              │   Master Redis  │
              └────────┬────────┘
                       │ replicates to
              ┌────────┴────────┐
              │                 │
         [Replica 1]       [Replica 2]
```

---

### Summary Checklist

Before calling your caching implementation "done," verify:

- [ ] Cache keys follow `resource:id:subresource` naming
- [ ] TTL is set on every key (nothing lives forever)
- [ ] Cache invalidation happens on every write to that data
- [ ] Redis connection is pooled and shared (not re-created per request)
- [ ] Fallback works if Redis is unavailable (fail open, not closed)
- [ ] Sensitive data is not cached in plaintext (or Redis is on private network)
- [ ] Cache key includes all dimensions that make data unique (user_id, tenant_id, etc.)

---

*Next: [Background Jobs with Celery](./02-background-jobs.md)*
