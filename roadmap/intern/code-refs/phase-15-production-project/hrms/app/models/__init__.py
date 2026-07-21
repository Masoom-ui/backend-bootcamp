"""
SQLAlchemy models package.

Import all models here so that:
1. Alembic can discover them for autogenerate migrations
2. The application can import models cleanly: from app.models import User

WHY import all models in __init__.py?
  Alembic's env.py imports Base.metadata to know all tables. If a model
  is never imported, its table is invisible to Alembic, and the migration
  won't include it. This file ensures everything is loaded.
"""
from app.models.base import Base, SoftDeleteMixin, TimestampMixin
from app.models.user import EmailVerification, PasswordReset, RefreshToken, User, UserProfile
from app.models.rbac import Permission, Role, RolePermission, UserRole
from app.models.department import Department, Team, TeamMember
from app.models.leave import LeaveBalance, LeaveRequest, LeaveType
from app.models.attendance import AttendanceRecord
from app.models.project import Project, ProjectMember, Task
from app.models.document import Document
from app.models.notification import Notification
from app.models.audit import AuditLog

__all__ = [
    "Base",
    "TimestampMixin",
    "SoftDeleteMixin",
    # Users
    "User",
    "UserProfile",
    "EmailVerification",
    "PasswordReset",
    "RefreshToken",
    # RBAC
    "Role",
    "Permission",
    "RolePermission",
    "UserRole",
    # Organization
    "Department",
    "Team",
    "TeamMember",
    # Leave
    "LeaveType",
    "LeaveBalance",
    "LeaveRequest",
    # Attendance
    "AttendanceRecord",
    # Projects
    "Project",
    "ProjectMember",
    "Task",
    # Documents
    "Document",
    # Notifications
    "Notification",
    # Audit
    "AuditLog",
]
