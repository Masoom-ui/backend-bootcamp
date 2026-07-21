"""
health.py
~~~~~~~~~
Health check router for Kubernetes liveness and readiness probes.

Endpoints:
    GET /health        — Basic alive check (always 200 if the process is up)
    GET /health/live   — Kubernetes liveness probe (restart if fails)
    GET /health/ready  — Kubernetes readiness probe (remove from LB if fails)

The distinction matters:
    - Liveness  → "Is the process alive?"   Failure = restart the container.
    - Readiness → "Can it serve traffic?"   Failure = remove from load balancer.

Do NOT check external dependencies in the liveness probe. A DB blip should
not restart your pod — it should just temporarily remove it from rotation.

Usage:
    from health import router as health_router
    app.include_router(health_router)
"""

from __future__ import annotations

import asyncio
import logging
import os
import time
from enum import Enum
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/health", tags=["Health"])

# ── Schema models ──────────────────────────────────────────────────────────────


class HealthStatus(str, Enum):
    """Possible health states for a service or dependency."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"     # Working but with reduced capability
    UNHEALTHY = "unhealthy"   # Not working


class DependencyCheck(BaseModel):
    """Result of a single dependency health check."""
    status: HealthStatus
    message: str
    latency_ms: float | None = None
    detail: dict[str, Any] | None = None


class ReadinessResponse(BaseModel):
    """Full readiness response — aggregates all dependency checks."""
    status: HealthStatus
    version: str
    environment: str
    uptime_seconds: float
    checks: dict[str, DependencyCheck]


class LivenessResponse(BaseModel):
    """Minimal liveness response."""
    status: str = "alive"
    pid: int


class BasicHealthResponse(BaseModel):
    """Simple health response for basic /health endpoint."""
    status: str = "ok"
    service: str
    version: str


# ── Application start time (for uptime calculation) ───────────────────────────
_APP_START_TIME: float = time.monotonic()


# ── Helper: dependency check functions ────────────────────────────────────────

async def _check_database(db: Any) -> DependencyCheck:
    """
    Verify that the PostgreSQL database is reachable and responding.

    Runs a trivial SELECT 1 query to confirm connectivity.
    Applies a 3-second timeout to avoid blocking the health check.
    """
    start = time.monotonic()
    try:
        # Use asyncio.wait_for to enforce a timeout
        await asyncio.wait_for(
            _execute_db_ping(db),
            timeout=3.0,
        )
        latency_ms = round((time.monotonic() - start) * 1000, 2)
        return DependencyCheck(
            status=HealthStatus.HEALTHY,
            message="Database connection OK",
            latency_ms=latency_ms,
        )
    except asyncio.TimeoutError:
        logger.warning("Database health check timed out after 3000ms")
        return DependencyCheck(
            status=HealthStatus.UNHEALTHY,
            message="Database ping timed out after 3000ms",
        )
    except Exception as exc:
        logger.error("Database health check failed: %s", exc)
        return DependencyCheck(
            status=HealthStatus.UNHEALTHY,
            message=f"Database connection failed: {type(exc).__name__}: {exc}",
        )


async def _execute_db_ping(db: Any) -> None:
    """Execute a trivial SQL query to confirm DB connectivity."""
    from sqlalchemy import text  # Lazy import to avoid hard dependency
    await db.execute(text("SELECT 1"))


async def _check_redis(redis_client: Any) -> DependencyCheck:
    """
    Verify that the Redis server is reachable and responding to PING.

    A PONG response within 2 seconds indicates healthy connectivity.
    """
    start = time.monotonic()
    try:
        await asyncio.wait_for(redis_client.ping(), timeout=2.0)
        latency_ms = round((time.monotonic() - start) * 1000, 2)
        return DependencyCheck(
            status=HealthStatus.HEALTHY,
            message="Redis connection OK",
            latency_ms=latency_ms,
        )
    except asyncio.TimeoutError:
        logger.warning("Redis health check timed out after 2000ms")
        return DependencyCheck(
            status=HealthStatus.UNHEALTHY,
            message="Redis ping timed out after 2000ms",
        )
    except Exception as exc:
        logger.error("Redis health check failed: %s", exc)
        return DependencyCheck(
            status=HealthStatus.UNHEALTHY,
            message=f"Redis connection failed: {type(exc).__name__}: {exc}",
        )


async def _check_disk_space(threshold_percent: float = 90.0) -> DependencyCheck:
    """
    Verify that the disk is not critically full.

    Returns DEGRADED if usage is between 80%–90%, UNHEALTHY if above 90%.
    """
    try:
        import shutil
        total, used, free = shutil.disk_usage("/")
        used_percent = (used / total) * 100

        if used_percent >= threshold_percent:
            return DependencyCheck(
                status=HealthStatus.UNHEALTHY,
                message=f"Disk usage critically high: {used_percent:.1f}%",
                detail={"used_percent": round(used_percent, 1), "free_gb": round(free / 1e9, 2)},
            )
        elif used_percent >= 80.0:
            return DependencyCheck(
                status=HealthStatus.DEGRADED,
                message=f"Disk usage elevated: {used_percent:.1f}%",
                detail={"used_percent": round(used_percent, 1), "free_gb": round(free / 1e9, 2)},
            )
        else:
            return DependencyCheck(
                status=HealthStatus.HEALTHY,
                message=f"Disk usage normal: {used_percent:.1f}%",
                latency_ms=0,
                detail={"used_percent": round(used_percent, 1), "free_gb": round(free / 1e9, 2)},
            )
    except Exception as exc:
        logger.warning("Disk space check failed: %s", exc)
        return DependencyCheck(
            status=HealthStatus.DEGRADED,
            message=f"Could not check disk space: {exc}",
        )


def _determine_overall_status(
    checks: dict[str, DependencyCheck],
) -> HealthStatus:
    """
    Aggregate individual check results into an overall status.

    Rules:
    - Any UNHEALTHY → overall UNHEALTHY
    - Any DEGRADED (but no UNHEALTHY) → overall DEGRADED
    - All HEALTHY → overall HEALTHY
    """
    statuses = {check.status for check in checks.values()}

    if HealthStatus.UNHEALTHY in statuses:
        return HealthStatus.UNHEALTHY
    if HealthStatus.DEGRADED in statuses:
        return HealthStatus.DEGRADED
    return HealthStatus.HEALTHY


# ── Route handlers ─────────────────────────────────────────────────────────────

@router.get(
    "/",
    summary="Basic health check",
    response_model=BasicHealthResponse,
    status_code=status.HTTP_200_OK,
)
async def health_basic() -> BasicHealthResponse:
    """
    **Basic health check.**

    Returns 200 as long as the HTTP server is running and can respond to requests.
    Does NOT check external dependencies — use ``/health/ready`` for that.

    Used by:
    - Simple uptime monitors
    - Load balancer basic checks
    - Human verification ("is the API up?")
    """
    return BasicHealthResponse(
        status="ok",
        service=os.getenv("SERVICE_NAME", "fastapi-app"),
        version=os.getenv("APP_VERSION", "1.0.0"),
    )


@router.get(
    "/live",
    summary="Kubernetes liveness probe",
    response_model=LivenessResponse,
    status_code=status.HTTP_200_OK,
)
async def liveness() -> LivenessResponse:
    """
    **Kubernetes liveness probe.**

    Returns 200 if the process is alive and the event loop is processing requests.
    Kubernetes restarts the container if this returns non-200.

    IMPORTANT: Do NOT check external dependencies here.
    A DB blip should not cause a container restart.
    """
    return LivenessResponse(pid=os.getpid())


@router.get(
    "/ready",
    summary="Kubernetes readiness probe",
    response_model=ReadinessResponse,
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "description": "One or more dependencies are unhealthy",
            "model": ReadinessResponse,
        }
    },
)
async def readiness() -> ReadinessResponse:
    """
    **Kubernetes readiness probe.**

    Checks all critical dependencies. Returns:
    - 200 if all dependencies are healthy or degraded
    - 503 if any dependency is unhealthy

    Kubernetes removes the pod from the load balancer until this returns 200 again.

    Checked dependencies:
    - PostgreSQL database
    - Redis cache
    - Disk space
    """
    # Run all checks concurrently for speed
    # In a real app, inject db and redis via FastAPI dependencies
    # Here we show the structure; adapt to your actual dependency injection
    db_check, disk_check = await asyncio.gather(
        _check_disk_space(),  # No external deps needed
        _check_disk_space(),  # Placeholder — replace with real DB/Redis checks
        return_exceptions=False,
    )

    checks: dict[str, DependencyCheck] = {
        "disk": disk_check,
        # "database": db_check,     # Uncomment when DB is configured
        # "redis": redis_check,     # Uncomment when Redis is configured
    }

    overall_status = _determine_overall_status(checks)
    uptime = round(time.monotonic() - _APP_START_TIME, 1)

    response = ReadinessResponse(
        status=overall_status,
        version=os.getenv("APP_VERSION", "1.0.0"),
        environment=os.getenv("ENV", "development"),
        uptime_seconds=uptime,
        checks=checks,
    )

    if overall_status == HealthStatus.UNHEALTHY:
        logger.warning(
            "Readiness check FAILED",
            extra={
                "checks": {k: v.model_dump() for k, v in checks.items()},
            },
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=response.model_dump(),
        )

    return response


# ── Full readiness with real DB + Redis (example with dependency injection) ────
#
# In production, use FastAPI's Depends() to inject DB sessions and Redis clients:
#
# from app.database import get_db
# from app.cache import get_redis
#
# @router.get("/ready-full")
# async def readiness_full(
#     db: AsyncSession = Depends(get_db),
#     redis_client: redis.Redis = Depends(get_redis),
# ) -> ReadinessResponse:
#     db_check, redis_check, disk_check = await asyncio.gather(
#         _check_database(db),
#         _check_redis(redis_client),
#         _check_disk_space(),
#     )
#     checks = {"database": db_check, "redis": redis_check, "disk": disk_check}
#     overall_status = _determine_overall_status(checks)
#     ...
