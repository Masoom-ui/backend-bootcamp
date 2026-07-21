"""
Pydantic User Schemas
=====================
Defines the request and response shapes for the User API.

Architecture note:
  Schemas are the Presentation Layer's data contract. They define:
  - What the API accepts (request schemas: UserCreate, UserUpdate)
  - What the API returns (response schemas: UserResponse, UserListResponse)

  Schemas are NOT the same as ORM models:
  - ORM models (UserORM) map to database columns
  - Schemas (UserCreate) validate HTTP request/response data

  Services work with ORM models internally. Routers convert
  between schemas and ORM models at the boundary.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# ---------------------------------------------------------------------------
# Request Schemas (incoming data from the client)
# ---------------------------------------------------------------------------

class UserCreate(BaseModel):
    """Schema for POST /users — creating a new user."""

    email: EmailStr = Field(
        ...,
        description="User's email address. Must be unique.",
        examples=["alice@example.com"],
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Plain-text password. Will be hashed before storage.",
        examples=["SecureP@ssw0rd"],
    )
    first_name: Optional[str] = Field(
        default=None,
        max_length=100,
        description="User's first name.",
    )
    last_name: Optional[str] = Field(
        default=None,
        max_length=100,
        description="User's last name.",
    )

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        """Enforce basic password complexity rules."""
        if v.isalpha():
            raise ValueError("Password must contain at least one number or special character.")
        if v.isnumeric():
            raise ValueError("Password must contain at least one letter.")
        return v

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        """Store emails in lowercase to prevent duplicate registrations."""
        return v.lower().strip()


class UserUpdate(BaseModel):
    """Schema for PATCH /users/{id} — partial user update."""

    first_name: Optional[str] = Field(default=None, max_length=100)
    last_name: Optional[str] = Field(default=None, max_length=100)

    # Email changes require re-verification in a real system
    # Not exposed here to keep the example focused


class UserPasswordChange(BaseModel):
    """Schema for POST /users/me/change-password."""

    current_password: str = Field(..., min_length=8)
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        if "new_password" in info.data and v != info.data["new_password"]:
            raise ValueError("Passwords do not match.")
        return v


# ---------------------------------------------------------------------------
# Response Schemas (outgoing data returned to the client)
# ---------------------------------------------------------------------------

class UserResponse(BaseModel):
    """
    Schema returned for a single user.
    Notice: hashed_password is intentionally excluded.
    """

    model_config = ConfigDict(from_attributes=True)  # Allows ORM model → schema conversion

    id: int
    email: str
    first_name: Optional[str]
    last_name: Optional[str]
    is_active: bool
    is_superuser: bool
    created_at: datetime
    updated_at: datetime
    last_login_at: Optional[datetime]

    @property
    def full_name(self) -> str:
        parts = [self.first_name, self.last_name]
        return " ".join(p for p in parts if p) or self.email


class UserSummaryResponse(BaseModel):
    """
    Compact user representation for list endpoints.
    Returns only essential fields — avoids over-fetching.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    first_name: Optional[str]
    last_name: Optional[str]
    is_active: bool
    created_at: datetime


class UserListResponse(BaseModel):
    """Paginated list of users."""

    items: list[UserSummaryResponse]
    total: int
    page: int
    page_size: int
    total_pages: int

    @classmethod
    def from_query(
        cls,
        users: list,
        total: int,
        page: int,
        page_size: int,
    ) -> "UserListResponse":
        return cls(
            items=[UserSummaryResponse.model_validate(u) for u in users],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=(total + page_size - 1) // page_size,
        )


# ---------------------------------------------------------------------------
# Internal / service-layer schemas
# ---------------------------------------------------------------------------

class UserInDB(UserResponse):
    """
    Internal schema that includes the hashed password.
    Only used within the service/auth layer — NEVER returned via API.
    """
    hashed_password: str
