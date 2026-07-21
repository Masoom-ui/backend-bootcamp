"""
RBAC SQLAlchemy Models
======================
Defines the five-table RBAC schema using SQLAlchemy 2.x mapped_column style.
Integrates with the User model from Phase 6 authentication.

Tables:
  - roles             : Named collections of permissions
  - permissions       : Atomic resource:action grants
  - user_roles        : Many-to-many: users ↔ roles (with metadata)
  - role_permissions  : Many-to-many: roles ↔ permissions
  - user_permissions  : Direct per-user permission grants (dynamic)
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

# Assumes a Base and User model exist from Phase 6
# from database import Base
# from models.user import User

# ---------------------------------------------------------------------------
# For standalone demonstration — include a minimal Base
# ---------------------------------------------------------------------------
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


# ---------------------------------------------------------------------------
# Association table: role_permissions (no extra columns needed)
# ---------------------------------------------------------------------------
from sqlalchemy import Table, Column

role_permissions_table = Table(
    "role_permissions",
    Base.metadata,
    Column(
        "role_id",
        Integer,
        ForeignKey("roles.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
    ),
    Column(
        "permission_id",
        Integer,
        ForeignKey("permissions.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
    ),
    Column(
        "assigned_at",
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    ),
)


# ---------------------------------------------------------------------------
# Role
# ---------------------------------------------------------------------------
class Role(Base):
    """
    A named set of permissions.

    Roles form an optional hierarchy via parent_role_id.
    When loading permissions, walk up the hierarchy using a recursive CTE.

    Example roles: 'super_admin', 'admin', 'manager', 'employee', 'viewer'
    """

    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # Self-referential FK for role hierarchy (nullable = no parent = root role)
    parent_role_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("roles.id", ondelete="SET NULL"),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # ── Relationships ──────────────────────────────────────────────────────
    permissions: Mapped[list["Permission"]] = relationship(
        "Permission",
        secondary=role_permissions_table,
        back_populates="roles",
        lazy="selectin",
    )

    parent: Mapped[Optional["Role"]] = relationship(
        "Role",
        remote_side="Role.id",
        foreign_keys=[parent_role_id],
        back_populates="children",
    )

    children: Mapped[list["Role"]] = relationship(
        "Role",
        foreign_keys=[parent_role_id],
        back_populates="parent",
    )

    user_role_assignments: Mapped[list["UserRole"]] = relationship(
        "UserRole",
        back_populates="role",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Role id={self.id} name={self.name!r}>"


# ---------------------------------------------------------------------------
# Permission
# ---------------------------------------------------------------------------
class Permission(Base):
    """
    An atomic authorization grant.

    Naming convention: '{resource}:{action}', e.g. 'users:delete', 'reports:export'.
    The resource and action columns store the components separately for querying.
    """

    __tablename__ = "permissions"
    __table_args__ = (
        UniqueConstraint("resource", "action", name="uq_permission_resource_action"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Full permission name — the canonical identifier used in code
    name: Mapped[str] = mapped_column(
        String(200),
        unique=True,
        nullable=False,
        index=True,
        comment="e.g. 'users:delete'",
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Decomposed fields for filtering / grouping queries
    resource: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        comment="e.g. 'users', 'reports'",
    )
    action: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="e.g. 'create', 'read', 'delete'",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # ── Relationships ──────────────────────────────────────────────────────
    roles: Mapped[list[Role]] = relationship(
        "Role",
        secondary=role_permissions_table,
        back_populates="permissions",
    )

    user_permission_grants: Mapped[list["UserPermission"]] = relationship(
        "UserPermission",
        back_populates="permission",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Permission id={self.id} name={self.name!r}>"


# ---------------------------------------------------------------------------
# UserRole  (user ↔ role junction with metadata)
# ---------------------------------------------------------------------------
class UserRole(Base):
    """
    Assigns a role to a user.

    Includes audit metadata (who granted the role, when, optional expiry).
    Using an explicit model (rather than a plain association table) allows
    storing expiry and assignment metadata.
    """

    __tablename__ = "user_roles"

    # Composite primary key
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
    )
    role_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("roles.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
    )

    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Who granted this role (NULL if seeded/system-assigned)
    assigned_by: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Optional expiry — supports temporary role grants
    expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        comment="NULL = never expires",
    )

    # ── Relationships ──────────────────────────────────────────────────────
    role: Mapped[Role] = relationship("Role", back_populates="user_role_assignments")

    def __repr__(self) -> str:
        return f"<UserRole user_id={self.user_id} role_id={self.role_id}>"


# ---------------------------------------------------------------------------
# UserPermission  (direct per-user permission grants)
# ---------------------------------------------------------------------------
class UserPermission(Base):
    """
    Grants a permission directly to a user, bypassing role assignment.

    Use cases:
    - Temporary elevated access (e.g., emergency admin access)
    - One-off exceptions (e.g., contractor needs a single extra permission)

    These combine with role-based permissions (union, not replacement).
    Audit fields (granted_by, reason) are mandatory for compliance.
    """

    __tablename__ = "user_permissions"

    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
    )
    permission_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("permissions.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
    )

    granted_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        comment="Who granted this direct permission",
    )

    granted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        comment="Direct grants should almost always have an expiry",
    )

    reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Why was this direct permission granted? (required for audit)",
    )

    # ── Relationships ──────────────────────────────────────────────────────
    permission: Mapped[Permission] = relationship(
        "Permission",
        back_populates="user_permission_grants",
    )

    def __repr__(self) -> str:
        return f"<UserPermission user_id={self.user_id} permission_id={self.permission_id}>"


# ---------------------------------------------------------------------------
# AuthorizationAuditLog
# ---------------------------------------------------------------------------
class AuthorizationAuditLog(Base):
    """
    Immutable audit trail of every authorization decision.

    Required for SOC 2, ISO 27001, and HIPAA compliance.
    Records should NEVER be updated or deleted.
    """

    __tablename__ = "authorization_audit_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    permission: Mapped[str] = mapped_column(String(200), nullable=False)

    # "ALLOW" or "DENY"
    decision: Mapped[str] = mapped_column(String(10), nullable=False, index=True)

    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # HTTP request context
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    request_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    request_method: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    def __repr__(self) -> str:
        return (
            f"<AuthorizationAuditLog id={self.id} "
            f"user_id={self.user_id} "
            f"permission={self.permission!r} "
            f"decision={self.decision!r}>"
        )
