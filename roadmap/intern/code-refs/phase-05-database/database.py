"""
Database Setup — Async Engine, Session, and FastAPI Dependency
==============================================================
This module configures the SQLAlchemy async connection to PostgreSQL.

Usage in FastAPI routes:
    from database import get_db
    from sqlalchemy.ext.asyncio import AsyncSession

    @router.get("/items")
    async def list_items(db: AsyncSession = Depends(get_db)):
        ...
"""

import logging
from collections.abc import AsyncGenerator
from typing import Optional

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import AsyncAdaptedQueuePool

from models import Base

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────────────
# CONFIGURATION
# ──────────────────────────────────────────────────────────────────────────────

# Load from environment variables in production. Use python-dotenv locally:
#   pip install python-dotenv
#   from dotenv import load_dotenv; load_dotenv()
import os

DATABASE_URL: str = os.environ.get(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:password@localhost:5432/hrms_dev",
)

# Never include "postgresql://" — asyncpg requires "postgresql+asyncpg://"
# Production example: "postgresql+asyncpg://user:pass@db.host:5432/hrms_prod?ssl=require"


# ──────────────────────────────────────────────────────────────────────────────
# ENGINE
# ──────────────────────────────────────────────────────────────────────────────

def create_engine(
    url: str = DATABASE_URL,
    *,
    echo: bool = False,
    pool_size: int = 10,
    max_overflow: int = 20,
    pool_timeout: int = 30,
    pool_recycle: int = 3600,
) -> AsyncEngine:
    """
    Create the SQLAlchemy async engine.

    Args:
        url: Database connection URL.
        echo: If True, log all generated SQL statements. Disable in production.
        pool_size: Number of connections to maintain in pool permanently.
        max_overflow: Extra connections allowed above pool_size during peak.
        pool_timeout: Seconds to wait for available connection before raising error.
        pool_recycle: Seconds after which a connection is recycled (avoids stale connections).

    Returns:
        Configured AsyncEngine instance.
    """
    engine = create_async_engine(
        url,
        echo=echo,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_timeout=pool_timeout,
        pool_recycle=pool_recycle,
        pool_pre_ping=True,          # Validate connection health before checkout
        poolclass=AsyncAdaptedQueuePool,
    )
    return engine


# Singleton engine — shared across the entire application lifecycle
engine: AsyncEngine = create_engine(
    echo=os.environ.get("SQL_ECHO", "false").lower() == "true"
)


# ──────────────────────────────────────────────────────────────────────────────
# SESSION FACTORY
# ──────────────────────────────────────────────────────────────────────────────

AsyncSessionLocal: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    autocommit=False,         # We manage commits manually
    autoflush=False,          # We flush manually before queries that need fresh data
    expire_on_commit=False,   # Keep model instances usable after commit
)


# ──────────────────────────────────────────────────────────────────────────────
# FASTAPI DEPENDENCY
# ──────────────────────────────────────────────────────────────────────────────

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency that provides a database session for a single request.

    - Automatically commits on success.
    - Automatically rolls back on any exception.
    - Always closes the session, returning the connection to the pool.

    Usage:
        @router.get("/users")
        async def get_users(db: AsyncSession = Depends(get_db)):
            result = await db.execute(select(User))
            return result.scalars().all()
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ──────────────────────────────────────────────────────────────────────────────
# DATABASE INITIALIZATION
# ──────────────────────────────────────────────────────────────────────────────

async def init_db() -> None:
    """
    Create all tables defined in models.py.

    Call this ONCE at application startup (in lifespan context manager).
    In production, use Alembic migrations instead of this function.

    Example in main.py:
        from contextlib import asynccontextmanager
        from fastapi import FastAPI
        from database import init_db, close_db

        @asynccontextmanager
        async def lifespan(app: FastAPI):
            await init_db()
            yield
            await close_db()

        app = FastAPI(lifespan=lifespan)
    """
    async with engine.begin() as conn:
        # Enable UUID extension before creating tables
        await conn.execute(text('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"'))
        # Create all tables (skips tables that already exist)
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created successfully.")


async def drop_db() -> None:
    """
    Drop ALL tables. DANGEROUS — only for testing/development.

    Never call this in production.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    logger.warning("All database tables dropped.")


async def close_db() -> None:
    """
    Dispose the engine, closing all pooled connections.

    Call this when the application shuts down.
    """
    await engine.dispose()
    logger.info("Database engine disposed.")


# ──────────────────────────────────────────────────────────────────────────────
# HEALTH CHECK
# ──────────────────────────────────────────────────────────────────────────────

async def check_db_health() -> dict[str, str | bool]:
    """
    Verify that the database is reachable.

    Returns dict with 'status' ('ok' or 'error') and optional 'detail'.
    """
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        return {"status": "ok", "healthy": True}
    except Exception as exc:
        logger.error("Database health check failed: %s", exc)
        return {"status": "error", "healthy": False, "detail": str(exc)}
