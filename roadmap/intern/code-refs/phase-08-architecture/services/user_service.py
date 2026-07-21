"""
User Service
============
Service (Business Logic) Layer — all business rules for user management.

Architecture rules for this layer:
  ✅ Enforce business rules (uniqueness, validation, workflow)
  ✅ Orchestrate multiple repository operations
  ✅ Hash passwords, generate tokens
  ✅ Trigger events (email, analytics)
  ❌ No SQL — delegate to UserRepository
  ❌ No HTTP knowledge — no HTTPException, no status codes
  ❌ Minimal FastAPI imports — only what is absolutely necessary
"""

from __future__ import annotations

import logging
from typing import Optional

from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession

from models.user_model import UserORM
from repositories.user_repository import UserRepository
from schemas.user_schemas import (
    UserCreate,
    UserListResponse,
    UserResponse,
    UserUpdate,
)

logger = logging.getLogger(__name__)

# Password hashing configuration — bcrypt is the industry standard
_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ---------------------------------------------------------------------------
# Custom exception classes
# ---------------------------------------------------------------------------
class DuplicateEmailError(Exception):
    """Raised when attempting to register an email that already exists."""


class UserNotFoundError(Exception):
    """Raised when a user lookup returns no result."""


class InvalidCredentialsError(Exception):
    """Raised when authentication fails (wrong password)."""


class InactiveUserError(Exception):
    """Raised when an inactive user attempts an action requiring active status."""


# ---------------------------------------------------------------------------
# UserService
# ---------------------------------------------------------------------------
class UserService:
    """
    All business logic related to user management.

    Inject via FastAPI's dependency system:
        service = UserService(UserRepository(db))

    The service owns the transaction lifecycle — it calls commit() after
    successful operations. Repositories call flush() (not commit).
    """

    def __init__(self, repo: UserRepository, db: AsyncSession) -> None:
        self._repo = repo
        self._db = db

    # ── Registration & Account Management ─────────────────────────────────

    async def register(self, user_data: UserCreate) -> UserResponse:
        """
        Register a new user account.

        Business rules enforced:
        1. Email must be unique
        2. Password is hashed before storage (never stored in plaintext)
        3. New accounts start as inactive (require email verification)

        Raises:
            DuplicateEmailError: if the email is already registered
        """
        # Rule 1: email uniqueness
        if await self._repo.exists_by_email(user_data.email):
            raise DuplicateEmailError(
                f"The email '{user_data.email}' is already registered."
            )

        # Rule 2: hash the password
        hashed = _pwd_context.hash(user_data.password)

        # Rule 3: create inactive account
        user = UserORM(
            email=user_data.email.lower().strip(),
            hashed_password=hashed,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            is_active=False,  # ← must verify email first
        )

        created = await self._repo.create(user)
        await self._db.commit()  # Service owns the commit

        logger.info("New user registered | id=%s email=%s", created.id, created.email)

        # In production: await self._event_bus.publish(UserRegisteredEvent(...))
        # This triggers welcome email, analytics tracking, free trial provisioning

        return UserResponse.model_validate(created)

    async def activate_account(self, user_id: int) -> UserResponse:
        """
        Activate a user account after email verification.

        In a real system this is called with a signed token from the
        verification email. Token validation is handled by the auth service.
        """
        activated = await self._repo.activate(user_id)
        if not activated:
            raise UserNotFoundError(f"User with id={user_id} not found.")

        await self._db.commit()
        logger.info("User account activated | id=%s", user_id)

        user = await self._repo.find_by_id(user_id)
        return UserResponse.model_validate(user)

    async def deactivate_account(self, user_id: int) -> None:
        """
        Deactivate (soft-delete) a user account.
        The user record is retained for audit purposes.
        """
        deactivated = await self._repo.deactivate(user_id)
        if not deactivated:
            raise UserNotFoundError(f"User with id={user_id} not found.")
        await self._db.commit()
        logger.info("User account deactivated | id=%s", user_id)

    # ── Authentication helpers ─────────────────────────────────────────────

    async def authenticate(self, email: str, password: str) -> UserResponse:
        """
        Verify credentials and return the user.

        Note: This returns a user response — it does NOT issue JWT tokens.
        Token issuance is the responsibility of the auth service (Phase 6).

        Raises:
            InvalidCredentialsError: if email not found or password is wrong
            InactiveUserError: if the account is not activated
        """
        user = await self._repo.find_by_email(email)

        # Use constant-time comparison to prevent timing attacks
        # Even if user is None, we still call verify to prevent timing differences
        dummy_hash = "$2b$12$dummy.hash.to.prevent.timing.attacks"
        stored_hash = user.hashed_password if user else dummy_hash

        if not _pwd_context.verify(password, stored_hash) or user is None:
            raise InvalidCredentialsError("Invalid email or password.")

        if not user.is_active:
            raise InactiveUserError("This account has not been activated.")

        # Record the login timestamp
        await self._repo.record_login(user.id)
        await self._db.commit()

        return UserResponse.model_validate(user)

    async def change_password(
        self,
        user_id: int,
        current_password: str,
        new_password: str,
    ) -> None:
        """
        Change a user's password after verifying the current one.

        Business rules:
        - Current password must be correct
        - New password must differ from current password
        """
        user = await self._repo.find_by_id(user_id)
        if user is None:
            raise UserNotFoundError(f"User with id={user_id} not found.")

        if not _pwd_context.verify(current_password, user.hashed_password):
            raise InvalidCredentialsError("Current password is incorrect.")

        if _pwd_context.verify(new_password, user.hashed_password):
            raise ValueError("New password must differ from the current password.")

        user.hashed_password = _pwd_context.hash(new_password)
        await self._repo.update(user)
        await self._db.commit()
        logger.info("Password changed | user_id=%s", user_id)

    # ── CRUD operations ────────────────────────────────────────────────────

    async def get_user(self, user_id: int) -> UserResponse:
        """Fetch a user by ID. Raises UserNotFoundError if not found."""
        user = await self._repo.find_by_id(user_id)
        if user is None:
            raise UserNotFoundError(f"User with id={user_id} not found.")
        return UserResponse.model_validate(user)

    async def get_users(
        self,
        page: int = 1,
        page_size: int = 20,
        is_active: Optional[bool] = None,
    ) -> UserListResponse:
        """Paginated user list with optional active filter."""
        users, total = await self._repo.find_all(
            page=page,
            page_size=page_size,
            is_active=is_active,
        )
        return UserListResponse.from_query(users, total, page, page_size)

    async def update_user(self, user_id: int, user_data: UserUpdate) -> UserResponse:
        """
        Update user profile fields.

        Only updates fields that are explicitly provided (partial update).
        """
        user = await self._repo.find_by_id(user_id)
        if user is None:
            raise UserNotFoundError(f"User with id={user_id} not found.")

        # model_dump(exclude_unset=True) returns only fields the client sent
        updates = user_data.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(user, field, value)

        updated = await self._repo.update(user)
        await self._db.commit()
        return UserResponse.model_validate(updated)
