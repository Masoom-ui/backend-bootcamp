"""
Permission Service
==================
Service layer for all RBAC operations.

Responsibilities:
  - Loading a user's effective permissions (role-based + direct grants)
  - Caching permission sets in Redis to avoid repeated DB joins
  - Assigning and revoking roles
  - Granting and revoking direct (one-off) permissions
  - Providing a high-level check_permission() bool for use in dependencies

Architecture note:
  This service lives in the Service Layer. It should NOT be called directly
  from routers — use the dependency functions in rbac_dependencies.py instead.
  Business logic (can user A modify resource owned by user B?) belongs here,
  not in the router or the repository.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Optional

# ── Production imports ────────────────────────────────────────────────────────
# from sqlalchemy import text
# from sqlalchemy.ext.asyncio import AsyncSession
# import redis.asyncio as aioredis
# from models.rbac import Role, UserRole, UserPermission, AuthorizationAuditLog
# from fastapi import Request

logger = logging.getLogger(__name__)

# ── Redis key patterns ────────────────────────────────────────────────────────
_PERM_CACHE_KEY = "user_permissions:{user_id}"
_ROLE_CACHE_KEY = "user_roles:{user_id}"
_PERM_CACHE_TTL = 300   # 5 minutes
_ROLE_CACHE_TTL = 300


# ---------------------------------------------------------------------------
# PermissionService
# ---------------------------------------------------------------------------
class PermissionService:
    """
    All authorization data operations.

    Inject via FastAPI's dependency injection:

        async def my_dep(db = Depends(get_db)):
            return PermissionService(db, redis_client)
    """

    def __init__(
        self,
        db,                 # AsyncSession — typed as Any for standalone reading
        redis=None,         # aioredis.Redis — optional, degrades gracefully
    ) -> None:
        self._db = db
        self._redis = redis

    # ── Permission Loading ─────────────────────────────────────────────────

    async def get_user_permissions(self, user_id: int) -> frozenset[str]:
        """
        Return the complete, effective permission set for a user.

        Algorithm:
          1. Check Redis cache (fast, ~0.1ms)
          2. On miss: execute recursive SQL (slower, ~5ms)
          3. Store result in Redis with TTL
          4. Return frozenset for safe sharing

        Permissions are the UNION of:
          - All permissions from all assigned roles (with inheritance)
          - All direct user permissions (one-off grants)

        Both role-based and direct permissions respect expires_at.
        """
        # ── Step 1: Redis cache ───────────────────────────────────────────
        cached = await self._get_from_cache(_PERM_CACHE_KEY.format(user_id=user_id))
        if cached is not None:
            return frozenset(cached)

        # ── Step 2: Database query ────────────────────────────────────────
        permissions = await self._load_permissions_from_db(user_id)

        # ── Step 3: Cache the result ──────────────────────────────────────
        await self._set_in_cache(
            _PERM_CACHE_KEY.format(user_id=user_id),
            list(permissions),
            ttl=_PERM_CACHE_TTL,
        )

        return frozenset(permissions)

    async def _load_permissions_from_db(self, user_id: int) -> set[str]:
        """
        Execute the recursive CTE query to load all permissions.

        The query walks the role hierarchy (parent_role_id chain) and unions
        role-based permissions with direct user permission grants.
        """
        # In production with SQLAlchemy AsyncSession:
        #
        # result = await self._db.execute(
        #     text("""
        #         WITH RECURSIVE role_hierarchy AS (
        #             -- Base: user's directly assigned, non-expired roles
        #             SELECT r.id, r.parent_role_id
        #             FROM roles r
        #             JOIN user_roles ur ON r.id = ur.role_id
        #             WHERE ur.user_id = :user_id
        #               AND r.is_active = TRUE
        #               AND (ur.expires_at IS NULL OR ur.expires_at > NOW())
        #
        #             UNION ALL
        #
        #             -- Recursive: parent roles
        #             SELECT parent.id, parent.parent_role_id
        #             FROM roles parent
        #             JOIN role_hierarchy child ON child.parent_role_id = parent.id
        #             WHERE parent.is_active = TRUE
        #         )
        #
        #         SELECT DISTINCT p.name FROM (
        #             -- Role-based permissions (with inheritance)
        #             SELECT p.name
        #             FROM role_hierarchy rh
        #             JOIN role_permissions rp ON rh.id = rp.role_id
        #             JOIN permissions p ON rp.permission_id = p.id
        #
        #             UNION ALL
        #
        #             -- Direct user permissions (one-off grants)
        #             SELECT p.name
        #             FROM user_permissions up
        #             JOIN permissions p ON up.permission_id = p.id
        #             WHERE up.user_id = :user_id
        #               AND (up.expires_at IS NULL OR up.expires_at > NOW())
        #         ) AS combined_perms
        #     """),
        #     {"user_id": user_id},
        # )
        # return {row[0] for row in result.fetchall()}

        # ── Stub for standalone demonstration ────────────────────────────
        logger.debug("DB: loading permissions for user_id=%s", user_id)
        return {"users:read", "reports:read", "reports:export"}

    async def get_user_roles(self, user_id: int) -> frozenset[str]:
        """
        Return the set of role names directly assigned to the user.
        Does NOT include inherited/parent roles — those are handled in
        get_user_permissions() via the recursive CTE.
        """
        cached = await self._get_from_cache(_ROLE_CACHE_KEY.format(user_id=user_id))
        if cached is not None:
            return frozenset(cached)

        # In production:
        # result = await self._db.execute(
        #     text("""
        #         SELECT r.name FROM roles r
        #         JOIN user_roles ur ON r.id = ur.role_id
        #         WHERE ur.user_id = :uid
        #           AND r.is_active = TRUE
        #           AND (ur.expires_at IS NULL OR ur.expires_at > NOW())
        #     """),
        #     {"uid": user_id},
        # )
        # roles = {row[0] for row in result.fetchall()}

        roles = {"manager"}  # stub

        await self._set_in_cache(
            _ROLE_CACHE_KEY.format(user_id=user_id),
            list(roles),
            ttl=_ROLE_CACHE_TTL,
        )
        return frozenset(roles)

    # ── Permission Check ───────────────────────────────────────────────────

    async def check_permission(self, user_id: int, permission_name: str) -> bool:
        """
        Return True if the user has the named permission, False otherwise.

        This is the single method called by rbac_dependencies.py on every
        protected request. It is intentionally thin — all logic lives in
        get_user_permissions().
        """
        permissions = await self.get_user_permissions(user_id)
        return permission_name in permissions

    async def check_any_permission(self, user_id: int, *permission_names: str) -> bool:
        """Return True if the user has at least one of the given permissions."""
        permissions = await self.get_user_permissions(user_id)
        return bool(permissions & frozenset(permission_names))

    async def check_all_permissions(self, user_id: int, *permission_names: str) -> bool:
        """Return True if the user has ALL of the given permissions."""
        permissions = await self.get_user_permissions(user_id)
        return frozenset(permission_names).issubset(permissions)

    # ── Role Assignment ────────────────────────────────────────────────────

    async def assign_role(
        self,
        user_id: int,
        role_id: int,
        assigned_by: int,
        expires_at: Optional[datetime] = None,
    ) -> None:
        """
        Assign a role to a user.

        - Idempotent: calling twice with the same (user_id, role_id) is safe.
        - Immediately invalidates the permission cache for user_id.
        - Records who made the assignment (assigned_by) for audit purposes.

        Args:
            user_id:     The user receiving the role.
            role_id:     The role to assign.
            assigned_by: The admin user making the assignment.
            expires_at:  Optional expiry. Use for temporary role grants.
        """
        logger.info(
            "Assigning role | user_id=%s role_id=%s assigned_by=%s expires_at=%s",
            user_id, role_id, assigned_by, expires_at,
        )

        # In production:
        # await self._db.execute(
        #     text("""
        #         INSERT INTO user_roles (user_id, role_id, assigned_by, expires_at)
        #         VALUES (:uid, :rid, :by, :exp)
        #         ON CONFLICT (user_id, role_id) DO UPDATE
        #             SET assigned_by = EXCLUDED.assigned_by,
        #                 expires_at  = EXCLUDED.expires_at,
        #                 assigned_at = NOW()
        #     """),
        #     {"uid": user_id, "rid": role_id, "by": assigned_by, "exp": expires_at},
        # )
        # await self._db.commit()

        # Critical: invalidate cache AFTER the DB commit
        await self._invalidate_user_cache(user_id)

    async def revoke_role(
        self,
        user_id: int,
        role_id: int,
        revoked_by: int,
    ) -> None:
        """
        Revoke a role from a user.

        - Cache is invalidated immediately — access is cut off at once,
          not after the next TTL expiry.
        - Logs the revocation for audit trail.
        """
        logger.info(
            "Revoking role | user_id=%s role_id=%s revoked_by=%s",
            user_id, role_id, revoked_by,
        )

        # In production:
        # await self._db.execute(
        #     text("""
        #         DELETE FROM user_roles
        #         WHERE user_id = :uid AND role_id = :rid
        #     """),
        #     {"uid": user_id, "rid": role_id},
        # )
        # await self._db.commit()

        # SECURITY: must invalidate cache immediately on revocation
        await self._invalidate_user_cache(user_id)

    # ── Direct Permission Grants ───────────────────────────────────────────

    async def grant_direct_permission(
        self,
        user_id: int,
        permission_id: int,
        granted_by: int,
        expires_at: Optional[datetime] = None,
        reason: Optional[str] = None,
    ) -> None:
        """
        Grant a permission directly to a user (bypassing role assignment).

        Direct grants should:
        1. Almost always have an expires_at (temporary access)
        2. Always include a reason (compliance requirement)
        3. Be approved through an access request process in production

        Args:
            user_id:       User receiving the permission.
            permission_id: The permission to grant.
            granted_by:    Admin making the grant.
            expires_at:    When the grant expires. NULL = permanent (use sparingly).
            reason:        Justification for the grant (required for compliance).
        """
        if not reason:
            logger.warning(
                "Direct permission granted without reason | user_id=%s permission_id=%s",
                user_id, permission_id,
            )

        # In production:
        # await self._db.execute(
        #     text("""
        #         INSERT INTO user_permissions
        #             (user_id, permission_id, granted_by, expires_at, reason)
        #         VALUES (:uid, :pid, :by, :exp, :reason)
        #         ON CONFLICT (user_id, permission_id) DO UPDATE
        #             SET granted_by = EXCLUDED.granted_by,
        #                 expires_at = EXCLUDED.expires_at,
        #                 reason     = EXCLUDED.reason,
        #                 granted_at = NOW()
        #     """),
        #     {"uid": user_id, "pid": permission_id, "by": granted_by,
        #      "exp": expires_at, "reason": reason},
        # )
        # await self._db.commit()

        await self._invalidate_user_cache(user_id)

    async def revoke_direct_permission(
        self,
        user_id: int,
        permission_id: int,
    ) -> None:
        """Revoke a direct permission grant from a user."""
        # In production:
        # await self._db.execute(
        #     text("DELETE FROM user_permissions WHERE user_id = :uid AND permission_id = :pid"),
        #     {"uid": user_id, "pid": permission_id},
        # )
        # await self._db.commit()

        await self._invalidate_user_cache(user_id)

    # ── Audit Logging ──────────────────────────────────────────────────────

    async def log_authorization_event(
        self,
        user_id: int,
        permission: str,
        decision: str,    # "ALLOW" or "DENY"
        reason: str = "",
        request=None,     # FastAPI Request object
    ) -> None:
        """
        Persist an authorization decision to the audit log.

        This is called by rbac_dependencies.py on every ALLOW and DENY.
        In production you may want to make this fire-and-forget (background task)
        so it does not add latency to the request path.
        """
        ip = getattr(getattr(request, "client", None), "host", None) if request else None
        ua = (request.headers.get("user-agent") if request else None)
        path = (str(request.url.path) if request else None)
        method = (request.method if request else None)

        logger.info(
            "AuthZ decision=%s user_id=%s permission=%s path=%s ip=%s",
            decision, user_id, permission, path, ip,
        )

        # In production, write to authorization_audit_log table:
        # await self._db.execute(
        #     text("""
        #         INSERT INTO authorization_audit_log
        #             (user_id, permission, decision, reason,
        #              ip_address, user_agent, request_path, request_method)
        #         VALUES
        #             (:uid, :perm, :decision, :reason,
        #              :ip, :ua, :path, :method)
        #     """),
        #     {"uid": user_id, "perm": permission, "decision": decision,
        #      "reason": reason, "ip": ip, "ua": ua, "path": path, "method": method},
        # )
        # await self._db.commit()

    # ── Cache Helpers ──────────────────────────────────────────────────────

    async def _get_from_cache(self, key: str) -> list[str] | None:
        """Fetch a JSON list from Redis. Returns None on miss or if Redis unavailable."""
        if self._redis is None:
            return None
        try:
            value = await self._redis.get(key)
            if value is None:
                return None
            return json.loads(value)
        except Exception as exc:
            # Redis failure must never block the request — degrade to DB
            logger.warning("Redis GET failed for key=%s: %s", key, exc)
            return None

    async def _set_in_cache(self, key: str, value: list[str], ttl: int) -> None:
        """Store a JSON list in Redis with TTL. Silent on Redis failure."""
        if self._redis is None:
            return
        try:
            await self._redis.setex(key, ttl, json.dumps(value))
        except Exception as exc:
            logger.warning("Redis SET failed for key=%s: %s", key, exc)

    async def _invalidate_user_cache(self, user_id: int) -> None:
        """
        Delete all cached authorization data for a user.

        MUST be called after any role assignment or revocation.
        If Redis is unavailable, the next request will re-query the DB
        (correct but slower — acceptable degraded mode).
        """
        if self._redis is None:
            return
        try:
            keys = [
                _PERM_CACHE_KEY.format(user_id=user_id),
                _ROLE_CACHE_KEY.format(user_id=user_id),
            ]
            await self._redis.delete(*keys)
            logger.debug("Invalidated permission cache for user_id=%s", user_id)
        except Exception as exc:
            logger.warning("Cache invalidation failed for user_id=%s: %s", user_id, exc)
