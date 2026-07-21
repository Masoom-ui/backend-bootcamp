"""
code-refs/phase-04-fastapi/dependencies/common.py

Reusable FastAPI dependencies (Depends() providers).

These functions are injected into route handlers via FastAPI's
dependency injection system. They centralise cross-cutting concerns
so they are defined once and tested independently.

Patterns demonstrated:
  - Function-based dependencies
  - Class-based dependencies (callable with __call__)
  - yield dependencies (with guaranteed cleanup)
  - Chained dependencies (one depends on another)
  - Dependency overriding in tests

Usage:
    @router.get("/users")
    async def list_users(
        pagination: dict = Depends(get_pagination),
        current_user: dict = Depends(get_current_user),
    ) -> list:
        ...
"""

from __future__ import annotations

import logging
from typing import Annotated, Generator

from fastapi import Depends, Header, HTTPException, Query, status

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Pagination Dependency
# ---------------------------------------------------------------------------


class PaginationParams:
    """
    Class-based dependency for pagination parameters.

    Class-based is useful here because:
    1. We want to configure max_limit at creation time
    2. The same class instance can be reused with different configs
    3. It keeps related logic together

    Usage:
        standard_pagination = PaginationParams(max_limit=100)
        admin_pagination = PaginationParams(max_limit=1000)

        @router.get("/products")
        async def list_products(p: dict = Depends(standard_pagination)):
            ...
    """

    def __init__(self, max_limit: int = 100, default_limit: int = 20) -> None:
        self.max_limit = max_limit
        self.default_limit = default_limit

    def __call__(
        self,
        skip: int = Query(
            default=0,
            ge=0,
            description="Number of records to skip (for pagination)",
            examples=[0],
        ),
        limit: int = Query(
            default=20,
            ge=1,
            description="Maximum number of records to return",
            examples=[20],
        ),
    ) -> dict[str, int]:
        """
        Called by FastAPI for each request.
        Returns a validated pagination dict.
        """
        # Silently cap limit — don't error, just enforce the max
        effective_limit = min(limit, self.max_limit)

        return {
            "skip": skip,
            "limit": effective_limit,
        }


# Create singleton instances with different configs
# These are module-level singletons — FastAPI caches the result per request
get_pagination = PaginationParams(max_limit=100, default_limit=20)
get_admin_pagination = PaginationParams(max_limit=1000, default_limit=50)


# ---------------------------------------------------------------------------
# Authentication Dependencies
# ---------------------------------------------------------------------------

# Simulated user store — replaced by real DB lookup in Phase 6
_fake_users: dict[str, dict] = {
    "valid-user-token": {
        "id": 42,
        "name": "Alice Johnson",
        "email": "alice@example.com",
        "role": "viewer",
        "active": True,
    },
    "valid-admin-token": {
        "id": 1,
        "name": "Admin User",
        "email": "admin@example.com",
        "role": "admin",
        "active": True,
    },
}


def get_current_user(
    authorization: str = Header(
        ...,
        alias="Authorization",
        description="Bearer token. Format: `Bearer <token>`",
        examples=["Bearer valid-user-token"],
    ),
) -> dict:
    """
    Extract and validate the JWT from the Authorization header.

    This is a stub implementation — in Phase 5 (Security) this is replaced
    with real JWT decoding using python-jose.

    Real implementation steps:
    1. Check header format: "Bearer <token>"
    2. Extract the token string
    3. Decode with: jwt.decode(token, settings.secret_key, algorithms=["HS256"])
    4. Extract user_id from the decoded payload
    5. Look up the user in the database
    6. Return the user dict (or raise 401 if token is invalid/expired)
    """
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header must use Bearer scheme. Format: 'Bearer <token>'",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = authorization.removeprefix("Bearer ").strip()

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer token is missing or empty",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Look up the token — in real app: jwt.decode(token, ...)
    user = _fake_users.get(token)

    if user is None:
        logger.warning("Invalid or unknown token presented: %s...", token[:8])
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.get("active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated. Please contact support.",
        )

    return user


def get_current_user_optional(
    authorization: str | None = Header(
        default=None,
        alias="Authorization",
        description="Optional Bearer token",
    ),
) -> dict | None:
    """
    Like get_current_user but does NOT raise 401 if no token is provided.
    Returns None for unauthenticated requests.

    Use for endpoints that have different behaviour for auth vs unauth users:
    - GET /products — returns all products, but auth users see personalised pricing
    """
    if authorization is None:
        return None

    try:
        return get_current_user(authorization)
    except HTTPException:
        # Invalid token provided — treat as unauthenticated
        # (alternatively, you could re-raise here to reject invalid tokens)
        return None


def get_admin_user(
    current_user: dict = Depends(get_current_user),
) -> dict:
    """
    Require the current user to be an admin.

    This chains on get_current_user — FastAPI calls get_current_user first,
    then passes the result to this function.

    Usage:
        @router.delete("/users/{id}")
        async def delete_user(
            user_id: int,
            _: dict = Depends(get_admin_user),  # raises 403 if not admin
        ) -> None:
            ...
    """
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This operation requires admin privileges",
        )
    return current_user


def get_editor_or_admin(
    current_user: dict = Depends(get_current_user),
) -> dict:
    """Require the current user to be an editor or admin."""
    if current_user.get("role") not in ("admin", "editor"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This operation requires editor or admin privileges",
        )
    return current_user


# ---------------------------------------------------------------------------
# Resource Ownership Check
# ---------------------------------------------------------------------------


def can_access_user_resource(
    user_id: int,
    current_user: dict = Depends(get_current_user),
) -> dict:
    """
    Check that the current user can access a user-scoped resource.

    Rules:
    - Admin can access any user's resources
    - Regular users can only access their own resources

    Usage:
        @router.get("/users/{user_id}/settings")
        async def get_user_settings(
            user_id: int,
            _: dict = Depends(can_access_user_resource),
        ) -> dict:
            ...

    NOTE: user_id is a path parameter — FastAPI resolves it from the URL
    and passes it as the first argument automatically.
    """
    if current_user.get("role") == "admin":
        return current_user  # admins can access anything

    if current_user["id"] != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only access your own resources",
        )

    return current_user


# ---------------------------------------------------------------------------
# Database Session Dependency (stub — real impl in Phase 6)
# ---------------------------------------------------------------------------


class FakeDB:
    """
    Simulated async database session.
    Replaced with SQLAlchemy AsyncSession in Phase 6.
    """

    def __init__(self) -> None:
        self._closed = False
        self._data: dict[str, list] = {}

    def close(self) -> None:
        self._closed = True

    def rollback(self) -> None:
        pass  # No-op for in-memory store

    def query(self, model_name: str) -> list:
        return self._data.get(model_name, [])

    def add(self, record: dict) -> None:
        model_name = record.get("_model", "unknown")
        self._data.setdefault(model_name, []).append(record)

    def commit(self) -> None:
        pass  # No-op for in-memory store


def get_db() -> Generator[FakeDB, None, None]:
    """
    Provide a database session for the duration of one request.

    The 'yield' pattern guarantees cleanup (session close / rollback)
    even if the route handler or a downstream dependency raises an exception.

    Real implementation (SQLAlchemy async):

        async def get_db() -> AsyncGenerator[AsyncSession, None]:
            async with AsyncSessionLocal() as session:
                try:
                    yield session
                    await session.commit()
                except Exception:
                    await session.rollback()
                    raise
                finally:
                    await session.close()
    """
    db = FakeDB()
    try:
        yield db
        db.commit()      # commit on success
    except Exception:
        db.rollback()    # rollback on error
        raise
    finally:
        db.close()       # ALWAYS close


# ---------------------------------------------------------------------------
# Permission Checker — Flexible RBAC
# ---------------------------------------------------------------------------


class RequirePermission:
    """
    Flexible permission checker dependency.

    Usage:
        require_read_users = RequirePermission("users:read")
        require_write_users = RequirePermission("users:write")

        @router.get("/users")
        async def list_users(
            _: dict = Depends(require_read_users),
        ) -> list:
            ...

    In a real system, permissions would be stored in the database
    and loaded from the JWT payload.
    """

    # Simulated permission map: role → set of permissions
    _role_permissions: dict[str, set[str]] = {
        "admin": {
            "users:read",
            "users:write",
            "users:delete",
            "products:read",
            "products:write",
            "products:delete",
            "orders:read",
            "orders:write",
            "orders:delete",
        },
        "editor": {
            "users:read",
            "products:read",
            "products:write",
            "orders:read",
        },
        "viewer": {
            "users:read",
            "products:read",
            "orders:read",
        },
    }

    def __init__(self, required_permission: str) -> None:
        self.required_permission = required_permission

    def __call__(
        self,
        current_user: dict = Depends(get_current_user),
    ) -> dict:
        """Check if the current user has the required permission."""
        role = current_user.get("role", "viewer")
        user_permissions = self._role_permissions.get(role, set())

        if self.required_permission not in user_permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Permission '{self.required_permission}' is required for this action. "
                    f"Your role '{role}' does not have this permission."
                ),
            )

        return current_user


# Create reusable permission checkers
require_users_read = RequirePermission("users:read")
require_users_write = RequirePermission("users:write")
require_users_delete = RequirePermission("users:delete")
require_products_read = RequirePermission("products:read")
require_products_write = RequirePermission("products:write")
require_orders_read = RequirePermission("orders:read")


# ---------------------------------------------------------------------------
# Annotated Type Aliases (for cleaner route signatures)
# ---------------------------------------------------------------------------

# Use these in route function signatures instead of Depends() inline:
#
#   async def list_users(pagination: PaginationDep, user: CurrentUserDep): ...
#
# instead of:
#
#   async def list_users(
#       pagination: dict = Depends(get_pagination),
#       user: dict = Depends(get_current_user),
#   ): ...

PaginationDep = Annotated[dict[str, int], Depends(get_pagination)]
AdminPaginationDep = Annotated[dict[str, int], Depends(get_admin_pagination)]
CurrentUserDep = Annotated[dict, Depends(get_current_user)]
CurrentUserOptionalDep = Annotated[dict | None, Depends(get_current_user_optional)]
AdminUserDep = Annotated[dict, Depends(get_admin_user)]
EditorOrAdminDep = Annotated[dict, Depends(get_editor_or_admin)]
DbDep = Annotated[FakeDB, Depends(get_db)]
