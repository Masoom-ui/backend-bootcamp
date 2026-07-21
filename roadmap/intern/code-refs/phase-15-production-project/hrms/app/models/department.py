"""
Department and team organizational structure models.

The organizational hierarchy:
  Company
  └── Department (e.g., Engineering)
      ├── Sub-Department (e.g., Backend)   ← self-referential FK
      │   └── Team (e.g., Platform)
      └── Team (e.g., Mobile)

Users can be members of multiple teams across different departments.
The team_lead_id and manager_id are denormalized references to User —
they're the authoritative source for "who manages this unit."

Design decision — ON DELETE behavior:
  parent_department_id SET NULL: orphaned sub-depts become top-level, not deleted
  manager_id SET NULL: dept exists without a manager (needs re-assignment)
  department_id CASCADE: deleting a dept deletes all its teams (intentional)
  team_lead_id SET NULL: team exists without a lead
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.rbac import UserRole


class Department(Base, TimestampMixin):
    """
    An organizational unit. Can have a parent department (hierarchical).

    The self-referential FK creates a tree structure:
      Engineering → Backend → Platform Team (not a Team model, a sub-dept)

    The `code` field is a short identifier used in reporting, like "ENG" or "HR".
    It must be unique across the company.
    """
    __tablename__ = "departments"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(20), nullable=False, unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # Self-referential: parent department. NULL = top-level department.
    parent_department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("departments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # The department manager. NULL = currently unmanned.
    manager_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # ── Relationships ─────────────────────────────────────────────────────────

    # Self-referential: access parent and children
    parent: Mapped["Department | None"] = relationship(
        "Department",
        remote_side="Department.id",    # This side is the "many" (child); remote is "one" (parent)
        back_populates="children",
        lazy="select",
    )
    children: Mapped[list["Department"]] = relationship(
        "Department",
        back_populates="parent",
        cascade="all",                  # Note: NOT delete-orphan (orphans become top-level)
        lazy="select",
    )

    manager: Mapped["User | None"] = relationship(
        "User", foreign_keys=[manager_id], lazy="selectin"
    )
    teams: Mapped[list["Team"]] = relationship(
        "Team",
        back_populates="department",
        cascade="all, delete-orphan",
        lazy="select",
    )
    user_roles: Mapped[list["UserRole"]] = relationship(
        "UserRole", foreign_keys="UserRole.department_id"
    )

    def __repr__(self) -> str:
        return f"<Department name={self.name} code={self.code}>"


class Team(Base, TimestampMixin):
    """
    A team within a department.

    Teams are the smallest organizational unit.
    Employees belong to teams; teams belong to departments.

    A team_lead is a user with the "manager" role scoped to this department,
    but the relationship is stored here for quick access without joining user_roles.
    """
    __tablename__ = "teams"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("departments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    team_lead_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # ── Relationships ─────────────────────────────────────────────────────────
    department: Mapped["Department"] = relationship(
        "Department", back_populates="teams", lazy="selectin"
    )
    team_lead: Mapped["User | None"] = relationship(
        "User", foreign_keys=[team_lead_id], lazy="selectin"
    )
    members: Mapped[list["TeamMember"]] = relationship(
        "TeamMember",
        back_populates="team",
        cascade="all, delete-orphan",
        lazy="select",
    )

    def __repr__(self) -> str:
        return f"<Team name={self.name} dept={self.department_id}>"


class TeamMember(Base):
    """
    Association between a user and a team.

    A user can be in multiple teams. joined_at tracks when they joined.
    There is no composite primary key here — we use a UUID pk so that
    the record can be referenced (e.g., in audit logs) by ID.
    """
    __tablename__ = "team_members"

    team_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("teams.id", ondelete="CASCADE"),
        primary_key=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # ── Relationships ─────────────────────────────────────────────────────────
    team: Mapped["Team"] = relationship("Team", back_populates="members")
    user: Mapped["User"] = relationship("User", lazy="selectin")

    def __repr__(self) -> str:
        return f"<TeamMember team={self.team_id} user={self.user_id}>"
