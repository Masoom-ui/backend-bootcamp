"""
Authentication Utilities
========================
Core utilities for JWT creation/verification, password hashing,
refresh token management, and Redis-based token blacklisting.

Usage:
    from auth_utils import (
        create_access_token,
        create_refresh_token,
        decode_access_token,
        hash_password,
        verify_password,
        TokenBlacklist,
    )
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from jose import JWTError, jwt
from passlib.context import CryptContext

# ──────────────────────────────────────────────────────────────────────────────
# CONFIGURATION
# ──────────────────────────────────────────────────────────────────────────────

import os

# Load from environment — NEVER hardcode secrets
JWT_SECRET_KEY: str = os.environ.get("JWT_SECRET_KEY", "")
if not JWT_SECRET_KEY:
    raise RuntimeError(
        "JWT_SECRET_KEY environment variable is not set.\n"
        "Generate one with: python -c \"import secrets; print(secrets.token_hex(32))\""
    )

JWT_ALGORITHM: str = os.environ.get("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", "15"))
REFRESH_TOKEN_EXPIRE_DAYS: int = int(os.environ.get("REFRESH_TOKEN_EXPIRE_DAYS", "7"))


# ──────────────────────────────────────────────────────────────────────────────
# PASSWORD UTILITIES
# ──────────────────────────────────────────────────────────────────────────────

# Configure passlib with bcrypt
# - bcrypt: strong password hashing, intentionally slow
# - deprecated="auto": automatically handles scheme upgrades
_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain_password: str) -> str:
    """
    Hash a plain text password with bcrypt.

    Uses cost factor 12 (bcrypt default via passlib) which takes ~400ms.
    This is intentionally slow — it makes bulk cracking infeasible.

    Args:
        plain_password: The user's raw password.

    Returns:
        Bcrypt hash string in format: $2b$12$<salt><hash>

    Example:
        hashed = hash_password("MyPass@123")
        # → "$2b$12$LQv3c1yqBWVHxkd0LHAkCO..."

    ⚠️  Security: Never store plain_password anywhere. Not in logs, not in DB.
    """
    return _pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a submitted password against a stored bcrypt hash.

    This comparison is TIMING-ATTACK SAFE — takes the same time whether
    the password is correct or not. Do not implement this manually!

    Args:
        plain_password: Password submitted by the user at login.
        hashed_password: Bcrypt hash stored in the database.

    Returns:
        True if the password matches, False otherwise.

    Example:
        is_correct = verify_password("MyPass@123", "$2b$12$...")
        # → True (if that was the original password)
    """
    return _pwd_context.verify(plain_password, hashed_password)


def needs_rehash(hashed_password: str) -> bool:
    """
    Check if a stored hash uses outdated settings and should be rehashed.

    Call this after a successful login. If True, rehash the password with
    the current settings and save it.

    Args:
        hashed_password: Hash retrieved from the database.

    Returns:
        True if the hash should be updated (different algorithm or cost factor).
    """
    return _pwd_context.needs_update(hashed_password)


def generate_secure_token(byte_length: int = 32) -> str:
    """
    Generate a cryptographically secure random token.

    Used for password reset tokens, email verification tokens, etc.
    NOT for JWTs — use create_access_token/create_refresh_token instead.

    Args:
        byte_length: Number of random bytes to generate (default: 32 = 256 bits).

    Returns:
        URL-safe base64-encoded random token.

    Example:
        token = generate_secure_token()
        # → "3d8f7a2b9c1e4f6d..." (43 chars, 256 bits of entropy)
    """
    return secrets.token_urlsafe(byte_length)


def hash_token(raw_token: str) -> str:
    """
    Hash a raw token for safe storage in the database.

    We store the HASH of sensitive tokens (password reset, refresh tokens),
    not the raw value. This way, even a DB breach doesn't expose the tokens.

    Args:
        raw_token: The raw token string (what you send to the user).

    Returns:
        SHA-256 hex digest of the token.
    """
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def constant_time_compare(val1: str, val2: str) -> bool:
    """
    Compare two strings in constant time to prevent timing attacks.

    Regular string comparison (==) short-circuits on the first mismatch,
    leaking information about which bytes match. Use this for any security
    comparison.

    Args:
        val1: First string.
        val2: Second string.

    Returns:
        True if strings are identical.
    """
    return hmac.compare_digest(val1.encode("utf-8"), val2.encode("utf-8"))


# ──────────────────────────────────────────────────────────────────────────────
# JWT UTILITIES
# ──────────────────────────────────────────────────────────────────────────────


def create_access_token(
    user_id: UUID,
    role: str,
    company_id: UUID,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    """
    Create a short-lived JWT access token.

    The access token is stateless — the server does NOT need to look it up
    in a database on every request. Verification is done by checking the
    cryptographic signature.

    Claims included:
        sub         — User's UUID (subject)
        role        — User's primary role name
        company_id  — User's company UUID (for multi-tenant queries)
        iat         — Issued at timestamp
        exp         — Expiration timestamp
        type        — "access" (to distinguish from refresh tokens)

    Args:
        user_id: The authenticated user's UUID.
        role: The user's primary role (e.g., "admin", "hr_manager").
        company_id: The user's company UUID.
        extra_claims: Optional additional claims to include.

    Returns:
        Signed JWT string.

    ⚠️  Security: Never put passwords, credit cards, or SSNs in the payload.
                  The payload is base64-encoded, NOT encrypted.
    """
    now = datetime.utcnow()
    expire = now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    payload: dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "company_id": str(company_id),
        "iat": now,
        "exp": expire,
        "iss": "hrms-api",
        "type": "access",
        "jti": secrets.token_hex(16),  # Unique token ID for blacklisting
    }

    if extra_claims:
        # Prevent overwriting critical claims
        reserved = {"sub", "iat", "exp", "iss", "type", "jti"}
        safe_extras = {k: v for k, v in extra_claims.items() if k not in reserved}
        payload.update(safe_extras)

    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def create_refresh_token(user_id: UUID, jti: str) -> str:
    """
    Create a long-lived JWT refresh token.

    Unlike access tokens, refresh tokens are tracked in the database.
    The jti (JWT ID) links the JWT to its database record.

    The refresh token contains minimal claims — its only purpose is to
    identify the DB record so we can issue a new access token.

    Args:
        user_id: The authenticated user's UUID.
        jti: Unique identifier — must match the id of the RefreshToken DB record.

    Returns:
        Signed JWT string.

    ⚠️  Security: Store the SHA-256 hash of this token in the database,
                  not the token itself.
    """
    now = datetime.utcnow()
    expire = now + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)

    payload: dict[str, Any] = {
        "sub": str(user_id),
        "jti": jti,
        "iat": now,
        "exp": expire,
        "type": "refresh",  # CRITICAL: distinguish from access tokens
    }

    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> dict[str, Any]:
    """
    Decode and validate a JWT.

    Verifies:
    - Signature (was it signed with our secret key?)
    - Expiration (has exp passed?)
    - Algorithm (is it HS256, not "none"?)

    Args:
        token: Raw JWT string.

    Returns:
        Decoded payload as a dict.

    Raises:
        JWTError: If the token is invalid, expired, or tampered with.

    ⚠️  Security: Always specify the exact algorithm. Accepting "none" or
                  multiple algorithms can enable algorithm confusion attacks.
    """
    payload = jwt.decode(
        token,
        JWT_SECRET_KEY,
        algorithms=[JWT_ALGORITHM],  # ONLY accept this exact algorithm
        options={
            "verify_exp": True,       # Always verify expiration
            "verify_iat": True,       # Verify issued-at
            "verify_signature": True, # Never disable signature verification!
        },
    )
    return payload


def decode_access_token(token: str) -> dict[str, Any]:
    """
    Decode an access token and verify it is an access token (not a refresh token).

    This prevents refresh tokens from being used in place of access tokens.

    Args:
        token: Raw JWT string.

    Returns:
        Decoded payload.

    Raises:
        JWTError: If token is invalid, expired, or wrong type.
    """
    payload = decode_token(token)

    if payload.get("type") != "access":
        raise JWTError("Token is not an access token. Provide a valid access token.")

    return payload


def decode_refresh_token(token: str) -> dict[str, Any]:
    """
    Decode a refresh token and verify it is a refresh token.

    Args:
        token: Raw JWT string.

    Returns:
        Decoded payload.

    Raises:
        JWTError: If token is invalid, expired, or wrong type.
    """
    payload = decode_token(token)

    if payload.get("type") != "refresh":
        raise JWTError("Token is not a refresh token. Provide a valid refresh token.")

    return payload


# ──────────────────────────────────────────────────────────────────────────────
# REDIS TOKEN BLACKLIST
# ──────────────────────────────────────────────────────────────────────────────


class TokenBlacklist:
    """
    Redis-backed token blacklist for immediate token revocation.

    When a token is revoked (user logout, security incident, password change),
    its JTI is stored in Redis until the token would naturally expire.

    On every authenticated request, check if the JTI is blacklisted.

    Usage:
        blacklist = TokenBlacklist(redis_url="redis://localhost:6379")

        # Revoke on logout
        await blacklist.revoke(jti, expires_at)

        # Check on each request
        if await blacklist.is_blacklisted(jti):
            raise HTTPException(401, "Token has been revoked")
    """

    def __init__(self, redis_url: str = "redis://localhost:6379") -> None:
        try:
            import redis.asyncio as aioredis
            self._redis = aioredis.from_url(
                redis_url,
                encoding="utf-8",
                decode_responses=True,
            )
        except ImportError as exc:
            raise ImportError(
                "redis package is required for token blacklisting.\n"
                "Install it: pip install redis"
            ) from exc

    async def revoke(self, jti: str, expires_at: datetime) -> None:
        """
        Blacklist a token by its JTI.

        The Redis key expires automatically when the token would naturally
        expire — no cleanup required.

        Args:
            jti: The JWT ID claim from the token payload.
            expires_at: When the token expires (from the exp claim).
        """
        remaining = int((expires_at - datetime.utcnow()).total_seconds())
        if remaining > 0:
            await self._redis.setex(
                f"revoked_jti:{jti}",
                remaining,
                "1",
            )

    async def is_blacklisted(self, jti: str) -> bool:
        """
        Check whether a token's JTI has been blacklisted.

        Args:
            jti: The JWT ID claim from the token payload.

        Returns:
            True if the token is revoked, False if it's valid.
        """
        result = await self._redis.exists(f"revoked_jti:{jti}")
        return bool(result)

    async def revoke_all_for_user(self, user_id: str) -> None:
        """
        Record that all tokens issued before now for a user are invalid.

        Used after password changes — all existing sessions are terminated.

        Args:
            user_id: The user's UUID as a string.
        """
        await self._redis.set(
            f"user_tokens_invalidated_at:{user_id}",
            datetime.utcnow().isoformat(),
            ex=REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,  # Keep for max token lifetime
        )

    async def was_issued_before_invalidation(
        self,
        user_id: str,
        token_issued_at: datetime,
    ) -> bool:
        """
        Check if a token was issued before the user's tokens were mass-invalidated.

        Returns:
            True if the token is STILL VALID (issued after invalidation),
            False if the token is invalid (issued before invalidation).
        """
        invalidated_at_str = await self._redis.get(
            f"user_tokens_invalidated_at:{user_id}"
        )
        if not invalidated_at_str:
            return True  # No mass invalidation recorded — token is valid

        invalidated_at = datetime.fromisoformat(invalidated_at_str)
        return token_issued_at > invalidated_at


# Module-level singleton — create once, reuse across requests
_token_blacklist: TokenBlacklist | None = None


def get_token_blacklist() -> TokenBlacklist:
    """
    Get or create the module-level TokenBlacklist singleton.

    Returns:
        TokenBlacklist instance connected to Redis.
    """
    global _token_blacklist
    if _token_blacklist is None:
        redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379")
        _token_blacklist = TokenBlacklist(redis_url)
    return _token_blacklist
