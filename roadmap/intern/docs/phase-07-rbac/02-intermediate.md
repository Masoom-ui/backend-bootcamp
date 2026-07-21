# 🟡 Intermediate — RBAC Implementation in FastAPI

## Overview

This document walks through implementing a complete, production-quality RBAC system in FastAPI. By the end you will have:
- A normalized 5-table database schema
- FastAPI dependencies that check permissions on every request
- Redis caching to keep authorization fast
- Integration with the Phase 6 JWT authentication system

---

## Database Schema Design

A proper RBAC schema uses **five tables** with junction tables to model the many-to-many relationships.

```
┌─────────────────────────────────────────────────────────────────────┐
│                     RBAC DATABASE SCHEMA                            │
│                                                                     │
│  users                roles               permissions               │
│  ─────                ─────               ───────────               │
│  id (PK)              id (PK)             id (PK)                  │
│  email                name                name  (e.g. users:delete) │
│  hashed_password      description         description               │
│  is_active            created_at          resource                  │
│  created_at                               action                    │
│                                           created_at                │
│       │                    │                    │                   │
│       │                    │                    │                   │
│       ▼                    ▼                    ▼                   │
│  user_roles           role_permissions                              │
│  ──────────           ────────────────                              │
│  user_id (FK)         role_id (FK)                                 │
│  role_id  (FK)        permission_id (FK)                           │
│  assigned_at          assigned_at                                   │
│  assigned_by (FK)                                                   │
│  expires_at                                                         │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### SQL CREATE Statements

```sql
-- Users table (from Phase 6, abbreviated)
CREATE TABLE users (
    id            SERIAL PRIMARY KEY,
    email         VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    is_active     BOOLEAN NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Roles table
CREATE TABLE roles (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(100) UNIQUE NOT NULL,  -- 'admin', 'manager', 'viewer'
    description TEXT,
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Permissions table
CREATE TABLE permissions (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(200) UNIQUE NOT NULL,  -- 'users:delete', 'reports:export'
    description TEXT,
    resource    VARCHAR(100) NOT NULL,          -- 'users', 'reports'
    action      VARCHAR(100) NOT NULL,          -- 'delete', 'export'
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(resource, action)
);

-- Junction table: many users can have many roles
CREATE TABLE user_roles (
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_id     INTEGER NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    assigned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    assigned_by INTEGER REFERENCES users(id),   -- who granted this role
    expires_at  TIMESTAMPTZ,                    -- optional expiry
    PRIMARY KEY (user_id, role_id)
);

-- Junction table: many roles can have many permissions
CREATE TABLE role_permissions (
    role_id       INTEGER NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    permission_id INTEGER NOT NULL REFERENCES permissions(id) ON DELETE CASCADE,
    assigned_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (role_id, permission_id)
);

-- Indexes for performance (these queries run on EVERY request)
CREATE INDEX idx_user_roles_user_id ON user_roles(user_id);
CREATE INDEX idx_role_permissions_role_id ON role_permissions(role_id);
CREATE INDEX idx_permissions_name ON permissions(name);
```

> **Why This Matters**: The indexes on `user_id` and `role_id` are critical. Without them, every permission check does a full table scan. With millions of users, that is the difference between 1ms and 10+ seconds.

---

## The Permission Loading Query

Loading a user's complete permission set requires joining across all five tables:

```sql
-- Get all permissions for a user (via their roles)
SELECT DISTINCT p.name
FROM users u
JOIN user_roles ur ON u.id = ur.user_id
JOIN roles r ON ur.role_id = r.id
JOIN role_permissions rp ON r.id = rp.role_id
JOIN permissions p ON rp.permission_id = p.id
WHERE u.id = $1
  AND r.is_active = TRUE
  AND (ur.expires_at IS NULL OR ur.expires_at > NOW());
```

This returns a flat list like:
```
users:read
users:update
reports:read
reports:export
settings:read
```

---

## SQLAlchemy Models

```python
# These are the full models — see code-refs/phase-07-rbac/rbac_models.py
from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Table
from sqlalchemy.orm import relationship, Mapped, mapped_column
from database import Base

# Association tables
user_roles_table = Table(
    "user_roles",
    Base.metadata,
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", Integer, ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    Column("assigned_at", DateTime, default=datetime.utcnow),
)

role_permissions_table = Table(
    "role_permissions",
    Base.metadata,
    Column("role_id", Integer, ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    Column("permission_id", Integer, ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True),
)

class Role(Base):
    __tablename__ = "roles"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    permissions: Mapped[list["Permission"]] = relationship(
        secondary=role_permissions_table, back_populates="roles"
    )

class Permission(Base):
    __tablename__ = "permissions"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    roles: Mapped[list[Role]] = relationship(
        secondary=role_permissions_table, back_populates="permissions"
    )
```

---

## The Core Authorization Dependency

This is the most important piece — a FastAPI dependency factory that protects endpoints:

```python
# code-refs/phase-07-rbac/rbac_dependencies.py

from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from auth.dependencies import get_current_user  # from Phase 6
from database import get_db
from models.user import User
from services.permission_service import PermissionService


def require_permission(permission_name: str):
    """
    Dependency factory. Returns a dependency that checks
    whether the current user has the specified permission.
    
    Usage:
        @router.delete("/users/{id}", 
                       dependencies=[Depends(require_permission("users:delete"))])
    """
    async def dependency(
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        service = PermissionService(db)
        has_permission = await service.check_permission(
            user_id=current_user.id,
            permission_name=permission_name,
        )
        
        if not has_permission:
            # Log the denial for audit purposes
            await service.log_authorization_event(
                user_id=current_user.id,
                permission=permission_name,
                decision="DENY",
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: '{permission_name}' is required",
            )
        
        await service.log_authorization_event(
            user_id=current_user.id,
            permission=permission_name,
            decision="ALLOW",
        )
        return current_user

    return dependency
```

### Role Checking Dependency

```python
def require_role(role_name: str):
    """
    Checks whether the current user has a specific role.
    
    Note: Prefer require_permission() over require_role() when possible.
    Checking roles is less flexible than checking permissions.
    
    Usage:
        @router.get("/admin/dashboard",
                    dependencies=[Depends(require_role("admin"))])
    """
    async def dependency(
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        service = PermissionService(db)
        user_roles = await service.get_user_roles(current_user.id)
        
        if role_name not in user_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{role_name}' is required",
            )
        return current_user

    return dependency
```

### Checking Multiple Permissions

```python
def require_any_permission(*permission_names: str):
    """
    User needs at least ONE of the specified permissions (OR logic).
    
    Usage:
        @router.get("/reports",
                    dependencies=[Depends(require_any_permission(
                        "reports:read", "reports:export"
                    ))])
    """
    async def dependency(
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        service = PermissionService(db)
        user_permissions = await service.get_user_permissions(current_user.id)
        
        if not any(p in user_permissions for p in permission_names):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"One of these permissions is required: {list(permission_names)}",
            )
        return current_user

    return dependency


def require_all_permissions(*permission_names: str):
    """
    User needs ALL of the specified permissions (AND logic).
    
    Usage:
        @router.post("/admin/export",
                     dependencies=[Depends(require_all_permissions(
                         "users:read", "reports:export", "admin:audit_logs"
                     ))])
    """
    async def dependency(
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        service = PermissionService(db)
        user_permissions = await service.get_user_permissions(current_user.id)
        
        missing = [p for p in permission_names if p not in user_permissions]
        if missing:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permissions: {missing}",
            )
        return current_user

    return dependency
```

---

## Protecting Endpoints — Complete Examples

### Basic Permission Check

```python
from fastapi import APIRouter, Depends
from rbac_dependencies import require_permission, require_role
from auth.dependencies import get_current_user

router = APIRouter(prefix="/users", tags=["users"])

# Anyone logged in can read users (if their role has this permission)
@router.get("/", dependencies=[Depends(require_permission("users:read"))])
async def list_users(db: AsyncSession = Depends(get_db)):
    ...

# Only users with users:create permission
@router.post("/", dependencies=[Depends(require_permission("users:create"))])
async def create_user(user_data: UserCreate, db: AsyncSession = Depends(get_db)):
    ...

# Only users with users:delete permission
@router.delete(
    "/{user_id}",
    dependencies=[Depends(require_permission("users:delete"))],
)
async def delete_user(user_id: int, db: AsyncSession = Depends(get_db)):
    ...
```

### Using the Current User After Permission Check

Sometimes you need both the permission check AND the current user object in the handler:

```python
@router.put("/{user_id}")
async def update_user(
    user_id: int,
    user_data: UserUpdate,
    # This gives you the current user AND enforces the permission
    current_user: User = Depends(require_permission("users:update")),
    db: AsyncSession = Depends(get_db),
):
    # current_user is available here after the permission check passes
    # You can do additional ownership checks:
    if user_id != current_user.id and not await has_admin_role(current_user, db):
        raise HTTPException(403, "You can only update your own profile")
    ...
```

### Router-Level Permission (protects all routes in a router)

```python
# All routes in the admin router require "admin" role
admin_router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(require_role("admin"))],  # Applied to every route
)

@admin_router.get("/users")          # automatically protected
async def admin_list_users(): ...

@admin_router.get("/audit-logs")     # automatically protected
async def admin_audit_logs(): ...
```

---

## Redis Caching for Performance

Without caching, every HTTP request triggers a 5-table SQL JOIN. For an API handling 1000 requests/second, that is 1000 database queries per second just for permission checks.

```
WITHOUT CACHE:
  Request → FastAPI → DB JOIN (5 tables) → Permission check → Response
  Time: ~5-10ms per request for DB query alone

WITH CACHE:
  Request → FastAPI → Redis GET (cache hit) → Permission check → Response
  Time: ~0.1ms for Redis lookup

Cache miss (first request for a user, or after invalidation):
  Request → FastAPI → Redis GET (miss) → DB JOIN → Redis SET → Permission check → Response
```

### Implementation

```python
import json
from functools import wraps
from typing import Callable
import redis.asyncio as aioredis

# Initialize Redis connection (typically in app startup)
redis_client: aioredis.Redis = aioredis.from_url(
    "redis://localhost:6379",
    encoding="utf-8",
    decode_responses=True,
)

PERMISSION_CACHE_TTL = 300  # 5 minutes — balance between freshness and performance


async def get_cached_permissions(user_id: int) -> set[str] | None:
    """Fetch permissions from Redis. Returns None on cache miss."""
    key = f"user_permissions:{user_id}"
    cached = await redis_client.get(key)
    if cached is None:
        return None
    return set(json.loads(cached))


async def set_cached_permissions(user_id: int, permissions: set[str]) -> None:
    """Store permissions in Redis with TTL."""
    key = f"user_permissions:{user_id}"
    await redis_client.setex(
        key,
        PERMISSION_CACHE_TTL,
        json.dumps(list(permissions)),
    )


async def invalidate_permission_cache(user_id: int) -> None:
    """
    Call this whenever a user's roles change.
    Without invalidation, a revoked role stays active until TTL expires.
    """
    key = f"user_permissions:{user_id}"
    await redis_client.delete(key)
```

### Integrating Cache into Permission Service

```python
class PermissionService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_user_permissions(self, user_id: int) -> set[str]:
        # 1. Check Redis cache first
        cached = await get_cached_permissions(user_id)
        if cached is not None:
            return cached  # Cache hit — no DB query needed

        # 2. Cache miss — query database
        result = await self.db.execute(
            """
            SELECT DISTINCT p.name
            FROM user_roles ur
            JOIN role_permissions rp ON ur.role_id = rp.role_id
            JOIN permissions p ON rp.permission_id = p.id
            WHERE ur.user_id = :user_id
              AND (ur.expires_at IS NULL OR ur.expires_at > NOW())
            """,
            {"user_id": user_id},
        )
        permissions = {row[0] for row in result.fetchall()}

        # 3. Store in cache for next request
        await set_cached_permissions(user_id, permissions)

        return permissions

    async def check_permission(self, user_id: int, permission_name: str) -> bool:
        permissions = await self.get_user_permissions(user_id)
        return permission_name in permissions

    async def assign_role(self, user_id: int, role_id: int, assigned_by: int) -> None:
        await self.db.execute(
            "INSERT INTO user_roles (user_id, role_id, assigned_by) VALUES (:uid, :rid, :by) "
            "ON CONFLICT DO NOTHING",
            {"uid": user_id, "rid": role_id, "by": assigned_by},
        )
        await self.db.commit()
        # Invalidate cache so new permissions take effect immediately
        await invalidate_permission_cache(user_id)

    async def revoke_role(self, user_id: int, role_id: int) -> None:
        await self.db.execute(
            "DELETE FROM user_roles WHERE user_id = :uid AND role_id = :rid",
            {"uid": user_id, "rid": role_id},
        )
        await self.db.commit()
        # Critical: invalidate cache immediately after revocation
        await invalidate_permission_cache(user_id)
```

> **Why This Matters**: Cache invalidation on role assignment/revocation is security-critical. If you only use TTL-based expiry, a revoked admin still has admin access for up to 5 minutes. Always call `invalidate_permission_cache` whenever roles change.

---

## Database Seeding — Initial Permissions

You need to populate permissions and roles when the app first deploys:

```python
# scripts/seed_rbac.py
from sqlalchemy.ext.asyncio import AsyncSession

PERMISSIONS_SEED = [
    {"name": "users:create",   "resource": "users",   "action": "create"},
    {"name": "users:read",     "resource": "users",   "action": "read"},
    {"name": "users:update",   "resource": "users",   "action": "update"},
    {"name": "users:delete",   "resource": "users",   "action": "delete"},
    {"name": "reports:read",   "resource": "reports", "action": "read"},
    {"name": "reports:export", "resource": "reports", "action": "export"},
    {"name": "settings:read",  "resource": "settings","action": "read"},
    {"name": "settings:update","resource": "settings","action": "update"},
    {"name": "admin:audit_logs","resource": "admin",  "action": "audit_logs"},
]

ROLES_SEED = [
    {
        "name": "super_admin",
        "permissions": [p["name"] for p in PERMISSIONS_SEED],  # all permissions
    },
    {
        "name": "admin",
        "permissions": [
            "users:create", "users:read", "users:update", "users:delete",
            "reports:read", "reports:export", "settings:read", "settings:update",
            "admin:audit_logs",
        ],
    },
    {
        "name": "manager",
        "permissions": [
            "users:read", "users:update",
            "reports:read", "reports:export",
            "settings:read",
        ],
    },
    {
        "name": "employee",
        "permissions": ["users:read", "reports:read"],
    },
    {
        "name": "viewer",
        "permissions": ["users:read", "reports:read"],
    },
]

async def seed_rbac(db: AsyncSession) -> None:
    # Insert permissions
    for perm_data in PERMISSIONS_SEED:
        await db.execute(
            "INSERT INTO permissions (name, resource, action) VALUES (:name, :resource, :action) "
            "ON CONFLICT (name) DO NOTHING",
            perm_data,
        )

    # Insert roles and assign permissions
    for role_data in ROLES_SEED:
        await db.execute(
            "INSERT INTO roles (name) VALUES (:name) ON CONFLICT (name) DO NOTHING",
            {"name": role_data["name"]},
        )
        # Link permissions to role
        for perm_name in role_data["permissions"]:
            await db.execute(
                """
                INSERT INTO role_permissions (role_id, permission_id)
                SELECT r.id, p.id FROM roles r, permissions p
                WHERE r.name = :role AND p.name = :perm
                ON CONFLICT DO NOTHING
                """,
                {"role": role_data["name"], "perm": perm_name},
            )

    await db.commit()
    print("RBAC seed complete.")
```

---

## Testing Authorization

```python
# tests/test_rbac.py
import pytest
from httpx import AsyncClient
from unittest.mock import patch, AsyncMock


@pytest.mark.asyncio
async def test_delete_user_requires_permission(client: AsyncClient, regular_user_token: str):
    """Regular employees cannot delete users."""
    response = await client.delete(
        "/users/99",
        headers={"Authorization": f"Bearer {regular_user_token}"},
    )
    assert response.status_code == 403
    assert "users:delete" in response.json()["detail"]


@pytest.mark.asyncio
async def test_delete_user_allowed_for_admin(client: AsyncClient, admin_token: str):
    """Admins with users:delete permission can delete users."""
    response = await client.delete(
        "/users/99",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_permission_check_uses_cache(client: AsyncClient, admin_token: str):
    """Second request uses cached permissions (no DB query)."""
    with patch("permission_service.get_cached_permissions") as mock_cache:
        mock_cache.return_value = {"users:read", "users:delete"}
        
        response = await client.delete(
            "/users/99",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        
        # Cache was consulted
        mock_cache.assert_called_once()
        assert response.status_code == 200
```

---

## Summary

You have learned to:
1. Design a normalized 5-table RBAC database schema
2. Write a SQL query that loads all permissions via role joins
3. Build `require_permission()` as a FastAPI dependency factory
4. Protect individual endpoints and entire routers with declarative dependencies
5. Cache permissions in Redis and invalidate on role changes

**Next**: [03-advanced.md](./03-advanced.md) — Policy engines, hierarchical roles, and multi-tenancy.
