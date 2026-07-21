"""
RBAC FastAPI Dependencies
=========================
Dependency injection functions that protect FastAPI endpoints with
role and permission checks. Integrates with Phase 6 JWT authentication.

Usage examples:
    # Protect a single endpoint
    @router.delete("/users/{user_id}",
                   dependencies=[Depends(require_permission("users:delete"))])
    async def delete_user(user_id: int): ...

    # Get the current user AFTER the permission check
    @router.put("/users/{user_id}")
    async def update_user(
        current_user: User = Depends(require_permission("users:update")),
    ): ...

    # Require any one of several permissions (OR logic)
    @router.get("/reports",
                dependencies=[Depends(require_any_permission(
                    "reports:read", "admin:audit_logs"
                ))])
    async def list_reports(): ...

    # Require all listed permissions (AND logic)
    @router.post("/export",
                 dependencies=[Depends(require_all_permissions(
                     "users:read", "reports:export"
                 ))])
    async def export_users(): ...
"""

from __future__ import annotations

import functools
import logging
from typing import Callable

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

# ── Phase 6 imports (adjust path to match your project) ──────────────────────
# from auth.dependencies import get_current_user
# from models.user import User
# from database import get_db
# from services.permission_service import PermissionService

# ── Stub types for standalone reading ────────────────────────────────────────
from dataclasses import dataclass, field


@dataclass
class User:
    """Minimal stub — replace with your actual Phase 6 User model."""
    id: int
    email: str
    is_active: bool = True


logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Dependency: require_permission
# ---------------------------------------------------------------------------
def require_permission(permission_name: str) -> Callable:
    """
    Dependency factory that enforces a single named permission.

    Returns a FastAPI dependency (async function). On success, returns the
    current authenticated User so callers can use it as a Depends() value.

    Raises:
        HTTP 401 — if the user is not authenticated
        HTTP 403 — if the user does not have the required permission

    Example:
        @router.delete("/users/{user_id}",
                       dependencies=[Depends(require_permission("users:delete"))])
        async def delete_user(user_id: int): ...
    """

    async def _check(
        request: Request,
        # current_user: User = Depends(get_current_user),  # Phase 6
        # db: AsyncSession = Depends(get_db),
    ) -> User:
        # ── Replace stubs below with real Phase 6 / DB calls ─────────────
        current_user = _get_stub_user(request)
        user_permissions = _get_stub_permissions(current_user.id)
        # ─────────────────────────────────────────────────────────────────

        has_perm = permission_name in user_permissions

        # Always log the decision (ALLOW and DENY) for audit compliance
        _log_decision(
            user_id=current_user.id,
            permission=permission_name,
            decision="ALLOW" if has_perm else "DENY",
            request=request,
        )

        if not has_perm:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "error": "permission_denied",
                    "required_permission": permission_name,
                    "message": f"You do not have the '{permission_name}' permission.",
                },
            )

        return current_user

    # Name the inner function for cleaner FastAPI error messages / OpenAPI docs
    _check.__name__ = f"require_permission_{permission_name.replace(':', '_')}"
    return _check


# ---------------------------------------------------------------------------
# Dependency: require_role
# ---------------------------------------------------------------------------
def require_role(role_name: str) -> Callable:
    """
    Dependency factory that enforces a specific role assignment.

    Prefer require_permission() when possible — roles are less stable than
    permissions (you might rename or restructure roles, but 'users:delete'
    always means the same thing).

    Example:
        @router.get("/admin/dashboard",
                    dependencies=[Depends(require_role("admin"))])
        async def admin_dashboard(): ...
    """

    async def _check(
        request: Request,
        # current_user: User = Depends(get_current_user),
        # db: AsyncSession = Depends(get_db),
    ) -> User:
        current_user = _get_stub_user(request)
        user_roles = _get_stub_roles(current_user.id)

        if role_name not in user_roles:
            logger.warning(
                "Role check DENIED | user_id=%s required_role=%s assigned_roles=%s",
                current_user.id,
                role_name,
                user_roles,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "error": "role_required",
                    "required_role": role_name,
                    "message": f"The '{role_name}' role is required.",
                },
            )

        return current_user

    _check.__name__ = f"require_role_{role_name}"
    return _check


# ---------------------------------------------------------------------------
# Dependency: require_any_permission  (OR logic)
# ---------------------------------------------------------------------------
def require_any_permission(*permission_names: str) -> Callable:
    """
    Dependency factory: user must have AT LEAST ONE of the given permissions.

    Use this when multiple different roles legitimately need access to a
    resource but they do not share a common permission.

    Example:
        # Admins (with 'users:delete') OR ops team (with 'admin:bulk_ops')
        @router.delete("/users/bulk",
                       dependencies=[Depends(require_any_permission(
                           "users:delete", "admin:bulk_ops"
                       ))])
        async def bulk_delete_users(): ...
    """
    required_set = frozenset(permission_names)

    async def _check(
        request: Request,
        # current_user: User = Depends(get_current_user),
        # db: AsyncSession = Depends(get_db),
    ) -> User:
        current_user = _get_stub_user(request)
        user_permissions = _get_stub_permissions(current_user.id)

        matching = required_set & user_permissions
        if not matching:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "error": "permission_denied",
                    "required_any_of": sorted(permission_names),
                    "message": "At least one of the required permissions is needed.",
                },
            )

        return current_user

    _check.__name__ = (
        "require_any_permission_" + "_or_".join(p.replace(":", "_") for p in permission_names)
    )
    return _check


# ---------------------------------------------------------------------------
# Dependency: require_all_permissions  (AND logic)
# ---------------------------------------------------------------------------
def require_all_permissions(*permission_names: str) -> Callable:
    """
    Dependency factory: user must have ALL of the given permissions.

    Use this for high-privilege operations that require multiple independent
    grants to be in place simultaneously.

    Example:
        # Must have BOTH export AND audit access for compliance reports
        @router.get("/compliance/export",
                    dependencies=[Depends(require_all_permissions(
                        "reports:export", "admin:audit_logs"
                    ))])
        async def export_compliance_report(): ...
    """
    required_set = frozenset(permission_names)

    async def _check(
        request: Request,
        # current_user: User = Depends(get_current_user),
        # db: AsyncSession = Depends(get_db),
    ) -> User:
        current_user = _get_stub_user(request)
        user_permissions = _get_stub_permissions(current_user.id)

        missing = required_set - user_permissions
        if missing:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "error": "permission_denied",
                    "required_all_of": sorted(permission_names),
                    "missing_permissions": sorted(missing),
                    "message": "All of the listed permissions are required.",
                },
            )

        return current_user

    _check.__name__ = (
        "require_all_permissions_" + "_and_".join(p.replace(":", "_") for p in permission_names)
    )
    return _check


# ---------------------------------------------------------------------------
# Dependency: require_owner_or_permission
# ---------------------------------------------------------------------------
def require_owner_or_permission(
    user_id_param: str,
    permission_name: str,
) -> Callable:
    """
    Dependency factory: allow access if the user IS the resource owner,
    OR if they have the specified admin permission.

    Common pattern for 'users can update themselves, admins can update anyone'.

    Args:
        user_id_param: name of the path parameter containing the target user's ID
        permission_name: the admin permission that overrides ownership check

    Example:
        @router.put("/users/{user_id}",
                    dependencies=[Depends(require_owner_or_permission(
                        user_id_param="user_id",
                        permission_name="users:update",
                    ))])
        async def update_user(user_id: int): ...
    """

    async def _check(
        request: Request,
        # current_user: User = Depends(get_current_user),
        # db: AsyncSession = Depends(get_db),
    ) -> User:
        current_user = _get_stub_user(request)
        target_user_id = int(request.path_params.get(user_id_param, -1))

        # Owner check: is the current user updating themselves?
        if current_user.id == target_user_id:
            return current_user

        # Admin override: does the user have the admin permission?
        user_permissions = _get_stub_permissions(current_user.id)
        if permission_name in user_permissions:
            return current_user

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "permission_denied",
                "message": (
                    "You can only modify your own resource, "
                    f"or you need the '{permission_name}' permission."
                ),
            },
        )

    _check.__name__ = f"require_owner_or_{permission_name.replace(':', '_')}"
    return _check


# ---------------------------------------------------------------------------
# Caching decorator for permission-loading functions
# ---------------------------------------------------------------------------
def cached_permission_check(ttl_seconds: int = 300):
    """
    Decorator that adds an in-process LRU cache to a permission-loading
    coroutine. Reduces DB/Redis calls for the same user within a process.

    Note: For multi-process deployments (multiple Uvicorn workers), use
    Redis caching in PermissionService instead — in-process cache is not
    shared across processes.

    Usage:
        @cached_permission_check(ttl_seconds=60)
        async def load_permissions_for_user(user_id: int) -> set[str]:
            ...
    """
    def decorator(func: Callable) -> Callable:
        cache: dict[int, tuple[set[str], float]] = {}

        @functools.wraps(func)
        async def wrapper(user_id: int) -> set[str]:
            import time
            now = time.monotonic()

            if user_id in cache:
                permissions, cached_at = cache[user_id]
                if now - cached_at < ttl_seconds:
                    return permissions
                # Expired — remove stale entry
                del cache[user_id]

            permissions = await func(user_id)
            cache[user_id] = (permissions, now)
            return permissions

        # Expose cache invalidation
        async def invalidate(user_id: int) -> None:
            cache.pop(user_id, None)

        wrapper.invalidate = invalidate  # type: ignore[attr-defined]
        return wrapper

    return decorator


# ---------------------------------------------------------------------------
# Internal helpers (replace with real implementations in your project)
# ---------------------------------------------------------------------------

def _get_stub_user(request: Request) -> User:
    """
    STUB — Replace with Depends(get_current_user) from Phase 6.
    In real code this decodes the JWT from the Authorization header.
    """
    return User(id=1, email="alice@example.com")


def _get_stub_permissions(user_id: int) -> frozenset[str]:
    """
    STUB — Replace with PermissionService.get_user_permissions(user_id).
    In real code this queries Redis (cache) → DB (cache miss).
    """
    # Simulates a manager's permission set
    return frozenset({
        "users:read",
        "users:update",
        "reports:read",
        "reports:export",
        "settings:read",
    })


def _get_stub_roles(user_id: int) -> frozenset[str]:
    """
    STUB — Replace with PermissionService.get_user_roles(user_id).
    """
    return frozenset({"manager"})


def _log_decision(
    user_id: int,
    permission: str,
    decision: str,
    request: Request,
) -> None:
    """
    Log the authorization decision.
    In production, write to the authorization_audit_log table instead.
    """
    logger.info(
        "AuthZ | decision=%s user_id=%s permission=%s path=%s method=%s ip=%s",
        decision,
        user_id,
        permission,
        request.url.path,
        request.method,
        request.client.host if request.client else "unknown",
    )
