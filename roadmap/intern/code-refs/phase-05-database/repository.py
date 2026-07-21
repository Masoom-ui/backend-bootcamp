"""
Repository Pattern — Data Access Layer
=======================================
Abstracts all database queries behind typed repository classes.
Routes and services should NEVER write raw SQLAlchemy queries — use these instead.

Pattern:
    1. BaseRepository[T] — generic CRUD operations
    2. Specific repositories — add domain-specific query methods

Usage:
    from repository import UserRepository

    async def my_handler(db: AsyncSession = Depends(get_db)):
        repo = UserRepository(db)
        user = await repo.get_by_email("alice@example.com")
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Generic, Optional, TypeVar

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase, selectinload, joinedload

# Import models — adjust path if your project structure differs
from models import Department, Permission, Role, User, role_permissions, user_roles

# Type variable representing any SQLAlchemy model
T = TypeVar("T")


# ──────────────────────────────────────────────────────────────────────────────
# BASE REPOSITORY
# ──────────────────────────────────────────────────────────────────────────────


class BaseRepository(Generic[T]):
    """
    Generic repository providing standard CRUD operations for any model.

    Type-safe: all methods return T (the specific model class).

    Example:
        class PostRepository(BaseRepository[Post]):
            def __init__(self, session: AsyncSession) -> None:
                super().__init__(Post, session)
    """

    def __init__(self, model: type[T], session: AsyncSession) -> None:
        self.model = model
        self.session = session

    async def get_by_id(self, id: uuid.UUID) -> Optional[T]:
        """Fetch a single record by its UUID primary key."""
        result = await self.session.execute(
            select(self.model).where(self.model.id == id)  # type: ignore[attr-defined]
        )
        return result.scalar_one_or_none()

    async def get_by_id_or_404(self, id: uuid.UUID) -> T:
        """
        Fetch a single record by UUID, raising HTTPException 404 if not found.

        Requires fastapi to be installed.
        """
        from fastapi import HTTPException

        obj = await self.get_by_id(id)
        if obj is None:
            raise HTTPException(
                status_code=404,
                detail=f"{self.model.__name__} with id={id} not found.",
            )
        return obj

    async def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
    ) -> list[T]:
        """Fetch multiple records with optional pagination."""
        result = await self.session.execute(
            select(self.model).offset(skip).limit(limit)  # type: ignore[arg-type]
        )
        return list(result.scalars().all())

    async def count(self) -> int:
        """Return total number of records in the table."""
        result = await self.session.execute(
            select(func.count()).select_from(self.model)  # type: ignore[arg-type]
        )
        return result.scalar_one()

    async def create(self, **kwargs: Any) -> T:
        """
        Create a new record and flush to the database.

        Note: The session is NOT committed here — that happens in get_db().
        This allows multiple creates to be part of the same transaction.
        """
        obj = self.model(**kwargs)  # type: ignore[call-arg]
        self.session.add(obj)
        await self.session.flush()          # Send INSERT to DB, get auto-generated id
        await self.session.refresh(obj)     # Reload to get server defaults (e.g. created_at)
        return obj

    async def update(self, obj: T, **kwargs: Any) -> T:
        """Update fields on an existing model instance."""
        for key, value in kwargs.items():
            setattr(obj, key, value)
        await self.session.flush()
        await self.session.refresh(obj)
        return obj

    async def delete(self, obj: T) -> None:
        """Hard-delete: permanently removes the record from the database."""
        await self.session.delete(obj)
        await self.session.flush()

    async def exists(self, id: uuid.UUID) -> bool:
        """Check if a record with the given id exists."""
        result = await self.session.execute(
            select(func.count())
            .select_from(self.model)  # type: ignore[arg-type]
            .where(self.model.id == id)  # type: ignore[attr-defined]
        )
        return result.scalar_one() > 0


# ──────────────────────────────────────────────────────────────────────────────
# SOFT-DELETE REPOSITORY
# ──────────────────────────────────────────────────────────────────────────────


class SoftDeleteRepository(BaseRepository[T]):
    """
    Repository for models that use soft deletes (deleted_at column).

    Overrides get_all() to exclude soft-deleted records by default.
    """

    async def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
        include_deleted: bool = False,
    ) -> list[T]:
        """Fetch records, excluding soft-deleted ones unless explicitly requested."""
        query = select(self.model).offset(skip).limit(limit)  # type: ignore[arg-type]
        if not include_deleted:
            query = query.where(
                self.model.deleted_at.is_(None)  # type: ignore[attr-defined]
            )
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def delete(self, obj: T) -> None:
        """Soft-delete: sets deleted_at instead of removing the record."""
        obj.deleted_at = datetime.utcnow()  # type: ignore[attr-defined]
        await self.session.flush()

    async def restore(self, obj: T) -> T:
        """Restore a soft-deleted record."""
        obj.deleted_at = None  # type: ignore[attr-defined]
        await self.session.flush()
        await self.session.refresh(obj)
        return obj

    async def hard_delete(self, obj: T) -> None:
        """Permanently delete (even if soft-delete is available)."""
        await self.session.delete(obj)
        await self.session.flush()

    async def get_deleted(self, skip: int = 0, limit: int = 100) -> list[T]:
        """Fetch only soft-deleted records."""
        result = await self.session.execute(
            select(self.model)  # type: ignore[arg-type]
            .where(self.model.deleted_at.isnot(None))  # type: ignore[attr-defined]
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())


# ──────────────────────────────────────────────────────────────────────────────
# USER REPOSITORY
# ──────────────────────────────────────────────────────────────────────────────


class UserRepository(SoftDeleteRepository[User]):
    """
    Data access for User records.

    Inherits soft-delete behavior: delete() sets deleted_at, not removes row.
    """

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(User, session)

    # ── Lookups ────────────────────────────────────────────────────────────────

    async def get_by_email(self, email: str, company_id: uuid.UUID) -> Optional[User]:
        """Find an active user by email within a specific company."""
        result = await self.session.execute(
            select(User).where(
                User.email == email,
                User.company_id == company_id,
                User.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def get_by_employee_id(
        self, employee_id: str, company_id: uuid.UUID
    ) -> Optional[User]:
        """Find a user by their employee ID badge number."""
        result = await self.session.execute(
            select(User).where(
                User.employee_id == employee_id,
                User.company_id == company_id,
                User.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    # ── Lists ──────────────────────────────────────────────────────────────────

    async def get_by_company(
        self,
        company_id: uuid.UUID,
        skip: int = 0,
        limit: int = 100,
        active_only: bool = True,
    ) -> list[User]:
        """List users within a company, with optional active filter."""
        query = (
            select(User)
            .where(User.company_id == company_id, User.deleted_at.is_(None))
            .order_by(User.last_name, User.first_name)
            .offset(skip)
            .limit(limit)
        )
        if active_only:
            query = query.where(User.is_active == True)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_by_department(
        self,
        department_id: uuid.UUID,
        skip: int = 0,
        limit: int = 100,
    ) -> list[User]:
        """List all users in a specific department."""
        result = await self.session.execute(
            select(User)
            .where(
                User.department_id == department_id,
                User.deleted_at.is_(None),
                User.is_active == True,
            )
            .order_by(User.last_name, User.first_name)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_with_roles(self, user_id: uuid.UUID) -> Optional[User]:
        """
        Fetch user and eagerly load their roles and permissions.

        Uses selectinload to avoid N+1 when iterating user.roles.
        """
        result = await self.session.execute(
            select(User)
            .options(
                selectinload(User.roles).selectinload(Role.permissions)
            )
            .where(User.id == user_id, User.deleted_at.is_(None))
        )
        return result.scalar_one_or_none()

    # ── Mutations ──────────────────────────────────────────────────────────────

    async def update_last_login(self, user_id: uuid.UUID) -> None:
        """Record the current time as last_login_at for a user."""
        await self.session.execute(
            update(User)
            .where(User.id == user_id)
            .values(last_login_at=datetime.utcnow())
        )
        await self.session.flush()

    async def assign_role(self, user_id: uuid.UUID, role_id: uuid.UUID) -> None:
        """Assign a role to a user (idempotent — safe to call multiple times)."""
        # Use INSERT ... ON CONFLICT DO NOTHING for idempotency
        from sqlalchemy.dialects.postgresql import insert as pg_insert

        stmt = pg_insert(user_roles).values(
            user_id=user_id,
            role_id=role_id,
        ).on_conflict_do_nothing()
        await self.session.execute(stmt)
        await self.session.flush()

    async def remove_role(self, user_id: uuid.UUID, role_id: uuid.UUID) -> None:
        """Remove a role assignment from a user."""
        from sqlalchemy import delete

        await self.session.execute(
            delete(user_roles).where(
                user_roles.c.user_id == user_id,
                user_roles.c.role_id == role_id,
            )
        )
        await self.session.flush()

    async def count_by_company(self, company_id: uuid.UUID) -> int:
        """Count active users within a company."""
        result = await self.session.execute(
            select(func.count())
            .select_from(User)
            .where(
                User.company_id == company_id,
                User.is_active == True,
                User.deleted_at.is_(None),
            )
        )
        return result.scalar_one()


# ──────────────────────────────────────────────────────────────────────────────
# DEPARTMENT REPOSITORY
# ──────────────────────────────────────────────────────────────────────────────


class DepartmentRepository(BaseRepository[Department]):
    """Data access for Department records."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Department, session)

    async def get_by_company(
        self,
        company_id: uuid.UUID,
        active_only: bool = True,
    ) -> list[Department]:
        """List all departments for a company."""
        query = select(Department).where(Department.company_id == company_id)
        if active_only:
            query = query.where(Department.is_active == True)
        query = query.order_by(Department.name)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_with_children(self, department_id: uuid.UUID) -> Optional[Department]:
        """Fetch a department with its direct children pre-loaded."""
        result = await self.session.execute(
            select(Department)
            .options(selectinload(Department.children))
            .where(Department.id == department_id)
        )
        return result.scalar_one_or_none()

    async def get_top_level(self, company_id: uuid.UUID) -> list[Department]:
        """Get root-level departments (no parent)."""
        result = await self.session.execute(
            select(Department)
            .where(
                Department.company_id == company_id,
                Department.parent_id.is_(None),
                Department.is_active == True,
            )
            .order_by(Department.name)
        )
        return list(result.scalars().all())


# ──────────────────────────────────────────────────────────────────────────────
# ROLE REPOSITORY
# ──────────────────────────────────────────────────────────────────────────────


class RoleRepository(BaseRepository[Role]):
    """Data access for Role records."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Role, session)

    async def get_by_name(self, name: str, company_id: uuid.UUID) -> Optional[Role]:
        """Find a role by name within a company."""
        result = await self.session.execute(
            select(Role).where(Role.name == name, Role.company_id == company_id)
        )
        return result.scalar_one_or_none()

    async def get_by_company(self, company_id: uuid.UUID) -> list[Role]:
        """List all roles for a company."""
        result = await self.session.execute(
            select(Role)
            .where(Role.company_id == company_id)
            .order_by(Role.name)
        )
        return list(result.scalars().all())

    async def get_with_permissions(self, role_id: uuid.UUID) -> Optional[Role]:
        """Fetch a role with all its permissions pre-loaded."""
        result = await self.session.execute(
            select(Role)
            .options(selectinload(Role.permissions))
            .where(Role.id == role_id)
        )
        return result.scalar_one_or_none()

    async def assign_permission(
        self, role_id: uuid.UUID, permission_id: uuid.UUID
    ) -> None:
        """Grant a permission to a role."""
        from sqlalchemy.dialects.postgresql import insert as pg_insert

        stmt = pg_insert(role_permissions).values(
            role_id=role_id,
            permission_id=permission_id,
        ).on_conflict_do_nothing()
        await self.session.execute(stmt)
        await self.session.flush()
