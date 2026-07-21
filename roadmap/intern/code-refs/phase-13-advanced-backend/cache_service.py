"""
cache_service.py — Async Redis Caching Service

Production-ready caching service for FastAPI applications using async Redis.
Provides a CacheService class, a cache decorator for routes, and usage examples.

Install: pip install "redis[asyncio]" hiredis
"""

from __future__ import annotations

import functools
import hashlib
import json
import logging
from collections.abc import Callable
from typing import Any, Optional, TypeVar

import redis.asyncio as aioredis
from fastapi import Depends, Request

logger = logging.getLogger(__name__)

F = TypeVar("F", bound=Callable[..., Any])

# ---------------------------------------------------------------------------
# Redis client factory
# ---------------------------------------------------------------------------

_redis_client: aioredis.Redis | None = None


async def get_redis_client(
    url: str = "redis://localhost:6379",
    max_connections: int = 20,
    decode_responses: bool = True,
) -> aioredis.Redis:
    """
    Return a singleton async Redis client with a connection pool.

    Args:
        url:             Redis connection URL.
        max_connections: Maximum pool size.
        decode_responses: Whether to decode bytes responses to strings.

    Returns:
        An async Redis client instance.
    """
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(
            url,
            decode_responses=decode_responses,
            max_connections=max_connections,
            socket_timeout=5,
            socket_connect_timeout=5,
            retry_on_timeout=True,
        )
        # Verify connectivity on startup
        try:
            await _redis_client.ping()
            logger.info("Redis connection established at %s", url)
        except Exception as exc:
            logger.error("Redis connection failed: %s", exc)
            _redis_client = None
            raise

    return _redis_client


async def close_redis_client() -> None:
    """Close the global Redis client. Call during application shutdown."""
    global _redis_client
    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None
        logger.info("Redis connection closed")


# ---------------------------------------------------------------------------
# Dependency for FastAPI
# ---------------------------------------------------------------------------


async def get_redis(request: Request) -> aioredis.Redis:
    """
    FastAPI dependency that provides a Redis client from the app state.

    Usage in routes:
        @router.get("/example")
        async def example(redis: aioredis.Redis = Depends(get_redis)):
            ...

    Wire up in lifespan:
        app.state.redis = await get_redis_client()
    """
    return request.app.state.redis


# ---------------------------------------------------------------------------
# CacheService
# ---------------------------------------------------------------------------


class CacheService:
    """
    High-level async caching service wrapping aioredis.

    All values are serialized as JSON. Callers pass Python dicts/lists;
    the service handles serialization and deserialization transparently.

    Example:
        cache = CacheService(redis_client)

        # Store a value for 5 minutes
        await cache.set("user:123:profile", {"name": "Alice"}, ttl=300)

        # Retrieve (returns None on cache miss)
        profile = await cache.get("user:123:profile")

        # Delete
        await cache.delete("user:123:profile")

        # Invalidate all keys matching a pattern
        await cache.invalidate_pattern("user:123:*")
    """

    def __init__(self, redis: aioredis.Redis) -> None:
        self._redis = redis

    # ------------------------------------------------------------------
    # Core operations
    # ------------------------------------------------------------------

    async def get(self, key: str) -> Optional[Any]:
        """
        Retrieve a cached value by key.

        Returns:
            Deserialized value if key exists and has not expired, else None.
        """
        try:
            raw = await self._redis.get(key)
            if raw is None:
                logger.debug("Cache MISS: %s", key)
                return None

            logger.debug("Cache HIT: %s", key)
            return json.loads(raw)

        except aioredis.RedisError as exc:
            # Fail open — treat Redis errors as cache misses
            logger.warning("Redis GET error for key %s: %s", key, exc)
            return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: int = 300,
    ) -> bool:
        """
        Store a value in the cache.

        Args:
            key:   Cache key (use namespaced format: resource:id:field).
            value: JSON-serializable value to cache.
            ttl:   Time-to-live in seconds. Default: 5 minutes.

        Returns:
            True if stored successfully, False on error.
        """
        try:
            serialized = json.dumps(value, default=str)
            await self._redis.set(key, serialized, ex=ttl)
            logger.debug("Cache SET: %s (ttl=%ds)", key, ttl)
            return True

        except (TypeError, ValueError) as exc:
            logger.error("Cache serialization error for key %s: %s", key, exc)
            return False
        except aioredis.RedisError as exc:
            logger.warning("Redis SET error for key %s: %s", key, exc)
            return False

    async def delete(self, key: str) -> int:
        """
        Remove a key from the cache.

        Returns:
            Number of keys deleted (0 if key did not exist).
        """
        try:
            count = await self._redis.delete(key)
            logger.debug("Cache DELETE: %s (deleted=%d)", key, count)
            return count
        except aioredis.RedisError as exc:
            logger.warning("Redis DELETE error for key %s: %s", key, exc)
            return 0

    async def invalidate_pattern(self, pattern: str) -> int:
        """
        Delete all keys matching a glob pattern.

        WARNING: Uses SCAN, not KEYS. Safe for production because SCAN is
        non-blocking (iterates in batches), unlike KEYS which blocks the
        entire Redis server.

        Args:
            pattern: Glob pattern (e.g., "user:123:*", "api:/users:*").

        Returns:
            Number of keys deleted.
        """
        deleted_count = 0
        cursor = 0

        try:
            while True:
                cursor, keys = await self._redis.scan(
                    cursor=cursor,
                    match=pattern,
                    count=100,  # Batch size
                )
                if keys:
                    deleted_count += await self._redis.delete(*keys)
                if cursor == 0:
                    break

            logger.info(
                "Cache invalidate_pattern: %s → deleted %d keys",
                pattern,
                deleted_count,
            )
            return deleted_count

        except aioredis.RedisError as exc:
            logger.warning("Redis SCAN error for pattern %s: %s", pattern, exc)
            return deleted_count

    async def exists(self, key: str) -> bool:
        """Check whether a key exists in cache."""
        try:
            return bool(await self._redis.exists(key))
        except aioredis.RedisError:
            return False

    async def ttl(self, key: str) -> int:
        """
        Return the remaining TTL for a key in seconds.

        Returns:
            Remaining seconds, -1 if key has no expiry, -2 if key does not exist.
        """
        try:
            return await self._redis.ttl(key)
        except aioredis.RedisError:
            return -2

    async def increment(self, key: str, amount: int = 1, ttl: int | None = None) -> int:
        """
        Atomically increment a counter. Creates the key if it does not exist.

        Useful for rate-limit counters, hit counters, etc.

        Args:
            key:    Cache key.
            amount: Amount to increment by.
            ttl:    If set, applies an expiry on the key.

        Returns:
            New value after increment.
        """
        try:
            pipe = self._redis.pipeline()
            pipe.incrby(key, amount)
            if ttl is not None:
                pipe.expire(key, ttl)
            results = await pipe.execute()
            return results[0]
        except aioredis.RedisError as exc:
            logger.warning("Redis INCR error for key %s: %s", key, exc)
            return 0

    # ------------------------------------------------------------------
    # Convenience: hash operations (for structured objects)
    # ------------------------------------------------------------------

    async def hset(self, key: str, mapping: dict[str, Any], ttl: int = 300) -> None:
        """Store a dict as a Redis hash. Fields are individually accessible."""
        try:
            str_mapping = {k: json.dumps(v, default=str) for k, v in mapping.items()}
            pipe = self._redis.pipeline()
            pipe.hset(key, mapping=str_mapping)
            pipe.expire(key, ttl)
            await pipe.execute()
        except aioredis.RedisError as exc:
            logger.warning("Redis HSET error for key %s: %s", key, exc)

    async def hget(self, key: str, field: str) -> Optional[Any]:
        """Get a single field from a Redis hash."""
        try:
            raw = await self._redis.hget(key, field)
            return json.loads(raw) if raw is not None else None
        except aioredis.RedisError:
            return None

    async def hgetall(self, key: str) -> dict[str, Any]:
        """Get all fields from a Redis hash."""
        try:
            raw = await self._redis.hgetall(key)
            return {k: json.loads(v) for k, v in raw.items()}
        except aioredis.RedisError:
            return {}


# ---------------------------------------------------------------------------
# Cache Decorator for FastAPI Routes
# ---------------------------------------------------------------------------


def cached(
    ttl: int = 300,
    key_prefix: str = "",
    vary_on_user: bool = False,
) -> Callable[[F], F]:
    """
    Decorator to cache the return value of a FastAPI route or service method.

    Args:
        ttl:           Time-to-live in seconds.
        key_prefix:    Optional prefix for the cache key.
        vary_on_user:  If True, include the current user ID in the key
                       (so each user gets their own cached copy).

    Usage:
        @router.get("/products/{product_id}")
        @cached(ttl=600, key_prefix="product")
        async def get_product(
            product_id: int,
            redis: aioredis.Redis = Depends(get_redis),
        ):
            return await product_service.get(product_id)

    Cache key is derived from:
        {key_prefix}:{function_name}:{sha256(args+kwargs)}
    """

    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            # Extract redis client from kwargs (injected by FastAPI DI)
            redis = kwargs.get("redis")
            if redis is None:
                # Fall through without caching if Redis not available
                return await func(*args, **kwargs)

            cache = CacheService(redis)

            # Build cache key from function name + args
            key_parts = [key_prefix or func.__name__]

            if vary_on_user:
                current_user = kwargs.get("current_user")
                if current_user:
                    key_parts.append(f"uid={current_user.id}")

            # Hash the arguments for a compact, safe key component
            arg_signature = json.dumps(
                {"args": [str(a) for a in args], "kwargs": {k: str(v) for k, v in kwargs.items() if k != "redis"}},
                sort_keys=True,
            )
            key_parts.append(hashlib.sha256(arg_signature.encode()).hexdigest()[:16])

            cache_key = ":".join(key_parts)

            # Check cache
            cached_value = await cache.get(cache_key)
            if cached_value is not None:
                return cached_value

            # Cache miss — call the function
            result = await func(*args, **kwargs)

            # Store result (handle Pydantic models)
            if hasattr(result, "model_dump"):
                storable = result.model_dump()
            elif hasattr(result, "dict"):
                storable = result.dict()
            else:
                storable = result

            await cache.set(cache_key, storable, ttl=ttl)
            return result

        return wrapper  # type: ignore[return-value]

    return decorator


# ---------------------------------------------------------------------------
# User Profile Caching Example
# ---------------------------------------------------------------------------


async def get_cached_user_profile(
    user_id: int,
    db: Any,  # AsyncSession
    redis: aioredis.Redis,
) -> dict:
    """
    Cache-Aside pattern for user profile.

    1. Check Redis for cached profile.
    2. On miss: query DB, store in Redis, return.
    3. On hit: return cached data directly.

    Args:
        user_id: The user's ID.
        db:      SQLAlchemy async session (for cache miss fallback).
        redis:   Async Redis client.

    Returns:
        User profile as a dict.
    """
    cache = CacheService(redis)
    cache_key = f"user:{user_id}:profile"

    # --- Step 1: Check cache ---
    cached_profile = await cache.get(cache_key)
    if cached_profile is not None:
        return cached_profile

    # --- Step 2: Cache miss — fetch from database ---
    from sqlalchemy import select
    from app.models.user import User  # adjust import to your project

    user = await db.get(User, user_id)
    if user is None:
        raise ValueError(f"User {user_id} not found")

    profile = {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "created_at": user.created_at.isoformat(),
        "is_active": user.is_active,
    }

    # --- Step 3: Store in cache ---
    await cache.set(cache_key, profile, ttl=300)  # 5 minutes

    return profile


async def invalidate_user_profile_cache(user_id: int, redis: aioredis.Redis) -> None:
    """
    Invalidate all cached data for a user.
    Call this whenever user data is updated.

    Args:
        user_id: The user whose cache should be cleared.
        redis:   Async Redis client.
    """
    cache = CacheService(redis)
    await cache.invalidate_pattern(f"user:{user_id}:*")
    logger.info("Invalidated all cache for user %d", user_id)


# ---------------------------------------------------------------------------
# FastAPI Lifespan Integration
# ---------------------------------------------------------------------------

# In your main.py:
#
# from contextlib import asynccontextmanager
# from fastapi import FastAPI
# from app.cache_service import get_redis_client, close_redis_client
#
# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     app.state.redis = await get_redis_client(url=settings.REDIS_URL)
#     yield
#     await close_redis_client()
#
# app = FastAPI(lifespan=lifespan)
