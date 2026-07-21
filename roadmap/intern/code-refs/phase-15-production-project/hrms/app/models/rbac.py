"""
Role-Based Access Control (RBAC) models.

The RBAC system has three levels:
  1. Role: a named group of permissions (e.g., "manager")
  2. Permission: a resource + action pair (e.g., resource="leave_requests", action="approve")
  3. UserRole: assigns a role to a user, optionally scoped to a department

WHY resource + action pairs instead of flat permission names?
  Flat names like "CAN_APPROVE_LEAVE" are hard to reason about at scale.
  With resource + action pairs, you can answer questions like:
    - "What can users do with leave_requests?" → find all permissions where resource="leave_requests"
    - "What resources can this user access?" → get all distinct resources for the user's permissions
  The check becomes: `f"{resource}:{action}" in user_permissions`

WHY is department_id nullable in UserRole?
  NULL department_id = the role applies globally (company-wide).
  Non-null department_id = the role applies only within that department.
  
  Example: A user is "manager" in Engineering but "employee" everywhere else.
    INSERT INTO user_roles (user_id, role_id=manager_id, department_id=engineering_id)
    INSERT INTO user_roles (user_id, role_id=employee_id, department_id=NULL)
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.department import Department


class Role(Base):
    """
    A named set of permissions.

    System roles (is_system_role=True) cannot be deleted via the API.
    They are seeded during database initialization.

    Seeded roles:
      - super_admin: full system access
      - admin: administrative access, cannot manage super_admins
      - manager: department-level management
      - employee: standard access
    """
    __tablename__ = "roles"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    is_system_role: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # ── Relationships ─────────────────────────────────────────────────────────
    role_permissions: Mapped[list["RolePermission"]] = relationship(
        "RolePermission",
        back_populates="role",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    user_roles: Mapped[list["UserRole"]] = relationship(
        "UserRole", back_populates="role"
    )

    @property
    def permissions(self) -> list["Permission"]:
        """Convenience accessor for the permissions attached to this role."""
        return [rp.permission for rp in self.role_permissions if rp.permission]

    def __repr__(self) -> str:
        return f"<Role name={self.name}>"


class Permission(Base):
    """
    An atomic permission: the right to perform `action` on `resource`.

    Examples:
      resource="users",          action="create"
      resource="users",          action="delete"
      resource="leave_requests", action="approve"
      resource="reports",        action="generate"
      resource="system",         action="admin"

    All permissions are seeded at startup. The API does not allow
    creating new permissions (they are defined in code, not user-configurable).
    """
    __tablename__ = "permissions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    resource: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        UniqueConstraint("resource", "action", name="uq_permissions_resource_action"),
    )

    role_permissions: Mapped[list["RolePermission"]] = relationship(
        "RolePermission", back_populates="permission"
    )

    @property
    def key(self) -> str:
        """The permission key as used in permission checks: 'resource:action'."""
        return f"{self.resource}:{self.action}"

    def __repr__(self) -> str:
        return f"<Permission {self.resource}:{self.action}>"


class RolePermission(Base):
    """
    Association table: which permissions belong to which role.

    This is a pure join table — no additional fields, no timestamps.
    Cascade delete ensures permissions are removed when a role is deleted.
    """
    __tablename__ = "role_permissions"

    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("roles.id", ondelete="CASCADE"),
        primary_key=True,
    )
    permission_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("permissions.id", ondelete="CASCADE"),
        primary_key=True,
    )

    role: Mapped["Role"] = relationship("Role", back_populates="role_permissions")
    permission: Mapped["Permission"] = relationship(
        "Permission", back_populates="role_permissions", lazy="selectin"
    )


class UserRole(Base):
    """
    Assigns a role to a user, optionally scoped to a specific department.

    The UNIQUE constraint on (user_id, role_id, department_id) prevents
    the same role being granted twice to the same user in the same scope.

    department_id = NULL means global scope (company-wide role).
    department_id = <uuid> means department-scoped role.

    granted_by is NULL for roles assigned by the seed script or system processes.
    """
    __tablename__ = "user_roles"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("roles.id", ondelete="CASCADE"),
        nullable=False,
    )
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("departments.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    granted_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    granted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "user_id", "role_id", "department_id",
            name="uq_user_roles_user_role_department",
        ),
    )

    # ── Relationships ─────────────────────────────────────────────────────────
    user: Mapped["User"] = relationship(
        "User", back_populates="user_roles", foreign_keys=[user_id]
    )
    role: Mapped["Role"] = relationship(
        "Role", back_populates="user_roles", lazy="selectin"
    )
    department: Mapped["Department | None"] = relationship(
        "Department", foreign_keys=[department_id], lazy="selectin"
    )
    granter: Mapped["User | None"] = relationship(
        "User", foreign_keys=[granted_by]
    )

    def __repr__(self) -> str:
        scope = f"dept={self.department_id}" if self.department_id else "global"
        return f"<UserRole user={self.user_id} role={self.role_id} {scope}>"
