"""
User and authentication token models.

These models represent the core identity layer:
  - User: the authenticated entity
  - UserProfile: extended personal information (separate table for clean separation)
  - EmailVerification: token for verifying new registrations
  - PasswordReset: token for resetting forgotten passwords
  - RefreshToken: stored refresh tokens for JWT rotation

Design note on separating User and UserProfile:
  The User table contains only what is needed for auth and access control.
  UserProfile contains personal information that is rarely queried.
  This makes the User table lighter and auth queries faster.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import INET, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, SoftDeleteMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.rbac import UserRole
    from app.models.leave import LeaveBalance, LeaveRequest
    from app.models.attendance import AttendanceRecord


class User(Base, TimestampMixin, SoftDeleteMixin):
    """
    Core user identity and authentication model.

    Every person in the system has a User record. The email is used as
    the login identifier and must be globally unique.

    Security fields:
      - hashed_password: bcrypt hash, never the plain password
      - failed_attempts: count of consecutive login failures
      - locked_until: when locked, logins are rejected until this time
      - last_login_at / last_login_ip: used for anomaly detection and audit
    """
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # Security / brute-force protection
    failed_attempts: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_login_ip: Mapped[str | None] = mapped_column(INET, nullable=True)

    # ── Relationships ─────────────────────────────────────────────────────────
    profile: Mapped["UserProfile | None"] = relationship(
        "UserProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="selectin",       # Always load profile with user (1+1 query, not N+1)
    )
    email_verifications: Mapped[list["EmailVerification"]] = relationship(
        "EmailVerification", back_populates="user", cascade="all, delete-orphan"
    )
    password_resets: Mapped[list["PasswordReset"]] = relationship(
        "PasswordReset", back_populates="user", cascade="all, delete-orphan"
    )
    refresh_tokens: Mapped[list["RefreshToken"]] = relationship(
        "RefreshToken", back_populates="user", cascade="all, delete-orphan"
    )
    user_roles: Mapped[list["UserRole"]] = relationship(
        "UserRole", back_populates="user", cascade="all, delete-orphan"
    )

    # ── Computed properties ───────────────────────────────────────────────────

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    @property
    def is_locked(self) -> bool:
        """Check if the account is currently locked."""
        if self.locked_until is None:
            return False
        from datetime import timezone
        return datetime.now(timezone.utc) < self.locked_until

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email}>"


class UserProfile(Base, TimestampMixin):
    """
    Extended user information.

    One-to-one with User. Stores personal information that is not
    needed for auth decisions.

    Address is stored as JSONB because address structure varies by
    country and we rarely query individual address fields.
    """
    __tablename__ = "user_profiles"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    phone: Mapped[str | None] = mapped_column(String(20))
    avatar_url: Mapped[str | None] = mapped_column(Text)
    bio: Mapped[str | None] = mapped_column(Text)
    address: Mapped[dict | None] = mapped_column(JSONB)           # {street, city, state, country}
    date_of_birth: Mapped[datetime | None] = mapped_column(DateTime(timezone=False))
    employee_id: Mapped[str | None] = mapped_column(String(50), unique=True, index=True)
    designation: Mapped[str | None] = mapped_column(String(100))
    join_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=False))

    # ── Relationships ─────────────────────────────────────────────────────────
    user: Mapped["User"] = relationship("User", back_populates="profile")

    def __repr__(self) -> str:
        return f"<UserProfile user_id={self.user_id}>"


class EmailVerification(Base):
    """
    Email verification token.

    Sent to users after registration. The raw token goes in the email link.
    The DB stores only the SHA-256 hash — so a DB breach doesn't expose
    usable tokens.

    One user can have multiple outstanding tokens (e.g. if they click
    "resend" multiple times), but only the latest should be considered valid.
    """
    __tablename__ = "email_verifications"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="email_verifications")

    @property
    def is_valid(self) -> bool:
        """Token is valid if not used and not expired."""
        from datetime import timezone
        return self.used_at is None and datetime.now(timezone.utc) < self.expires_at


class PasswordReset(Base):
    """Password reset token. Same security design as EmailVerification."""
    __tablename__ = "password_resets"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="password_resets")

    @property
    def is_valid(self) -> bool:
        from datetime import timezone
        return self.used_at is None and datetime.now(timezone.utc) < self.expires_at


class RefreshToken(Base):
    """
    Stored refresh token for JWT rotation.

    WHY store refresh tokens in the DB?
      Unlike access tokens (stateless JWTs), refresh tokens need to be
      revocable. Storing them in the DB (as hashes) allows:
      - Single-use enforcement (revoke on use)
      - "Logout all devices" (revoke all tokens for a user)
      - Security: detect if a token is reused (possible theft indicator)

    device_info and ip_address are stored for the user's session list UI
    ("You're logged in from Chrome on macOS (New York, US)").
    """
    __tablename__ = "refresh_tokens"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    device_info: Mapped[str | None] = mapped_column(Text)
    ip_address: Mapped[str | None] = mapped_column(INET)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="refresh_tokens")

    @property
    def is_valid(self) -> bool:
        from datetime import timezone
        return self.revoked_at is None and datetime.now(timezone.utc) < self.expires_at

    def __repr__(self) -> str:
        return f"<RefreshToken user_id={self.user_id} revoked={self.revoked_at is not None}>"
