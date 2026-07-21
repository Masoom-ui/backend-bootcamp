# 🟡 Intermediate — JWT Authentication with FastAPI

> **Target:** Build a complete, production-ready JWT authentication system.
> **Time estimate:** 8–12 hours
> **Prerequisites:** Phase 6 Easy, Phase 5 database setup, FastAPI dependency injection

---

## Table of Contents

1. [JWT Deep Dive](#1-jwt-deep-dive)
2. [Access Token vs Refresh Token](#2-access-token-vs-refresh-token)
3. [Environment Setup](#3-environment-setup)
4. [Pydantic Schemas](#4-pydantic-schemas)
5. [Password Utilities](#5-password-utilities)
6. [JWT Utilities](#6-jwt-utilities)
7. [Auth Endpoints](#7-auth-endpoints)
8. [Auth Dependencies](#8-auth-dependencies)
9. [Complete Login Flow Walkthrough](#9-complete-login-flow-walkthrough)
10. [Wiring It All Together](#10-wiring-it-all-together)

---

## 1. JWT Deep Dive

### Structure: Header.Payload.Signature

Take this JWT:
```
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1c2VyLXV1aWQtMTIzIiwicm9sZSI6ImFkbWluIiwiaWF0IjoxNzAwMDAwMDAwLCJleHAiOjE3MDAwMDA5MDB9.VDtm2yNKjjqFSTAFBuuSfxAWfW6KbifSS3a3NG80bkk
```

Split by dots:
```
Part 1 (Header):   eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9
Part 2 (Payload):  eyJzdWIiOiJ1c2VyLXV1aWQtMTIzIiwicm9sZSI6ImFkbWluIiwiaWF0IjoxNzAwMDAwMDAwLCJleHAiOjE3MDAwMDA5MDB9
Part 3 (Signature): VDtm2yNKjjqFSTAFBuuSfxAWfW6KbifSS3a3NG80bkk
```

### Decoding Manually

```python
import base64, json

# JWT parts use base64url (not standard base64)
def decode_part(part: str) -> dict:
    # Add padding if needed (base64url drops trailing '=')
    padded = part + "=" * (4 - len(part) % 4)
    decoded = base64.urlsafe_b64decode(padded)
    return json.loads(decoded)

header_encoded = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"
payload_encoded = "eyJzdWIiOiJ1c2VyLXV1aWQtMTIzIiwicm9sZSI6ImFkbWluIiwiaWF0IjoxNzAwMDAwMDAwLCJleHAiOjE3MDAwMDA5MDB9"

print(decode_part(header_encoded))
# → {"alg": "HS256", "typ": "JWT"}

print(decode_part(payload_encoded))
# → {"sub": "user-uuid-123", "role": "admin", "iat": 1700000000, "exp": 1700000900}
```

> **Security reminder:** Because the header and payload are only base64-encoded (not encrypted), ANYONE who has the token can read these values. Never put sensitive data (passwords, SSNs, credit cards) in the JWT payload.

### The Signature — How Tampering Is Prevented

```
signature = HMAC_SHA256(
    base64url(header) + "." + base64url(payload),
    SECRET_KEY
)
```

If an attacker changes even one character in the payload (e.g., `"role":"user"` → `"role":"admin"`), the signature won't match. The server rejects the token.

Without knowing the SECRET_KEY, it's computationally infeasible to forge a valid signature.

### Standard Claims (IANA-registered)

| Claim | Name | Purpose |
|-------|------|---------|
| `sub` | Subject | Who the token is about (user ID) |
| `iss` | Issuer | Who created the token ("hrms-api") |
| `aud` | Audience | Who the token is intended for ("hrms-frontend") |
| `exp` | Expiration | When the token expires (Unix timestamp) |
| `iat` | Issued At | When the token was created (Unix timestamp) |
| `nbf` | Not Before | Token not valid before this time |
| `jti` | JWT ID | Unique ID for this token (for blacklisting) |

### Custom Claims

```python
# You can add any custom claims your app needs
payload = {
    # Standard claims
    "sub": str(user.id),
    "iat": datetime.utcnow(),
    "exp": datetime.utcnow() + timedelta(minutes=15),
    "iss": "hrms-api",
    
    # Custom claims — useful for authorization without a DB lookup
    "role": "admin",
    "company_id": str(user.company_id),
    "department_id": str(user.department_id) if user.department_id else None,
    "email": user.email,  # Convenience — avoid extra DB query in some routes
}
```

---

## 2. Access Token vs Refresh Token

Two tokens with different purposes and lifetimes.

### The Problem with a Single Long-Lived Token

```
Option A: One token, long expiry (30 days)
  ✓ User stays logged in comfortably
  ✗ If token is stolen (XSS, logged network, etc.), attacker has access for 30 days
  ✗ No way to revoke without blacklisting (requires DB lookup on every request)
  
Option B: One token, short expiry (15 minutes)
  ✓ Stolen token is only useful for 15 minutes
  ✗ User must log in again every 15 minutes — terrible UX
```

### The Solution: Two-Token System

```
┌──────────────────────────────────────────────────────────────────┐
│                      TWO-TOKEN STRATEGY                            │
├──────────────────────────────────────────────────────────────────┤
│                                                                    │
│  ACCESS TOKEN                     REFRESH TOKEN                   │
│  ─────────────────────────        ─────────────────────────────  │
│  Short-lived: 15 minutes          Long-lived: 7 days             │
│  Stateless: no DB lookup          Stateful: stored in DB         │
│  Contains: user_id, role          Contains: just a unique ID     │
│  Used: every API request          Used: only to get new tokens   │
│  Sent: Authorization header       Sent: dedicated /auth/refresh  │
│                                                                    │
└──────────────────────────────────────────────────────────────────┘
```

### Token Rotation Strategy

```
1. User logs in → gets access_token (15min) + refresh_token (7 days)
2. User makes API calls with access_token for 14 minutes
3. At minute 14, access_token expires
4. Client detects 401 response → calls POST /auth/refresh with refresh_token
5. Server validates refresh_token against DB
6. Server issues new access_token (15min) + new refresh_token (7 days)
7. Server INVALIDATES the old refresh_token (rotation!)
8. Client uses new access_token for next 15 minutes
9. Process repeats until user logs out or is 7 days inactive
```

Why rotate refresh tokens? If a refresh token is stolen:
- Without rotation: attacker can keep getting new access tokens indefinitely
- With rotation: when the legitimate user next refreshes, they get a new token, the stolen old one becomes invalid

---

## 3. Environment Setup

### Installation

```bash
pip install python-jose[cryptography] passlib[bcrypt] python-multipart
```

### Environment Variables

```bash
# .env file — NEVER commit to git
JWT_SECRET_KEY=your-256-bit-secret-key-here-generate-with-secrets.token_hex(32)
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/hrms_dev
```

```python
# config.py
import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    DATABASE_URL: str

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
```

---

## 4. Pydantic Schemas

All request/response models for authentication.

```python
# schemas/auth.py
from pydantic import BaseModel, EmailStr, Field, field_validator
import re
from uuid import UUID
from datetime import datetime

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=100)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    company_id: UUID

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """Enforce password complexity requirements."""
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not re.search(r"\d", v):
            raise ValueError("Password must contain at least one digit")
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", v):
            raise ValueError("Password must contain at least one special character")
        return v

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # Access token lifetime in seconds

class AccessTokenResponse(BaseModel):
    """Response for token refresh — only returns new access token."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int

class RefreshRequest(BaseModel):
    refresh_token: str

class UserResponse(BaseModel):
    id: UUID
    email: str
    first_name: str
    last_name: str
    job_title: str | None
    is_active: bool
    is_verified: bool
    created_at: datetime

    model_config = {"from_attributes": True}  # Allow creating from ORM objects

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=100)

    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v

class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=100)
```

---

## 5. Password Utilities

```python
# auth/password.py
from passlib.context import CryptContext

# Configure passlib with bcrypt
# deprecated="auto" means if you later switch algorithms,
# old hashes are still verified but marked for re-hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(plain_password: str) -> str:
    """
    Hash a plain text password using bcrypt.
    
    Args:
        plain_password: The user's submitted password.
    
    Returns:
        Bcrypt hash string including salt and cost factor.
    
    Example:
        hash_password("MyPass@123") → "$2b$12$..."
    """
    return pwd_context.hash(plain_password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a submitted password against a stored bcrypt hash.
    
    This comparison is timing-attack safe — takes the same time
    regardless of whether the password is correct or not.
    
    Args:
        plain_password: The password submitted by the user.
        hashed_password: The bcrypt hash stored in the database.
    
    Returns:
        True if password matches, False otherwise.
    """
    return pwd_context.verify(plain_password, hashed_password)

def needs_rehash(hashed_password: str) -> bool:
    """
    Check if a stored hash needs to be updated to the current algorithm/cost.
    
    Use this after successful login to migrate old hashes.
    """
    return pwd_context.needs_update(hashed_password)
```

---

## 6. JWT Utilities

```python
# auth/jwt.py
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from jose import JWTError, jwt

from config import settings

# ── Token Creation ─────────────────────────────────────────────────────────

def create_access_token(
    user_id: UUID,
    role: str,
    company_id: UUID,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    """
    Create a short-lived JWT access token.
    
    Args:
        user_id: The authenticated user's UUID.
        role: The user's primary role name.
        company_id: The user's company UUID (for multi-tenant queries).
        extra_claims: Any additional claims to include in the payload.
    
    Returns:
        Encoded JWT string.
    """
    now = datetime.utcnow()
    expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    payload: dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "company_id": str(company_id),
        "iat": now,
        "exp": expire,
        "iss": "hrms-api",
        "type": "access",
    }

    if extra_claims:
        payload.update(extra_claims)

    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(user_id: UUID, jti: str) -> str:
    """
    Create a long-lived JWT refresh token.
    
    The jti (JWT ID) ties this token to the database record.
    On refresh, we look up the jti to validate and rotate the token.
    
    Args:
        user_id: The authenticated user's UUID.
        jti: Unique identifier for this token — must match a DB record.
    
    Returns:
        Encoded JWT string.
    """
    now = datetime.utcnow()
    expire = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    payload: dict[str, Any] = {
        "sub": str(user_id),
        "jti": jti,              # Unique ID — used to look up the DB record
        "iat": now,
        "exp": expire,
        "type": "refresh",       # Mark token type to prevent misuse
    }

    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


# ── Token Decoding ─────────────────────────────────────────────────────────

def decode_token(token: str) -> dict[str, Any]:
    """
    Decode and validate a JWT token.
    
    Raises:
        JWTError: If token is invalid, expired, or signature doesn't match.
    
    Returns:
        Decoded payload as a dict.
    """
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"verify_exp": True},  # Always verify expiry
        )
        return payload
    except JWTError as exc:
        raise JWTError(f"Token validation failed: {exc}") from exc


def decode_access_token(token: str) -> dict[str, Any]:
    """
    Decode an access token and verify it's actually an access token (not a refresh token).
    
    Prevents refresh tokens from being used as access tokens.
    """
    payload = decode_token(token)
    
    if payload.get("type") != "access":
        raise JWTError("Token is not an access token")
    
    return payload


def decode_refresh_token(token: str) -> dict[str, Any]:
    """
    Decode a refresh token and verify it's actually a refresh token.
    """
    payload = decode_token(token)
    
    if payload.get("type") != "refresh":
        raise JWTError("Token is not a refresh token")
    
    return payload
```

---

## 7. Auth Endpoints

### POST /auth/register

```python
# auth/router.py
import hashlib
import secrets
from datetime import datetime, timedelta
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from auth.jwt import create_access_token, create_refresh_token, decode_refresh_token
from auth.password import hash_password, verify_password
from config import settings
from database import get_db
from models import RefreshToken, User
from repository import UserRepository
from schemas.auth import (
    AccessTokenResponse,
    ForgotPasswordRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

# OAuth2PasswordBearer tells FastAPI where to find the token
# tokenUrl is used by the OpenAPI docs UI to show a login form
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    data: RegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Register a new user account.
    
    - Validates password strength (Pydantic validator)
    - Checks for duplicate email within the company
    - Hashes password with bcrypt
    - Creates user record
    """
    repo = UserRepository(db)

    # Check duplicate email within company
    existing = await repo.get_by_email(data.email, data.company_id)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    # Hash password — NEVER store plain text
    password_hash = hash_password(data.password)

    # Create user
    user = await repo.create(
        email=data.email.lower(),   # Normalize email to lowercase
        password_hash=password_hash,
        first_name=data.first_name.strip(),
        last_name=data.last_name.strip(),
        company_id=data.company_id,
        is_active=True,
        is_verified=False,  # Require email verification
    )

    # TODO: Send verification email (see Phase 6 Advanced)

    return user
```

### POST /auth/login

```python
@router.post("/login", response_model=TokenResponse)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """
    Authenticate user and return JWT token pair.
    
    Uses OAuth2PasswordRequestForm which accepts:
    - username (we treat as email)
    - password
    
    Always returns same error for wrong email OR wrong password —
    never reveal which one was wrong.
    """
    repo = UserRepository(db)

    # SECURITY: Same error message regardless of what failed.
    # Never tell attackers whether the email exists.
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid email or password.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # Find user (note: OAuth2PasswordRequestForm uses 'username' field)
    # In our system, username = email
    user = await repo.get_by_email(form_data.username.lower(), company_id=None)  # type: ignore
    # In a multi-tenant system, pass company_id; simplified here for demo

    if not user:
        raise credentials_error  # Don't reveal "email not found"

    if not user.is_active or user.is_deleted:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is disabled. Contact support.",
        )

    # Verify password
    if not verify_password(form_data.password, user.password_hash):
        raise credentials_error  # Don't reveal "wrong password"

    # Get primary role for the user
    primary_role = "user"
    if user.roles:
        primary_role = user.roles[0].name

    # Create access token
    access_token = create_access_token(
        user_id=user.id,
        role=primary_role,
        company_id=user.company_id,
    )

    # Create refresh token
    jti = str(uuid4())     # Unique ID for DB tracking
    refresh_token_str = create_refresh_token(user_id=user.id, jti=jti)

    # Store hashed refresh token in DB (NEVER store plain tokens!)
    token_hash = hashlib.sha256(refresh_token_str.encode()).hexdigest()
    db.add(RefreshToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        device_info=None,  # Could extract from User-Agent header
    ))

    # Update last login timestamp
    await repo.update_last_login(user.id)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token_str,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
```

### POST /auth/refresh

```python
@router.post("/refresh", response_model=AccessTokenResponse)
async def refresh_tokens(
    data: RefreshRequest,
    db: AsyncSession = Depends(get_db),
) -> AccessTokenResponse:
    """
    Exchange a valid refresh token for a new access token.
    
    Security: Implements token rotation — the old refresh token is
    immediately revoked after use, even if it hasn't expired.
    """
    invalid_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired refresh token.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # Decode and validate refresh token structure + expiry
    try:
        payload = decode_refresh_token(data.refresh_token)
    except JWTError:
        raise invalid_error

    user_id = payload.get("sub")
    if not user_id:
        raise invalid_error

    # Look up the token in the database by hash
    token_hash = hashlib.sha256(data.refresh_token.encode()).hexdigest()

    from sqlalchemy import select
    result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked_at.is_(None),
        )
    )
    stored_token = result.scalar_one_or_none()

    if not stored_token or not stored_token.is_valid:
        raise invalid_error

    # SECURITY: Revoke the used token immediately (rotation)
    stored_token.revoked_at = datetime.utcnow()
    await db.flush()

    # Load user for role information
    repo = UserRepository(db)
    user = await repo.get_by_id(UUID(user_id))
    if not user or not user.is_active:
        raise invalid_error

    primary_role = user.roles[0].name if user.roles else "user"

    # Issue new access token only (or also issue new refresh token for full rotation)
    new_access_token = create_access_token(
        user_id=user.id,
        role=primary_role,
        company_id=user.company_id,
    )

    return AccessTokenResponse(
        access_token=new_access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
```

### POST /auth/logout

```python
@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    data: RefreshRequest,
    db: AsyncSession = Depends(get_db),
) -> None:
    """
    Logout: revoke the refresh token.
    
    The access token will naturally expire. If immediate invalidation of
    the access token is needed, implement Redis blacklisting (see Advanced module).
    """
    # Compute hash to find the token in DB
    token_hash = hashlib.sha256(data.refresh_token.encode()).hexdigest()

    from sqlalchemy import select
    result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked_at.is_(None),
        )
    )
    stored_token = result.scalar_one_or_none()

    if stored_token:
        stored_token.revoked_at = datetime.utcnow()
        # No commit needed — get_db() handles that
```

### GET /auth/me

```python
@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: User = Depends(get_current_active_user),
) -> User:
    """
    Return the authenticated user's profile.
    
    The get_current_active_user dependency:
    1. Extracts Bearer token from Authorization header
    2. Decodes and validates the JWT
    3. Loads the user from the database
    """
    return current_user
```

---

## 8. Auth Dependencies

```python
# auth/dependencies.py
from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from auth.jwt import decode_access_token
from database import get_db
from models import User
from repository import UserRepository

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Core authentication dependency.
    
    Decodes JWT, validates it, and loads the user from the database.
    Use this dependency in any route that requires authentication.
    
    Usage:
        @router.get("/protected")
        async def protected_route(
            current_user: User = Depends(get_current_user)
        ):
            return {"user": current_user.email}
    
    Raises:
        HTTPException 401: Token invalid, expired, or user not found.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = decode_access_token(token)
        user_id: str | None = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    # Load user from database — ensures user still exists and is current
    repo = UserRepository(db)
    user = await repo.get_by_id(UUID(user_id))

    if user is None:
        raise credentials_exception

    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """
    Extends get_current_user by also checking the user is active.
    
    Use this for most protected routes.
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is disabled.",
        )
    if current_user.is_deleted:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account no longer exists.",
        )
    return current_user


async def require_verified_email(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> User:
    """
    Requires the user to have a verified email address.
    
    Use for sensitive operations: changing payment info, bulk exports, etc.
    """
    if not current_user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your email address before accessing this feature.",
        )
    return current_user


def require_role(required_role: str):
    """
    Factory function that creates a dependency requiring a specific role.
    
    Usage:
        @router.delete("/users/{id}")
        async def delete_user(
            current_user: User = Depends(require_role("admin"))
        ):
            ...
    """
    async def dependency(
        current_user: Annotated[User, Depends(get_current_active_user)],
    ) -> User:
        user_roles = {role.name for role in current_user.roles}
        if required_role not in user_roles and "admin" not in user_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"This action requires the '{required_role}' role.",
            )
        return current_user
    return dependency


def require_permission(resource: str, action: str):
    """
    Factory function that creates a dependency requiring a specific permission.
    
    Usage:
        @router.get("/reports/export")
        async def export_report(
            current_user: User = Depends(require_permission("reports", "export"))
        ):
            ...
    """
    async def dependency(
        current_user: Annotated[User, Depends(get_current_active_user)],
        db: AsyncSession = Depends(get_db),
    ) -> User:
        from repository import UserRepository
        
        # Load user with roles and permissions if not already loaded
        repo = UserRepository(db)
        user_with_perms = await repo.get_with_roles(current_user.id)
        
        if not user_with_perms:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
        
        # Check if any of the user's roles grant the required permission
        for role in user_with_perms.roles:
            for perm in role.permissions:
                if perm.resource == resource and perm.action == action:
                    return current_user
        
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"You don't have the '{resource}:{action}' permission.",
        )
    return dependency
```

---

## 9. Complete Login Flow Walkthrough

Let's trace exactly what happens when Alice logs in:

```
Step 1: Client sends request
──────────────────────────────────────────
POST /auth/login
Content-Type: application/x-www-form-urlencoded

username=alice@acme.com&password=MySecurePass@2024


Step 2: FastAPI routes to login handler
──────────────────────────────────────────
OAuth2PasswordRequestForm parses the form body:
  form_data.username = "alice@acme.com"
  form_data.password = "MySecurePass@2024"


Step 3: Database lookup
──────────────────────────────────────────
SELECT * FROM users 
WHERE email = 'alice@acme.com' 
  AND deleted_at IS NULL;

Result: User found with id="abc-123", password_hash="$2b$12$..."


Step 4: Account status check
──────────────────────────────────────────
user.is_active = True  → OK
user.is_deleted = False → OK


Step 5: Password verification
──────────────────────────────────────────
passlib.verify("MySecurePass@2024", "$2b$12$LQv...")
→ Internally bcrypt hashes "MySecurePass@2024" with the salt from "$2b$12$LQv..."
→ Compares to stored hash
→ Returns True ✓


Step 6: Token creation
──────────────────────────────────────────
Access token payload:
{
  "sub": "abc-123",          ← Alice's user ID
  "role": "hr_manager",
  "company_id": "company-xyz",
  "iat": 1700000000,         ← now
  "exp": 1700000900,         ← now + 15 minutes
  "type": "access"
}
→ jwt.encode(payload, SECRET_KEY, algorithm="HS256")
→ "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhYmMtMTIzIi..."

Refresh token: separate JWT + DB record created


Step 7: Update last_login
──────────────────────────────────────────
UPDATE users SET last_login_at = NOW() WHERE id = 'abc-123';


Step 8: Return response
──────────────────────────────────────────
HTTP 200 OK
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 900
}


Step 9: Client stores tokens and uses them
──────────────────────────────────────────
GET /api/employees
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...


Step 10: Server validates subsequent requests
──────────────────────────────────────────
OAuth2PasswordBearer extracts "eyJhbGciOiJIUzI..." from header
→ jwt.decode(token, SECRET_KEY)
→ payload.sub = "abc-123"
→ SELECT * FROM users WHERE id = 'abc-123'
→ Return User object
→ Route handler receives current_user = Alice
```

---

## 10. Wiring It All Together

### main.py

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from auth.router import router as auth_router
from database import init_db, close_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    await init_db()
    yield
    await close_db()


app = FastAPI(
    title="HRMS API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow your frontend origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth_router)


# Usage in other routers:
from fastapi import APIRouter, Depends
from auth.dependencies import get_current_active_user, require_permission
from models import User

employees_router = APIRouter(prefix="/employees", tags=["Employees"])

@employees_router.get("/")
async def list_employees(
    current_user: User = Depends(require_permission("employees", "read"))
):
    return {"user": current_user.email, "message": "Can see employees"}

@employees_router.delete("/{id}")
async def delete_employee(
    id: str,
    current_user: User = Depends(require_permission("employees", "delete"))
):
    return {"message": f"Employee {id} deleted by {current_user.email}"}
```
