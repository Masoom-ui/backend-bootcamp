"""
SQLAlchemy User Model
=====================
Presentation Layer — SQLAlchemy ORM model for the users table.
This is the data model. It maps directly to the database schema.

Architecture note:
  This lives in models/ — the lowest conceptual layer in the code
  (above the DB itself). Only repositories should import from models/.
  Services work with Pydantic schemas; they never import SQLAlchemy models directly.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class UserORM(Base):
    """
    SQLAlchemy ORM model for the users table.

    Naming convention: 'UserORM' to distinguish the ORM model from the
    Pydantic schema (UserCreate, UserResponse) and domain entity (User).
    Some projects use just 'User' — be consistent within your project.
    """

    __tablename__ = "users"

    # ── Columns ───────────────────────────────────────────────────────────
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
        comment="User's email — also used as login identifier",
    )

    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="bcrypt hash — never store plaintext passwords",
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="False until email is verified",
    )

    is_superuser: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Platform-level admin flag",
    )

    first_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    last_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Audit timestamps — always include these on user-facing tables
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    last_login_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # ── Computed properties ────────────────────────────────────────────────
    @property
    def full_name(self) -> str:
        parts = [self.first_name, self.last_name]
        return " ".join(p for p in parts if p) or self.email

    # ── Relationships ──────────────────────────────────────────────────────
    # Uncomment when RBAC models are in scope:
    # user_roles: Mapped[list["UserRole"]] = relationship(
    #     "UserRole",
    #     back_populates="user",
    #     cascade="all, delete-orphan",
    # )

    def __repr__(self) -> str:
        return f"<UserORM id={self.id} email={self.email!r} active={self.is_active}>"
