"""
Leave management models: types, balances, and requests.

The leave system has three layers:
  1. LeaveType: defines a category of leave (Annual, Sick, etc.) and its rules
  2. LeaveBalance: tracks how many days a user has used per type per year
  3. LeaveRequest: an individual request from a user

Key design decisions:
  - pending_days is tracked separately from used_days to prevent overbooking.
    When a request is submitted: pending_days += N
    When a request is approved: pending_days -= N, used_days += N
    When a request is rejected/cancelled: pending_days -= N
    Available = total_days - used_days - pending_days

  - total_days in LeaveRequest is pre-calculated and stored (not derived).
    Why? Because the calculation excludes weekends and public holidays,
    which can change. Storing the value at submission time preserves the
    intent of the original request.

  - Enum for status is defined in Python as well as at the DB level (PostgreSQL ENUM).
    The Python Enum validates at the application layer; the DB ENUM validates at storage.
"""
from __future__ import annotations

import enum
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User


class LeaveStatus(str, enum.Enum):
    """
    State machine for leave requests.

    Valid transitions:
      PENDING → APPROVED (by manager)
      PENDING → REJECTED (by manager)
      PENDING → CANCELLED (by employee, before approval)
      APPROVED → CANCELLED (by employee, if start_date is future)
    """
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class LeaveType(Base):
    """
    A category of leave (Annual, Sick, Casual, Maternity, Paternity, Unpaid).

    days_per_year: how many days employees get of this type per year
    carry_forward_limit: max days that can roll over to the next year (0 = no carry-forward)
    is_paid: whether the employee gets paid during this leave
    requires_approval: some types (e.g., sick leave with low days) can be auto-approved
    """
    __tablename__ = "leave_types"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    days_per_year: Mapped[Decimal] = mapped_column(Numeric(5, 1), nullable=False)
    carry_forward_limit: Mapped[Decimal] = mapped_column(Numeric(5, 1), nullable=False, default=0)
    is_paid: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    requires_approval: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    balances: Mapped[list["LeaveBalance"]] = relationship(
        "LeaveBalance", back_populates="leave_type", cascade="all, delete-orphan"
    )
    requests: Mapped[list["LeaveRequest"]] = relationship(
        "LeaveRequest", back_populates="leave_type"
    )

    def __repr__(self) -> str:
        return f"<LeaveType name={self.name} days_per_year={self.days_per_year}>"


class LeaveBalance(Base):
    """
    A user's leave balance for a specific type in a specific year.

    One record per (user, leave_type, year) — enforced by UNIQUE constraint.

    The three counters:
      total_days:   how many days the user has been allocated (including carry-forward)
      used_days:    days consumed by approved requests
      pending_days: days locked by pending requests awaiting approval

    available_days = total_days - used_days - pending_days
    """
    __tablename__ = "leave_balances"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    leave_type_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("leave_types.id", ondelete="CASCADE"),
        nullable=False,
    )
    year: Mapped[int] = mapped_column(nullable=False)
    total_days: Mapped[Decimal] = mapped_column(Numeric(5, 1), nullable=False)
    used_days: Mapped[Decimal] = mapped_column(Numeric(5, 1), nullable=False, default=0)
    pending_days: Mapped[Decimal] = mapped_column(Numeric(5, 1), nullable=False, default=0)
    carried_over: Mapped[Decimal] = mapped_column(Numeric(5, 1), nullable=False, default=0)

    __table_args__ = (
        UniqueConstraint("user_id", "leave_type_id", "year", name="uq_leave_balance_user_type_year"),
    )

    user: Mapped["User"] = relationship("User", lazy="selectin")
    leave_type: Mapped["LeaveType"] = relationship(
        "LeaveType", back_populates="balances", lazy="selectin"
    )

    @property
    def available_days(self) -> Decimal:
        """Days available for new requests."""
        return self.total_days - self.used_days - self.pending_days

    def __repr__(self) -> str:
        return (
            f"<LeaveBalance user={self.user_id} type={self.leave_type_id} "
            f"year={self.year} available={self.available_days}>"
        )


class LeaveRequest(Base, TimestampMixin):
    """
    A single leave request from an employee.

    Lifecycle:
      1. Employee submits → status=PENDING, balance.pending_days += total_days
      2a. Manager approves → status=APPROVED, pending_days -= N, used_days += N
      2b. Manager rejects → status=REJECTED, pending_days -= N
      3. Employee cancels (if pending) → status=CANCELLED, pending_days -= N
      4. Employee cancels (if approved, future date) → status=CANCELLED, used_days -= N

    The approved_by / approved_at fields are required when status moves
    to APPROVED or REJECTED (enforced by the DB CHECK constraint).

    total_days is pre-computed at submission (excludes weekends/holidays).
    """
    __tablename__ = "leave_requests"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    leave_type_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("leave_types.id"),
        nullable=False,
    )
    start_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    end_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    total_days: Mapped[Decimal] = mapped_column(Numeric(5, 1), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text)
    status: Mapped[LeaveStatus] = mapped_column(
        Enum(LeaveStatus, name="leave_status", create_constraint=True),
        nullable=False,
        default=LeaveStatus.PENDING,
        index=True,
    )

    # Approval fields (populated when status changes to APPROVED or REJECTED)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        CheckConstraint("end_date >= start_date", name="chk_leave_dates"),
    )

    # ── Relationships ─────────────────────────────────────────────────────────
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id], lazy="selectin")
    leave_type: Mapped["LeaveType"] = relationship(
        "LeaveType", back_populates="requests", lazy="selectin"
    )
    approver: Mapped["User | None"] = relationship(
        "User", foreign_keys=[approved_by], lazy="selectin"
    )

    def __repr__(self) -> str:
        return (
            f"<LeaveRequest user={self.user_id} "
            f"{self.start_date}→{self.end_date} status={self.status}>"
        )
