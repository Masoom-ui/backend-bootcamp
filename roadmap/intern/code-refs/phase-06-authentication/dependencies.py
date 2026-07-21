"""
Authentication Dependencies
============================
FastAPI dependencies for authentication and authorization.

All protected routes use these dependencies via Depends().

Available dependencies:
    get_current_user        — Decode JWT, load user (401 if invalid)
    get_current_active_user — get_current_user + check is_active
    require_verified_email  — get_current_active_user + check is_verified
    require_role(role)      — Factory: require specific role
    require_permission(r,a) — Factory: require specific resource:action permission

Usage:
    from dependencies import get_current_active_user, require_permission

    # Basic auth — just needs a valid JWT
    @router.get("/profile")
    async def profile(user: User = Depends(get_current_active_user)):
        return user

    # Permission-based auth
    @router.delete("/employees/{id}")
    async def delete_employee(
        id: UUID,
        user: User = Depends(require_permission("employees", "delete"))
    ):
        ...

    # Role-based auth (simpler but less granular)
    @router.get("/admin/stats")
    async def admin_stats(user: User = Depends(require_role("admin"))):
        ...
"""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from auth_utils import decode_access_token, get_token_blacklist
from database import get_db
from models import Role, User

# Tells FastAPI where to look for the Bearer token in requests.
# tokenUrl is used by Swagger UI's "Authorize" button.
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login",
    scheme_name="JWT",
    description="Enter the access_token from the login response.",
)

# ──────────────────────────────────────────────────────────────────────────────
# CORE AUTH DEPENDENCY
# ──────────────────────────────────────────────────────────────────────────────


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Core authentication dependency.

    Validates the JWT and loads the corresponding user from the database.

    Process:
    1. Extract Bearer token from Authorization header (OAuth2PasswordBearer)
    2. Decode the JWT — verifies signature and expiry
    3. Ensure token type is "access" (not a refresh token)
    4. Check token is not blacklisted in Redis (if JTI present)
    5. Load user from database
    6. Return the User model instance

    Raises:
        HTTPException 401: If token is missing, invalid, expired, or user not found.

    Usage:
        @router.get("/protected")
        async def protected(user: User = Depends(get_current_user)):
            return {"user_id": user.id}
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # Step 1: Decode and validate JWT
    try:
        payload = decode_access_token(token)
    except JWTError:
        raise credentials_exception

    # Step 2: Extract user ID from token subject
    user_id_str: str | None = payload.get("sub")
    if not user_id_str:
        raise credentials_exception

    # Step 3: Check token blacklist (Redis)
    jti: str | None = payload.get("jti")
    if jti:
        try:
            blacklist = get_token_blacklist()
            if await blacklist.is_blacklisted(jti):
                raise credentials_exception
        except Exception:
            # If Redis is unavailable, decide: fail open (allow) or fail closed (deny)?
            # For high-security systems, fail closed:
            # raise credentials_exception
            # For most systems, fail open (log the error):
            pass  # Allow request if Redis is unavailable

    # Step 4: Check mass invalidation (password change)
    iat_timestamp: int | None = payload.get("iat")
    if iat_timestamp and jti:
        from datetime import datetime
        token_issued_at = datetime.utcfromtimestamp(iat_timestamp)
        try:
            blacklist = get_token_blacklist()
            is_valid = await blacklist.was_issued_before_invalidation(
                user_id_str, token_issued_at
            )
            if not is_valid:
                raise credentials_exception
        except HTTPException:
            raise
        except Exception:
            pass  # Fail open if Redis unavailable

    # Step 5: Load user from database
    try:
        user_id = UUID(user_id_str)
    except ValueError:
        raise credentials_exception

    result = await db.execute(
        select(User).where(
            User.id == user_id,
            User.deleted_at.is_(None),
        )
    )
    user = result.scalar_one_or_none()

    if user is None:
        raise credentials_exception

    return user


# ──────────────────────────────────────────────────────────────────────────────
# LAYERED DEPENDENCIES
# ──────────────────────────────────────────────────────────────────────────────


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """
    Extends get_current_user by also verifying the account is active.

    Use this as the base dependency for most protected routes.
    An inactive account cannot access any protected resource.

    Raises:
        HTTPException 401: If the user account is disabled.
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your account has been disabled. Please contact support.",
        )
    return current_user


async def require_verified_email(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> User:
    """
    Extends get_current_active_user by requiring email verification.

    Use this for sensitive operations that should only be accessible
    to verified users (e.g., changing payment info, bulk exports).

    Raises:
        HTTPException 403: If the user's email is not verified.
    """
    if not current_user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Email verification required. "
                "Please verify your email address before accessing this feature."
            ),
        )
    return current_user


# ──────────────────────────────────────────────────────────────────────────────
# ROLE-BASED ACCESS CONTROL
# ──────────────────────────────────────────────────────────────────────────────


def require_role(*required_roles: str):
    """
    Factory that creates a dependency requiring at least one of the given roles.

    Admins bypass all role checks (admin can do everything).

    Args:
        *required_roles: One or more role names. User must have at least one.

    Returns:
        A FastAPI dependency function.

    Usage:
        # Single role
        @router.get("/hr/report")
        async def hr_report(user: User = Depends(require_role("hr_manager"))):
            ...

        # Multiple acceptable roles
        @router.get("/reports")
        async def reports(user: User = Depends(require_role("admin", "hr_manager", "viewer"))):
            ...
    """
    async def _dependency(
        current_user: Annotated[User, Depends(get_current_active_user)],
        db: AsyncSession = Depends(get_db),
    ) -> User:
        # Load roles if not already loaded (use selectinload to avoid N+1)
        if not hasattr(current_user, "_roles_loaded"):
            result = await db.execute(
                select(User)
                .options(selectinload(User.roles))
                .where(User.id == current_user.id)
            )
            current_user = result.scalar_one()

        user_role_names = {role.name for role in current_user.roles}

        # Admin bypasses all role restrictions
        if "admin" in user_role_names:
            return current_user

        # Check if user has any of the required roles
        if not user_role_names.intersection(set(required_roles)):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Access denied. Required role(s): {', '.join(required_roles)}. "
                    f"Your roles: {', '.join(user_role_names) or 'none'}."
                ),
            )
        return current_user

    return _dependency


# ──────────────────────────────────────────────────────────────────────────────
# PERMISSION-BASED ACCESS CONTROL
# ──────────────────────────────────────────────────────────────────────────────


def require_permission(resource: str, action: str):
    """
    Factory that creates a dependency requiring a specific permission.

    Checks if any of the user's roles grant the specified resource:action permission.
    Admins bypass permission checks.

    Args:
        resource: The resource to access (e.g., "employees", "reports", "payroll").
        action: The action to perform (e.g., "read", "write", "delete", "export").

    Returns:
        A FastAPI dependency function.

    Usage:
        # Only users with "reports:export" permission
        @router.get("/reports/export")
        async def export(user: User = Depends(require_permission("reports", "export"))):
            ...

        # Only users with "employees:delete" permission
        @router.delete("/employees/{id}")
        async def delete(id: UUID, user: User = Depends(require_permission("employees", "delete"))):
            ...
    """
    async def _dependency(
        current_user: Annotated[User, Depends(get_current_active_user)],
        db: AsyncSession = Depends(get_db),
    ) -> User:
        from models import Permission, role_permissions, user_roles

        # Load user's roles and permissions using a single efficient query
        # Instead of N+1 (loading each role's permissions separately)
        result = await db.execute(
            select(User)
            .options(
                selectinload(User.roles).selectinload(Role.permissions)
            )
            .where(User.id == current_user.id)
        )
        user_with_perms = result.scalar_one_or_none()

        if not user_with_perms:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)

        # Check roles and permissions
        for role in user_with_perms.roles:
            # Admin role bypasses all permission checks
            if role.name == "admin":
                return current_user

            # Check if this role has the required permission
            for perm in role.permissions:
                if perm.resource == resource and perm.action == action:
                    return current_user

        # No matching permission found
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"You don't have the required permission: {resource}:{action}. "
                "Contact your administrator to request access."
            ),
        )

    return _dependency


# ──────────────────────────────────────────────────────────────────────────────
# SAME-USER OR ADMIN PATTERN
# ──────────────────────────────────────────────────────────────────────────────


def require_same_user_or_admin(user_id_param: str = "user_id"):
    """
    Factory that allows access only if the authenticated user IS the target user,
    OR if they have the "admin" role.

    This is the pattern for endpoints like "edit my own profile" — a user can
    edit their own data, but only admins can edit others'.

    Args:
        user_id_param: The path parameter name containing the target user's UUID.

    Usage:
        @router.patch("/users/{user_id}")
        async def update_user(
            user_id: UUID,
            user: User = Depends(require_same_user_or_admin("user_id"))
        ):
            ...
    """
    from fastapi import Path

    async def _dependency(
        current_user: Annotated[User, Depends(get_current_active_user)],
        db: AsyncSession = Depends(get_db),
        # Dynamic path parameter extraction
        target_user_id: UUID = Path(..., alias=user_id_param),
    ) -> User:
        # Load roles
        result = await db.execute(
            select(User)
            .options(selectinload(User.roles))
            .where(User.id == current_user.id)
        )
        current_user = result.scalar_one()

        is_admin = any(r.name == "admin" for r in current_user.roles)
        is_same_user = current_user.id == target_user_id

        if not is_admin and not is_same_user:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only modify your own profile.",
            )
        return current_user

    return _dependency


# ──────────────────────────────────────────────────────────────────────────────
# OPTIONAL AUTH (for public endpoints with enhanced features for logged-in users)
# ──────────────────────────────────────────────────────────────────────────────


async def get_optional_user(
    token: Annotated[str | None, Depends(OAuth2PasswordBearer(
        tokenUrl="/auth/login", auto_error=False
    ))],
    db: AsyncSession = Depends(get_db),
) -> User | None:
    """
    Optional authentication dependency.

    Returns the current user if authenticated, None if not.
    Does NOT raise an error for missing/invalid tokens.

    Use this for public endpoints that provide additional features to
    authenticated users (e.g., "like" button only shows for logged-in users).

    Usage:
        @router.get("/posts")
        async def list_posts(
            current_user: User | None = Depends(get_optional_user)
        ):
            posts = await get_published_posts()
            if current_user:
                # Add like status for each post
                ...
            return posts
    """
    if not token:
        return None
    try:
        return await get_current_user(token, db)
    except HTTPException:
        return None
