"""
User Router
===========
Presentation Layer — FastAPI router for user-related endpoints.

Architecture rules for this layer:
  ✅ Define HTTP routes and methods
  ✅ Validate request bodies with Pydantic (automatic via FastAPI)
  ✅ Convert service exceptions → HTTP responses
  ✅ Return response_model schemas
  ✅ Handle authentication/authorization dependencies
  ❌ No business logic — no password hashing, no uniqueness checks
  ❌ No database queries — delegate everything to the service
  ❌ No direct ORM model imports — work only with schemas
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from schemas.user_schemas import (
    UserCreate,
    UserListResponse,
    UserPasswordChange,
    UserResponse,
    UserUpdate,
)
from services.user_service import (
    DuplicateEmailError,
    InactiveUserError,
    InvalidCredentialsError,
    UserNotFoundError,
    UserService,
)

# ── Router definition ─────────────────────────────────────────────────────────
router = APIRouter(
    prefix="/users",
    tags=["Users"],
)


# ---------------------------------------------------------------------------
# Dependency providers
# ---------------------------------------------------------------------------

async def get_db() -> AsyncSession:
    """Stub — replace with your actual database session dependency."""
    raise NotImplementedError("Replace with real database session provider")


async def get_user_service(db: AsyncSession = Depends(get_db)) -> UserService:
    """
    Provide a UserService instance with all its dependencies wired together.
    This is the composition root for this domain — only this function knows
    about concrete implementations (SQLAlchemy repository, etc.).
    """
    from repositories.user_repository import UserRepository
    repo = UserRepository(db)
    return UserService(repo=repo, db=db)


async def get_current_user() -> UserResponse:
    """Stub — replace with your Phase 6 JWT authentication dependency."""
    raise NotImplementedError("Replace with your JWT get_current_user dependency")


# ---------------------------------------------------------------------------
# Exception converter helper
# ---------------------------------------------------------------------------

def _handle_service_exception(exc: Exception) -> HTTPException:
    """
    Map service-layer exceptions to HTTP responses.
    Centralizing this mapping keeps each endpoint handler clean.
    """
    if isinstance(exc, DuplicateEmailError):
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": "duplicate_email", "message": str(exc)},
        )
    if isinstance(exc, UserNotFoundError):
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "user_not_found", "message": str(exc)},
        )
    if isinstance(exc, InvalidCredentialsError):
        return HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "invalid_credentials", "message": str(exc)},
        )
    if isinstance(exc, InactiveUserError):
        return HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": "inactive_account", "message": str(exc)},
        )
    # Unknown exceptions — re-raise so the global error handler catches them
    raise exc


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
    description=(
        "Creates a new user account. The account starts as inactive until "
        "the user verifies their email address."
    ),
)
async def register_user(
    user_data: UserCreate,
    service: UserService = Depends(get_user_service),
) -> UserResponse:
    """
    Router's job: receive request → call service → return response.
    No business logic here. No database calls here.
    """
    try:
        return await service.register(user_data)
    except DuplicateEmailError as exc:
        raise _handle_service_exception(exc) from exc


@router.get(
    "/",
    response_model=UserListResponse,
    summary="List all users (paginated)",
)
async def list_users(
    page: int = Query(default=1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    is_active: bool | None = Query(default=None, description="Filter by active status"),
    service: UserService = Depends(get_user_service),
    # Uncomment to require authentication:
    # current_user: UserResponse = Depends(get_current_user),
) -> UserListResponse:
    return await service.get_users(page=page, page_size=page_size, is_active=is_active)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current authenticated user's profile",
)
async def get_current_user_profile(
    current_user: UserResponse = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
) -> UserResponse:
    """
    Returns the profile of the authenticated user.
    Authentication is enforced by the get_current_user dependency (Phase 6).
    """
    try:
        return await service.get_user(current_user.id)
    except UserNotFoundError as exc:
        raise _handle_service_exception(exc) from exc


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Get a user by ID",
)
async def get_user(
    user_id: int,
    service: UserService = Depends(get_user_service),
) -> UserResponse:
    try:
        return await service.get_user(user_id)
    except UserNotFoundError as exc:
        raise _handle_service_exception(exc) from exc


@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update a user's profile",
)
async def update_user(
    user_id: int,
    user_data: UserUpdate,
    service: UserService = Depends(get_user_service),
    # In production, add: current_user: UserResponse = Depends(require_permission("users:update"))
) -> UserResponse:
    """Partial update — only provided fields are changed."""
    try:
        return await service.update_user(user_id, user_data)
    except UserNotFoundError as exc:
        raise _handle_service_exception(exc) from exc


@router.post(
    "/me/change-password",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Change the authenticated user's password",
)
async def change_password(
    password_data: UserPasswordChange,
    current_user: UserResponse = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
) -> None:
    """
    Change password — requires the current password to be provided.
    Returns 204 No Content on success (no response body).
    """
    try:
        await service.change_password(
            user_id=current_user.id,
            current_password=password_data.current_password,
            new_password=password_data.new_password,
        )
    except (UserNotFoundError, InvalidCredentialsError) as exc:
        raise _handle_service_exception(exc) from exc


@router.post(
    "/{user_id}/activate",
    response_model=UserResponse,
    summary="Activate a user account (after email verification)",
)
async def activate_user(
    user_id: int,
    service: UserService = Depends(get_user_service),
) -> UserResponse:
    try:
        return await service.activate_account(user_id)
    except UserNotFoundError as exc:
        raise _handle_service_exception(exc) from exc


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Deactivate a user account",
    # In production: dependencies=[Depends(require_permission("users:delete"))]
)
async def deactivate_user(
    user_id: int,
    service: UserService = Depends(get_user_service),
) -> None:
    """
    Soft-deletes the user account (sets is_active=False).
    The record is retained for audit purposes.
    """
    try:
        await service.deactivate_account(user_id)
    except UserNotFoundError as exc:
        raise _handle_service_exception(exc) from exc
