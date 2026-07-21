"""
Pydantic schemas for authentication endpoints.

These schemas define the request/response contracts for:
  - User registration
  - Login
  - Token refresh
  - Password reset
  - Email verification
  - Current user profile

WHY separate schemas from models?
  SQLAlchemy models are DB representations. Pydantic schemas are API representations.
  They should not be the same class because:
  1. You never want to expose DB internals (hashed_password, internal IDs) in API responses
  2. Request schemas have validation rules that don't belong in the DB model
  3. Response schemas can flatten or restructure data for the client's convenience

Convention in this codebase:
  - Request schemas: <Action><Resource>Request (e.g., RegisterRequest, LoginRequest)
  - Response schemas: <Resource>Response (e.g., UserResponse, TokenResponse)
"""
from __future__ import annotations

import re
import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


# ─── Constants ─────────────────────────────────────────────────────────────────

# Password strength regex: min 8 chars, 1 uppercase, 1 lowercase, 1 digit, 1 special
_PASSWORD_PATTERN = re.compile(
    r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&_\-#])[A-Za-z\d@$!%*?&_\-#]{8,128}$"
)


# ─── Request Schemas ───────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    """
    New user registration payload.

    Password validation enforces complexity rules at the schema level.
    This means weak passwords are rejected before the service layer even runs.
    """
    email: EmailStr = Field(..., description="User's email address (used for login)")
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Password (min 8 chars, 1 uppercase, 1 lowercase, 1 digit, 1 special)",
    )
    first_name: str = Field(..., min_length=1, max_length=100, description="First name")
    last_name: str = Field(..., min_length=1, max_length=100, description="Last name")

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """Enforce password complexity rules."""
        if not _PASSWORD_PATTERN.match(v):
            raise ValueError(
                "Password must contain at least 8 characters, one uppercase letter, "
                "one lowercase letter, one digit, and one special character (@$!%*?&_-#)"
            )
        return v

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        """Normalize email to lowercase to prevent case-sensitive duplicates."""
        return v.lower().strip()

    @field_validator("first_name", "last_name")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        return v.strip()

    model_config = {"json_schema_extra": {"example": {
        "email": "jane.smith@company.com",
        "password": "SecurePass123!",
        "first_name": "Jane",
        "last_name": "Smith",
    }}}


class LoginRequest(BaseModel):
    """Login credentials."""
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)
    device_info: str | None = Field(
        None,
        max_length=200,
        description="Client identifier for session display (e.g., 'Chrome on macOS')",
    )

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.lower().strip()

    model_config = {"json_schema_extra": {"example": {
        "email": "jane.smith@company.com",
        "password": "SecurePass123!",
        "device_info": "Chrome on macOS",
    }}}


class RefreshRequest(BaseModel):
    """Refresh token exchange payload."""
    refresh_token: str = Field(..., min_length=10, description="Valid refresh token")


class LogoutRequest(BaseModel):
    """Logout payload — revokes the provided refresh token."""
    refresh_token: str = Field(..., min_length=10)


class ForgotPasswordRequest(BaseModel):
    """Request a password reset email."""
    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.lower().strip()


class ResetPasswordRequest(BaseModel):
    """
    Reset password using a token from the email link.

    Both new_password and confirm_password must match.
    """
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        if not _PASSWORD_PATTERN.match(v):
            raise ValueError(
                "Password must contain at least 8 characters, one uppercase letter, "
                "one lowercase letter, one digit, and one special character."
            )
        return v

    @model_validator(mode="after")
    def passwords_match(self) -> "ResetPasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("new_password and confirm_password do not match")
        return self


# ─── Response Schemas ──────────────────────────────────────────────────────────

class UserRoleResponse(BaseModel):
    """A role assigned to a user, with optional department scope."""
    name: str
    department_name: str | None = None
    department_id: uuid.UUID | None = None

    model_config = {"from_attributes": True}


class UserProfileResponse(BaseModel):
    """Extended user profile information."""
    phone: str | None = None
    avatar_url: str | None = None
    bio: str | None = None
    designation: str | None = None
    employee_id: str | None = None
    join_date: datetime | None = None

    model_config = {"from_attributes": True}


class UserResponse(BaseModel):
    """
    Public-facing user representation.

    Critically, this schema does NOT include:
      - hashed_password
      - failed_attempts
      - locked_until
      - Other security-sensitive fields
    """
    id: uuid.UUID
    email: str
    first_name: str
    last_name: str
    is_active: bool
    is_verified: bool
    profile: UserProfileResponse | None = None
    roles: list[UserRoleResponse] = Field(default_factory=list)
    created_at: datetime

    model_config = {"from_attributes": True}

    @classmethod
    def from_user(cls, user: object) -> "UserResponse":
        """
        Construct from a SQLAlchemy User model instance.
        
        Maps the user_roles relationship to the roles list.
        """
        roles = []
        if hasattr(user, "user_roles"):
            for ur in user.user_roles:
                if ur.role:
                    roles.append(UserRoleResponse(
                        name=ur.role.name,
                        department_name=ur.department.name if ur.department else None,
                        department_id=ur.department_id,
                    ))
        return cls(
            id=user.id,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            is_active=user.is_active,
            is_verified=user.is_verified,
            profile=UserProfileResponse.model_validate(user.profile) if user.profile else None,
            roles=roles,
            created_at=user.created_at,
        )


class TokenResponse(BaseModel):
    """
    Response returned on successful login or token refresh.

    Both access_token and refresh_token are included.
    The client must:
      1. Store the refresh_token securely (httpOnly cookie or secure storage)
      2. Use the access_token as a Bearer header on API requests
      3. When the access_token expires, call /auth/refresh to get new tokens
    """
    access_token: str = Field(..., description="JWT access token (short-lived, 15 min)")
    refresh_token: str = Field(..., description="Refresh token (7 days, single-use)")
    token_type: str = Field(default="bearer")
    expires_in: int = Field(..., description="Access token lifetime in seconds")
    user: UserResponse | None = None   # Included on login, not on refresh

    model_config = {"json_schema_extra": {"example": {
        "access_token": "eyJhbGciOiJIUzI1NiIs...",
        "refresh_token": "dGhpcyBpcyBhIHRlc3Q...",
        "token_type": "bearer",
        "expires_in": 900,
    }}}


class MessageResponse(BaseModel):
    """Generic success message response."""
    message: str

    model_config = {"json_schema_extra": {"example": {"message": "Operation successful"}}}
