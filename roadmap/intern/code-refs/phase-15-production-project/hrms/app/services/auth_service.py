"""
Authentication service — all auth business logic lives here.

This service is responsible for:
  - User registration (with email verification)
  - Login (with brute-force protection)
  - Logout (refresh token revocation)
  - Refresh token rotation
  - Forgot password flow
  - Reset password flow
  - Email verification flow

WHY a service class instead of standalone functions?
  A class lets us inject the database session and Redis client via __init__.
  This makes the service testable: in unit tests, you pass mock objects.
  Standalone functions would need to read from global state.

WHY separate this from the router?
  The router handles HTTP concerns (request parsing, response formatting, status codes).
  The service handles business logic (what SHOULD happen, business rules).
  This separation means the same logic can be tested without starting an HTTP server.
"""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

import structlog
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import (
    AccountLockedError,
    AccountNotVerifiedError,
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    InvalidTokenError,
    TokenExpiredError,
    UserNotFoundError,
)
from app.core.security import (
    create_access_token,
    generate_secure_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.user import EmailVerification, PasswordReset, RefreshToken, User
from app.repositories.user import UserRepository
from app.repositories.token import TokenRepository
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserResponse,
)
from app.tasks.email import (
    send_password_reset_email,
    send_verification_email,
    send_welcome_email,
)

if TYPE_CHECKING:
    pass

settings = get_settings()
logger = structlog.get_logger(__name__)


class AuthService:
    """
    Service layer for all authentication operations.

    Constructor dependencies (injected, not imported globally):
      db:    SQLAlchemy async session for DB operations
      redis: Redis async client for caching and session data
    """

    def __init__(self, db: AsyncSession, redis: Redis) -> None:
        self.db = db
        self.redis = redis
        self.user_repo = UserRepository(db)
        self.token_repo = TokenRepository(db)

    # ─── Registration ──────────────────────────────────────────────────────────

    async def register(self, request: RegisterRequest) -> UserResponse:
        """
        Register a new user and send an email verification link.

        Steps:
          1. Check email uniqueness (fast-fail)
          2. Hash the password (bcrypt, slow by design)
          3. Create the user record
          4. Generate a verification token (raw token → email, hash → DB)
          5. Queue the verification email via Celery (non-blocking)

        Returns the new user (is_verified=False until email confirmed).
        """
        log = logger.bind(email=request.email)

        # 1. Fail fast if email already registered
        existing = await self.user_repo.get_by_email(request.email)
        if existing is not None:
            log.warning("registration_duplicate_email")
            raise EmailAlreadyRegisteredError(f"Email already registered: {request.email}")

        # 2. Hash password (this is intentionally slow — bcrypt cost ~12)
        hashed = hash_password(request.password)

        # 3. Create user in DB
        user = await self.user_repo.create(
            email=request.email,
            hashed_password=hashed,
            first_name=request.first_name,
            last_name=request.last_name,
        )
        log = log.bind(user_id=str(user.id))

        # 4. Generate email verification token
        raw_token = generate_secure_token()   # 32 bytes = 256 bits of entropy
        token_hash = hash_token(raw_token)    # SHA-256 hash stored in DB

        expires_at = datetime.now(timezone.utc) + timedelta(hours=24)
        await self.token_repo.create_email_verification(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )

        # 5. Queue email (Celery task — returns immediately, sends asynchronously)
        send_verification_email.delay(
            user_email=user.email,
            user_name=user.first_name,
            verification_token=raw_token,
        )

        log.info("user_registered")
        return UserResponse.from_user(user)

    # ─── Login ─────────────────────────────────────────────────────────────────

    async def login(self, request: LoginRequest, ip_address: str) -> TokenResponse:
        """
        Authenticate a user and issue JWT + refresh token.

        Security features:
          - Account lockout after MAX_LOGIN_ATTEMPTS failures
          - Reset failed_attempts on successful login
          - Constant-time-ish failure (always check password, even for non-existent users)
          - Refresh token stored as hash in DB (not plaintext)
        """
        log = logger.bind(email=request.email, ip=ip_address)

        # Load user (don't short-circuit early — always attempt password verify
        # to prevent email enumeration via timing attacks)
        user = await self.user_repo.get_by_email(request.email)

        # If user doesn't exist, still run a dummy verify to consume similar time
        if user is None:
            # Simulate bcrypt verify to maintain constant time
            verify_password("dummy", "$2b$12$dummmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm")
            log.warning("login_unknown_email")
            raise InvalidCredentialsError("Invalid email or password")

        # Check if account is locked
        if user.is_locked:
            log.warning("login_locked_account", locked_until=str(user.locked_until))
            raise AccountLockedError(
                f"Account locked until {user.locked_until.isoformat()}",
                locked_until=user.locked_until,
            )

        # Check if account is active
        if not user.is_active:
            log.warning("login_inactive_account")
            raise InvalidCredentialsError("Account is inactive")

        # Verify password
        if not verify_password(request.password, user.hashed_password):
            new_attempts = user.failed_attempts + 1

            if new_attempts >= settings.max_login_attempts:
                # Lock the account
                locked_until = datetime.now(timezone.utc) + timedelta(
                    minutes=settings.account_lockout_minutes
                )
                await self.user_repo.lock_account(user.id, locked_until)
                log.warning(
                    "login_account_locked",
                    attempts=new_attempts,
                    locked_until=str(locked_until),
                )
                raise AccountLockedError(
                    f"Account locked for {settings.account_lockout_minutes} minutes",
                    locked_until=locked_until,
                )

            await self.user_repo.increment_failed_attempts(user.id, new_attempts)
            log.warning("login_wrong_password", attempts=new_attempts)
            raise InvalidCredentialsError("Invalid email or password")

        # Check email verification
        if not user.is_verified:
            log.warning("login_unverified_email")
            raise AccountNotVerifiedError("Please verify your email before logging in")

        # ── Successful authentication ──────────────────────────────────────────

        # Reset failed attempts and update last_login
        await self.user_repo.update_login_success(user.id, ip_address)

        # Generate access token (short-lived, stateless JWT)
        access_token = create_access_token(
            user_id=str(user.id),
            extra_claims={"email": user.email},
        )

        # Generate refresh token (long-lived, stored in DB as hash)
        raw_refresh_token = generate_secure_token()
        refresh_token_hash = hash_token(raw_refresh_token)

        await self.token_repo.create_refresh_token(
            user_id=user.id,
            token_hash=refresh_token_hash,
            device_info=request.device_info,
            ip_address=ip_address,
            expires_at=datetime.now(timezone.utc) + timedelta(
                days=settings.jwt_refresh_token_expire_days
            ),
        )

        log.info("login_success")
        return TokenResponse(
            access_token=access_token,
            refresh_token=raw_refresh_token,
            token_type="bearer",
            expires_in=settings.jwt_access_token_expire_minutes * 60,
            user=UserResponse.from_user(user),
        )

    # ─── Logout ────────────────────────────────────────────────────────────────

    async def logout(self, refresh_token: str) -> None:
        """
        Revoke the provided refresh token.

        We look up the token by its hash (we never store the raw token).
        If the token doesn't exist or is already revoked, we do nothing —
        logout should always succeed from the user's perspective.
        """
        token_hash = hash_token(refresh_token)
        token_record = await self.token_repo.get_refresh_token_by_hash(token_hash)

        if token_record and not token_record.revoked_at:
            await self.token_repo.revoke_refresh_token(token_record.id)
            logger.info("logout_success", user_id=str(token_record.user_id))

    # ─── Token Refresh ────────────────────────────────────────────────────────

    async def refresh_tokens(self, request: RefreshRequest) -> TokenResponse:
        """
        Exchange a valid refresh token for a new access token + refresh token.

        This implements REFRESH TOKEN ROTATION:
          1. Validate the incoming refresh token
          2. Revoke it immediately (single-use)
          3. Issue a brand-new access token + refresh token

        WHY rotate?
          If a refresh token is stolen, the legitimate user's next refresh will
          detect the conflict (the stolen token was already used) and the system
          can alert the user. Without rotation, a stolen refresh token is usable
          indefinitely.
        """
        token_hash = hash_token(request.refresh_token)
        token_record = await self.token_repo.get_refresh_token_by_hash(token_hash)

        if token_record is None:
            logger.warning("refresh_token_not_found")
            raise InvalidTokenError("Refresh token not found")

        if not token_record.is_valid:
            # Token is either revoked or expired
            if token_record.revoked_at:
                # This could indicate token theft — same token used twice
                logger.warning(
                    "refresh_token_reuse_detected",
                    user_id=str(token_record.user_id),
                    token_id=str(token_record.id),
                )
                # Revoke all active tokens for this user (security measure)
                await self.token_repo.revoke_all_user_tokens(token_record.user_id)
                raise InvalidTokenError("Refresh token already used — all sessions revoked")

            raise TokenExpiredError("Refresh token has expired")

        user = await self.user_repo.get_by_id(str(token_record.user_id))
        if user is None or not user.is_active:
            raise InvalidTokenError("User not found or inactive")

        # ── Rotation ──────────────────────────────────────────────────────────
        # Revoke old token
        await self.token_repo.revoke_refresh_token(token_record.id)

        # Issue new tokens
        new_access_token = create_access_token(str(user.id))
        new_raw_refresh = generate_secure_token()
        new_refresh_hash = hash_token(new_raw_refresh)

        await self.token_repo.create_refresh_token(
            user_id=user.id,
            token_hash=new_refresh_hash,
            device_info=token_record.device_info,
            ip_address=str(token_record.ip_address) if token_record.ip_address else None,
            expires_at=datetime.now(timezone.utc) + timedelta(
                days=settings.jwt_refresh_token_expire_days
            ),
        )

        logger.info("tokens_refreshed", user_id=str(user.id))
        return TokenResponse(
            access_token=new_access_token,
            refresh_token=new_raw_refresh,
            token_type="bearer",
            expires_in=settings.jwt_access_token_expire_minutes * 60,
        )

    # ─── Forgot Password ──────────────────────────────────────────────────────

    async def forgot_password(self, request: ForgotPasswordRequest) -> MessageResponse:
        """
        Initiate the password reset flow.

        Security design:
          - Always returns success (even if email not registered)
          - This prevents email enumeration: an attacker can't learn whether
            an email is registered by comparing response differences

        Sends a password reset link via Celery email task.
        """
        # Intentional: don't reveal whether email is registered
        user = await self.user_repo.get_by_email(request.email)

        if user is not None and user.is_active:
            raw_token = generate_secure_token()
            token_hash = hash_token(raw_token)
            expires_at = datetime.now(timezone.utc) + timedelta(hours=1)  # Short window

            await self.token_repo.create_password_reset(
                user_id=user.id,
                token_hash=token_hash,
                expires_at=expires_at,
            )

            send_password_reset_email.delay(
                user_email=user.email,
                user_name=user.first_name,
                reset_token=raw_token,
            )

            logger.info("password_reset_requested", user_id=str(user.id))
        else:
            # Log for security monitoring but don't reveal to client
            logger.info("password_reset_unknown_email", email=request.email)

        return MessageResponse(
            message="If that email is registered, you will receive a reset link shortly."
        )

    # ─── Reset Password ───────────────────────────────────────────────────────

    async def reset_password(
        self, token: str, request: ResetPasswordRequest
    ) -> MessageResponse:
        """
        Set a new password using the token from the reset email.

        After a successful reset:
          - The token is marked as used (cannot be reused)
          - All existing refresh tokens are revoked (force re-login)
          - The user must log in again with the new password
        """
        token_hash = hash_token(token)
        token_record = await self.token_repo.get_password_reset_by_hash(token_hash)

        if token_record is None or not token_record.is_valid:
            raise InvalidTokenError("Password reset link is invalid or has expired")

        new_hash = hash_password(request.new_password)
        await self.user_repo.update_password(token_record.user_id, new_hash)

        # Mark token as used
        await self.token_repo.mark_password_reset_used(token_record.id)

        # Revoke all refresh tokens (security: password changed = re-login required)
        await self.token_repo.revoke_all_user_tokens(token_record.user_id)

        logger.info("password_reset_success", user_id=str(token_record.user_id))
        return MessageResponse(message="Password reset successfully. Please log in.")

    # ─── Email Verification ───────────────────────────────────────────────────

    async def verify_email(self, token: str) -> UserResponse:
        """
        Mark user as verified using the token from the verification email.

        After verification:
          - user.is_verified = True
          - Token is marked as used
          - Welcome email is sent
        """
        token_hash = hash_token(token)
        token_record = await self.token_repo.get_email_verification_by_hash(token_hash)

        if token_record is None or not token_record.is_valid:
            raise InvalidTokenError("Verification link is invalid or has expired")

        # Mark user as verified
        user = await self.user_repo.mark_verified(token_record.user_id)

        # Mark token as used
        await self.token_repo.mark_email_verification_used(token_record.id)

        # Send welcome email
        send_welcome_email.delay(
            user_email=user.email,
            user_name=user.first_name,
        )

        logger.info("email_verified", user_id=str(user.id))
        return UserResponse.from_user(user)
