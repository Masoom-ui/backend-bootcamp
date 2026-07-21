"""
User Repository
===============
Repository (Data Access) Layer — all database operations for users.

Architecture rules for this layer:
  ✅ Import and use SQLAlchemy
  ✅ Write SELECT, INSERT, UPDATE, DELETE queries
  ✅ Commit/rollback transactions
  ❌ No business logic — no email validation, no password hashing
  ❌ No HTTP knowledge — no HTTPException, no status codes
  ❌ No Pydantic schemas — work with ORM models only
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from models.user_model import UserORM


class UserRepository:
    """
    All database operations for the users table.

    Inject via FastAPI dependency injection:
        repo = UserRepository(db=db_session)

    Every method is async because we use AsyncSession (non-blocking I/O).
    """

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    # ── Read operations ────────────────────────────────────────────────────

    async def find_by_id(self, user_id: int) -> Optional[UserORM]:
        """Fetch a user by primary key. Returns None if not found."""
        return await self._db.get(UserORM, user_id)

    async def find_by_email(self, email: str) -> Optional[UserORM]:
        """
        Fetch a user by email address (case-insensitive).
        Returns None if not found.
        """
        result = await self._db.execute(
            select(UserORM).where(UserORM.email == email.lower().strip())
        )
        return result.scalar_one_or_none()

    async def find_all(
        self,
        page: int = 1,
        page_size: int = 20,
        is_active: Optional[bool] = None,
    ) -> tuple[list[UserORM], int]:
        """
        Paginated user list with optional active filter.
        Returns (users, total_count) — needed for pagination metadata.
        """
        stmt = select(UserORM)
        count_stmt = select(func.count()).select_from(UserORM)

        if is_active is not None:
            stmt = stmt.where(UserORM.is_active == is_active)
            count_stmt = count_stmt.where(UserORM.is_active == is_active)

        # Get total count (for pagination)
        total_result = await self._db.execute(count_stmt)
        total = total_result.scalar_one()

        # Apply pagination
        offset = (page - 1) * page_size
        stmt = stmt.offset(offset).limit(page_size).order_by(UserORM.created_at.desc())

        result = await self._db.execute(stmt)
        users = list(result.scalars().all())

        return users, total

    async def exists_by_email(self, email: str) -> bool:
        """
        Check existence without loading the full record.
        More efficient than find_by_email() when you only need a bool.
        """
        result = await self._db.execute(
            select(func.count())
            .select_from(UserORM)
            .where(UserORM.email == email.lower().strip())
        )
        return result.scalar_one() > 0

    async def search_by_name_or_email(
        self,
        query: str,
        limit: int = 20,
    ) -> list[UserORM]:
        """
        Full-text search across email, first_name, last_name.
        Uses ILIKE for case-insensitive prefix matching.
        """
        pattern = f"%{query}%"
        result = await self._db.execute(
            select(UserORM)
            .where(
                (UserORM.email.ilike(pattern))
                | (UserORM.first_name.ilike(pattern))
                | (UserORM.last_name.ilike(pattern))
            )
            .limit(limit)
        )
        return list(result.scalars().all())

    # ── Write operations ───────────────────────────────────────────────────

    async def create(self, user: UserORM) -> UserORM:
        """
        Persist a new user to the database.
        flush() assigns the DB-generated ID without committing — the
        caller (service) decides when to commit via the session.
        """
        self._db.add(user)
        await self._db.flush()         # assigns user.id
        await self._db.refresh(user)   # loads server-side defaults (created_at, etc.)
        return user

    async def update(self, user: UserORM) -> UserORM:
        """
        Persist changes to an existing user.
        The ORM tracks changes automatically — just flush to sync.
        """
        await self._db.flush()
        await self._db.refresh(user)
        return user

    async def activate(self, user_id: int) -> bool:
        """
        Activate a user account (after email verification).
        Uses an UPDATE query instead of loading the full object — more efficient.
        Returns True if a row was updated, False if user not found.
        """
        result = await self._db.execute(
            update(UserORM)
            .where(UserORM.id == user_id)
            .values(is_active=True)
            .returning(UserORM.id)
        )
        await self._db.flush()
        return result.scalar_one_or_none() is not None

    async def deactivate(self, user_id: int) -> bool:
        """Soft-delete: set is_active=False instead of deleting the record."""
        result = await self._db.execute(
            update(UserORM)
            .where(UserORM.id == user_id)
            .values(is_active=False)
            .returning(UserORM.id)
        )
        await self._db.flush()
        return result.scalar_one_or_none() is not None

    async def hard_delete(self, user: UserORM) -> None:
        """
        Permanently delete a user record.
        In most production systems, prefer soft-delete (deactivate).
        Hard delete is here for GDPR 'right to erasure' requests.
        """
        await self._db.delete(user)
        await self._db.flush()

    async def record_login(self, user_id: int) -> None:
        """Update last_login_at timestamp — called after successful authentication."""
        from datetime import datetime, timezone
        await self._db.execute(
            update(UserORM)
            .where(UserORM.id == user_id)
            .values(last_login_at=datetime.now(timezone.utc))
        )
        await self._db.flush()
