"""
code-refs/phase-04-fastapi/schemas/user.py

Pydantic schemas for the User resource.

Separation of concerns:
  - UserCreate     → what the client sends to create a user (POST /users)
  - UserUpdate     → what the client sends to update a user (PATCH /users/{id})
  - UserResponse   → what the API returns to the client (never exposes password)
  - UserListResponse → paginated list of users

All schemas use Pydantic v2 features:
  - Field() with validators (min_length, max_length, pattern, ge, le)
  - @field_validator for custom validation logic
  - @model_validator for cross-field validation
  - model_config with from_attributes=True for ORM compatibility
  - Annotated types and custom reusable types
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)

# ---------------------------------------------------------------------------
# Re-usable Annotated Types
# ---------------------------------------------------------------------------

# A non-empty, stripped string (removes leading/trailing whitespace)
NonEmptyStr = Annotated[str, Field(min_length=1)]

# A role string constrained to allowed values
# We use a Literal type in the field instead, but this shows the pattern
AllowedRole = Annotated[str, Field(pattern=r"^(admin|editor|viewer)$")]


# ---------------------------------------------------------------------------
# UserCreate — Request schema for POST /users
# ---------------------------------------------------------------------------


class UserCreate(BaseModel):
    """
    Schema for creating a new user.

    All required fields must be present. Optional fields have defaults.
    The `password` field is write-only — it is never included in responses.
    """

    name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Full name of the user",
        examples=["Alice Johnson"],
    )
    email: EmailStr = Field(
        ...,
        description="Unique email address. Used for login.",
        examples=["alice@example.com"],
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Password (min 8 characters). Will be hashed before storage.",
        examples=["SecurePass123!"],
    )
    role: AllowedRole = Field(
        default="viewer",
        description="User role: admin, editor, or viewer",
        examples=["viewer"],
    )

    @field_validator("name")
    @classmethod
    def name_must_not_be_blank(cls, value: str) -> str:
        """Strip whitespace and ensure name is not blank after stripping."""
        stripped = value.strip()
        if not stripped:
            raise ValueError("Name cannot be blank or whitespace-only")
        # Title-case the name for consistency: "alice johnson" → "Alice Johnson"
        return stripped.title()

    @field_validator("email")
    @classmethod
    def email_must_be_lowercase(cls, value: str) -> str:
        """Normalise email to lowercase for case-insensitive uniqueness checks."""
        return value.lower().strip()

    @field_validator("password")
    @classmethod
    def password_must_be_strong(cls, value: str) -> str:
        """
        Enforce password strength requirements.

        Requirements:
        - At least 8 characters (enforced by Field min_length)
        - At least one uppercase letter
        - At least one lowercase letter
        - At least one digit
        """
        errors = []

        if not re.search(r"[A-Z]", value):
            errors.append("at least one uppercase letter")
        if not re.search(r"[a-z]", value):
            errors.append("at least one lowercase letter")
        if not re.search(r"\d", value):
            errors.append("at least one number")

        if errors:
            requirements = ", ".join(errors)
            raise ValueError(f"Password must contain: {requirements}")

        return value

    @field_validator("role")
    @classmethod
    def role_must_be_valid(cls, value: str) -> str:
        """Normalise role to lowercase."""
        return value.lower()


# ---------------------------------------------------------------------------
# UserUpdate — Request schema for PATCH /users/{id}
# ---------------------------------------------------------------------------


class UserUpdate(BaseModel):
    """
    Schema for partially updating a user.

    ALL fields are optional — clients only send what they want to change.
    Use with model_dump(exclude_unset=True) to get only changed fields.

    Example:
        PATCH /users/42
        {"name": "Alice Updated"}

        model_dump(exclude_unset=True) → {"name": "Alice Updated"}
        (does NOT include email, role, active with None values)
    """

    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
        description="New display name",
        examples=["Alice Updated"],
    )
    email: EmailStr | None = Field(
        default=None,
        description="New email address. Must be unique.",
        examples=["alice.updated@example.com"],
    )
    role: AllowedRole | None = Field(
        default=None,
        description="New role. Admin-only field.",
        examples=["editor"],
    )
    active: bool | None = Field(
        default=None,
        description="Whether the account is active. Admin-only field.",
        examples=[True],
    )

    @field_validator("name")
    @classmethod
    def name_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is None:
            return value
        stripped = value.strip()
        if not stripped:
            raise ValueError("Name cannot be blank")
        return stripped.title()

    @field_validator("email")
    @classmethod
    def email_must_be_lowercase(cls, value: str | None) -> str | None:
        if value is None:
            return value
        return value.lower().strip()

    @model_validator(mode="after")
    def at_least_one_field_required(self) -> "UserUpdate":
        """
        Prevent empty PATCH requests.
        At least one field must be provided.
        """
        provided = {k for k, v in self.model_dump().items() if v is not None}
        if not provided:
            raise ValueError("At least one field must be provided for update")
        return self


# ---------------------------------------------------------------------------
# UserPasswordChange — For a dedicated password change endpoint
# ---------------------------------------------------------------------------


class UserPasswordChange(BaseModel):
    """Schema for changing a user's password."""

    current_password: str = Field(
        ...,
        min_length=1,
        description="The user's current password (for verification)",
    )
    new_password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="The new password (min 8 chars, must be strong)",
    )
    confirm_password: str = Field(
        ...,
        description="Must match new_password exactly",
    )

    @model_validator(mode="after")
    def passwords_must_match(self) -> "UserPasswordChange":
        """Verify new_password and confirm_password are identical."""
        if self.new_password != self.confirm_password:
            raise ValueError("new_password and confirm_password must match")
        return self

    @model_validator(mode="after")
    def new_must_differ_from_current(self) -> "UserPasswordChange":
        """Prevent setting a password to the same value."""
        if self.new_password == self.current_password:
            raise ValueError("New password must be different from the current password")
        return self

    @field_validator("new_password")
    @classmethod
    def password_must_be_strong(cls, value: str) -> str:
        errors = []
        if not re.search(r"[A-Z]", value):
            errors.append("at least one uppercase letter")
        if not re.search(r"[a-z]", value):
            errors.append("at least one lowercase letter")
        if not re.search(r"\d", value):
            errors.append("at least one number")
        if errors:
            raise ValueError(f"Password must contain: {', '.join(errors)}")
        return value


# ---------------------------------------------------------------------------
# UserResponse — Response schema (what the client sees)
# ---------------------------------------------------------------------------


class UserResponse(BaseModel):
    """
    Schema for the user object returned in API responses.

    Critically: no `password` or `password_hash` field.
    FastAPI's response_model automatically excludes any fields
    present in the DB record that aren't declared here.

    model_config with from_attributes=True enables:
        UserResponse.model_validate(sqlalchemy_user_orm_object)
    which automatically maps ORM column values to Pydantic fields.
    """

    model_config = ConfigDict(
        from_attributes=True,  # enable ORM mode (SQLAlchemy compatibility)
        populate_by_name=True,  # allow setting fields by both alias and name
        str_strip_whitespace=True,
        json_schema_extra={
            "example": {
                "id": 1,
                "name": "Alice Johnson",
                "email": "alice@example.com",
                "role": "admin",
                "active": True,
                "created_at": "2024-01-15T10:30:00Z",
                "updated_at": "2024-06-20T14:22:00Z",
            }
        },
    )

    id: int = Field(..., description="Unique user ID", examples=[1])
    name: str = Field(..., description="Display name", examples=["Alice Johnson"])
    email: str = Field(..., description="Email address", examples=["alice@example.com"])
    role: str = Field(..., description="User role", examples=["admin"])
    active: bool = Field(..., description="Whether the account is active", examples=[True])
    created_at: datetime = Field(..., description="When the account was created")
    updated_at: datetime = Field(..., description="When the account was last modified")


# ---------------------------------------------------------------------------
# UserListResponse — Paginated list response
# ---------------------------------------------------------------------------


class UserListResponse(BaseModel):
    """
    Schema for a paginated list of users.

    Used by GET /users endpoint.
    Provides metadata clients need for pagination UI.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "data": [
                    {
                        "id": 1,
                        "name": "Alice Johnson",
                        "email": "alice@example.com",
                        "role": "admin",
                        "active": True,
                        "created_at": "2024-01-15T10:30:00Z",
                        "updated_at": "2024-06-20T14:22:00Z",
                    }
                ],
                "total": 47,
                "skip": 0,
                "limit": 20,
            }
        }
    )

    data: list[UserResponse] = Field(
        ...,
        description="List of user objects for the current page",
    )
    total: int = Field(
        ...,
        ge=0,
        description="Total number of users matching the query (not just this page)",
        examples=[47],
    )
    skip: int = Field(
        ...,
        ge=0,
        description="Number of items skipped (offset)",
        examples=[0],
    )
    limit: int = Field(
        ...,
        ge=1,
        description="Maximum number of items per page",
        examples=[20],
    )

    @property
    def has_next(self) -> bool:
        """True if there are more items after this page."""
        return self.skip + self.limit < self.total

    @property
    def has_prev(self) -> bool:
        """True if there are items before this page."""
        return self.skip > 0

    @property
    def page_number(self) -> int:
        """Current 1-based page number."""
        if self.limit == 0:
            return 1
        return (self.skip // self.limit) + 1


# ---------------------------------------------------------------------------
# UserSummary — Lightweight schema for embedding in other responses
# ---------------------------------------------------------------------------


class UserSummary(BaseModel):
    """
    Minimal user info for embedding in other resource responses.

    Example: When returning an Order, include the buyer as a UserSummary
    rather than a full UserResponse to avoid over-fetching.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
