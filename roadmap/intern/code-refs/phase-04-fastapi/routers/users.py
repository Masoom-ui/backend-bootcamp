"""
code-refs/phase-04-fastapi/routers/users.py

Complete users router demonstrating:
- All CRUD endpoints following REST conventions
- Proper HTTP status codes
- Dependency Injection (pagination, auth stub, db stub)
- Response models (sensitive fields never returned)
- HTTPException for expected errors
- Custom AppException for domain errors

In Phase 6 (Database Integration), the in-memory dict is replaced
with real SQLAlchemy async queries. The router interface stays the same.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

# Import from sibling packages (when running as a package)
# In a flat file structure, adjust import paths accordingly
try:
    from ..dependencies.common import (
        PaginationParams,
        get_admin_user,
        get_current_user,
        get_pagination,
    )
    from ..schemas.user import (
        UserCreate,
        UserListResponse,
        UserResponse,
        UserUpdate,
    )
except ImportError:
    # Fallback for running standalone — inline stubs
    from dataclasses import dataclass
    from pydantic import BaseModel, EmailStr, Field

    class UserCreate(BaseModel):  # type: ignore[no-redef]
        name: str
        email: str
        password: str
        role: str = "viewer"

    class UserUpdate(BaseModel):  # type: ignore[no-redef]
        name: str | None = None
        email: str | None = None
        role: str | None = None
        active: bool | None = None

    class UserResponse(BaseModel):  # type: ignore[no-redef]
        id: int
        name: str
        email: str
        role: str
        active: bool
        created_at: datetime

    class UserListResponse(BaseModel):  # type: ignore[no-redef]
        data: list[UserResponse]
        total: int
        skip: int
        limit: int

    def get_pagination(skip: int = 0, limit: int = 20) -> dict:
        return {"skip": max(0, skip), "limit": min(limit, 100)}

    def get_current_user() -> dict:
        return {"id": 1, "name": "Alice", "role": "admin"}

    def get_admin_user(user: dict = Depends(get_current_user)) -> dict:
        if user.get("role") != "admin":
            raise HTTPException(403, "Admin required")
        return user

    PaginationParams = dict  # type: ignore[misc,assignment]


# ---------------------------------------------------------------------------
# In-Memory "Database" (replaced by real DB in Phase 6)
# ---------------------------------------------------------------------------

_users_db: dict[int, dict] = {
    1: {
        "id": 1,
        "name": "Alice Admin",
        "email": "alice@example.com",
        "password_hash": "$2b$12$...",  # bcrypt hash — never the plaintext
        "role": "admin",
        "active": True,
        "created_at": datetime(2024, 1, 1, tzinfo=timezone.utc),
        "updated_at": datetime(2024, 1, 1, tzinfo=timezone.utc),
    },
    2: {
        "id": 2,
        "name": "Bob Viewer",
        "email": "bob@example.com",
        "password_hash": "$2b$12$...",
        "role": "viewer",
        "active": True,
        "created_at": datetime(2024, 2, 1, tzinfo=timezone.utc),
        "updated_at": datetime(2024, 2, 1, tzinfo=timezone.utc),
    },
}

_next_id: int = 3


def _now() -> datetime:
    return datetime.now(tz=timezone.utc)


def _get_user_or_404(user_id: int) -> dict:
    """
    Helper: look up a user in the in-memory store and raise 404 if not found.
    In Phase 6 this becomes: await user_repository.get_by_id(db, user_id)
    """
    user = _users_db.get(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found",
        )
    return user


# ---------------------------------------------------------------------------
# Router Definition
# ---------------------------------------------------------------------------

router = APIRouter()

# Type aliases for cleaner signatures
PaginationDep = Annotated[dict, Depends(get_pagination)]
CurrentUserDep = Annotated[dict, Depends(get_current_user)]
AdminUserDep = Annotated[dict, Depends(get_admin_user)]


# ---------------------------------------------------------------------------
# GET /users — List all users
# ---------------------------------------------------------------------------


@router.get(
    "/",
    response_model=UserListResponse,
    summary="List users",
    description=(
        "Retrieve a paginated list of users.\n\n"
        "**Admin only.** Use `?role=admin` to filter by role. "
        "Use `?active=false` to include deactivated accounts."
    ),
)
async def list_users(
    pagination: PaginationDep,
    _admin: AdminUserDep,  # underscore = used only for its side-effect (auth check)
    role: str | None = Query(default=None, description="Filter by role (admin, viewer)"),
    active: bool | None = Query(default=None, description="Filter by active status"),
    search: str | None = Query(default=None, description="Search by name or email"),
) -> UserListResponse:
    """
    Returns a paginated list of users.

    Accessible only to admin users.
    Supports filtering by role, active status, and free-text search.
    """
    all_users = list(_users_db.values())

    # Apply filters
    if role is not None:
        all_users = [u for u in all_users if u["role"] == role]

    if active is not None:
        all_users = [u for u in all_users if u["active"] == active]

    if search is not None:
        search_lower = search.lower()
        all_users = [
            u
            for u in all_users
            if search_lower in u["name"].lower() or search_lower in u["email"].lower()
        ]

    total = len(all_users)
    skip = pagination["skip"]
    limit = pagination["limit"]
    paginated = all_users[skip : skip + limit]

    return UserListResponse(
        data=[UserResponse(**u) for u in paginated],
        total=total,
        skip=skip,
        limit=limit,
    )


# ---------------------------------------------------------------------------
# GET /users/me — Get the current authenticated user
# ---------------------------------------------------------------------------


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user",
    description="Returns the profile of the currently authenticated user.",
)
async def get_my_profile(current_user: CurrentUserDep) -> UserResponse:
    """
    Returns the profile of the authenticated user.

    NOTE: /me must be defined BEFORE /{user_id} to prevent FastAPI
    from interpreting 'me' as an integer user_id.
    """
    user = _users_db.get(current_user["id"])
    if user is None:
        # This should never happen if auth is working correctly
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Your user account was not found. Please contact support.",
        )
    return UserResponse(**user)


# ---------------------------------------------------------------------------
# GET /users/{user_id} — Get a single user
# ---------------------------------------------------------------------------


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Get user by ID",
    responses={
        404: {
            "description": "User not found",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "User with ID 42 not found",
                    }
                }
            },
        }
    },
)
async def get_user(
    user_id: int,
    current_user: CurrentUserDep,
) -> UserResponse:
    """
    Retrieve a single user by ID.

    Regular users can only retrieve their own profile.
    Admin users can retrieve any profile.
    """
    # Authorization check: regular users can only see themselves
    if current_user.get("role") != "admin" and current_user["id"] != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own profile",
        )

    user = _get_user_or_404(user_id)
    return UserResponse(**user)


# ---------------------------------------------------------------------------
# POST /users — Create a new user
# ---------------------------------------------------------------------------


@router.post(
    "/",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create user",
    description="Create a new user account. Admin only.",
)
async def create_user(
    user_in: UserCreate,
    _admin: AdminUserDep,
) -> UserResponse:
    """
    Create a new user.

    - **name**: required, 1-100 characters
    - **email**: required, valid email, must be unique
    - **password**: required, min 8 characters (stored as bcrypt hash)
    - **role**: optional, defaults to "viewer"
    """
    global _next_id

    # Check for duplicate email (in real app: db query with unique constraint)
    existing_emails = {u["email"].lower() for u in _users_db.values()}
    if user_in.email.lower() in existing_emails:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A user with email '{user_in.email}' already exists",
        )

    now = _now()
    user_id = _next_id
    _next_id += 1

    new_user: dict = {
        "id": user_id,
        "name": user_in.name,
        "email": user_in.email.lower(),
        # In a real app: hash the password with bcrypt
        # "password_hash": bcrypt.hashpw(user_in.password.encode(), bcrypt.gensalt()).decode()
        "password_hash": f"hashed_{user_in.password}",  # stub
        "role": user_in.role,
        "active": True,
        "created_at": now,
        "updated_at": now,
    }

    _users_db[user_id] = new_user

    return UserResponse(**new_user)


# ---------------------------------------------------------------------------
# PATCH /users/{user_id} — Partial update
# ---------------------------------------------------------------------------


@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update user",
    description="Partially update a user. Only the fields provided are changed.",
)
async def update_user(
    user_id: int,
    user_in: UserUpdate,
    current_user: CurrentUserDep,
) -> UserResponse:
    """
    Partial update (PATCH semantics):
    - Only updates fields present in the request body
    - Fields omitted from the body are NOT changed

    Regular users can only update their own profile.
    Only admins can change the `role` field.
    """
    # Authorization: regular users can only update themselves
    if current_user.get("role") != "admin" and current_user["id"] != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update your own profile",
        )

    existing_user = _get_user_or_404(user_id)

    # Only admins can change roles
    if user_in.role is not None and current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can change user roles",
        )

    # Check email uniqueness if email is being changed
    if user_in.email is not None:
        existing_emails = {
            u["email"].lower()
            for uid, u in _users_db.items()
            if uid != user_id
        }
        if user_in.email.lower() in existing_emails:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Email '{user_in.email}' is already taken",
            )

    # Apply only the fields that were explicitly provided
    updates = user_in.model_dump(exclude_unset=True)
    if "email" in updates:
        updates["email"] = updates["email"].lower()

    updated_user = {**existing_user, **updates, "updated_at": _now()}
    _users_db[user_id] = updated_user

    return UserResponse(**updated_user)


# ---------------------------------------------------------------------------
# DELETE /users/{user_id} — Delete a user
# ---------------------------------------------------------------------------


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete user",
    description="Permanently delete a user. **Admin only.** This action cannot be undone.",
)
async def delete_user(
    user_id: int,
    _admin: AdminUserDep,
) -> None:
    """
    Delete a user permanently.

    Returns 204 No Content on success (no body returned).
    Returns 404 if the user does not exist.
    """
    _get_user_or_404(user_id)  # raises 404 if not found
    del _users_db[user_id]
    # Return None — FastAPI sends 204 with no body


# ---------------------------------------------------------------------------
# POST /users/{user_id}/deactivate — Soft delete
# ---------------------------------------------------------------------------


@router.post(
    "/{user_id}/deactivate",
    response_model=UserResponse,
    summary="Deactivate user",
    description=(
        "Deactivate a user account (soft delete). "
        "The user can no longer log in but their data is preserved. "
        "**Admin only.**"
    ),
)
async def deactivate_user(
    user_id: int,
    _admin: AdminUserDep,
) -> UserResponse:
    """
    Soft-delete pattern: set active=False instead of deleting the row.

    Benefits over hard delete:
    - Preserves data for audit trails
    - Can be reversed (reactivation endpoint)
    - Doesn't break foreign key references
    """
    user = _get_user_or_404(user_id)

    if not user["active"]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User {user_id} is already deactivated",
        )

    user["active"] = False
    user["updated_at"] = _now()
    _users_db[user_id] = user

    return UserResponse(**user)


# ---------------------------------------------------------------------------
# POST /users/{user_id}/activate — Reactivate
# ---------------------------------------------------------------------------


@router.post(
    "/{user_id}/activate",
    response_model=UserResponse,
    summary="Activate user",
    description="Reactivate a previously deactivated user account. **Admin only.**",
)
async def activate_user(
    user_id: int,
    _admin: AdminUserDep,
) -> UserResponse:
    """Reactivate a deactivated user account."""
    user = _get_user_or_404(user_id)

    if user["active"]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User {user_id} is already active",
        )

    user["active"] = True
    user["updated_at"] = _now()
    _users_db[user_id] = user

    return UserResponse(**user)
