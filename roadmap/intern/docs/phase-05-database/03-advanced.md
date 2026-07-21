# 🔴 Advanced — Database Optimization & Patterns

> **Target:** Write production-grade database code. Understand common pitfalls and how to avoid them.
> **Time estimate:** 8–12 hours
> **Prerequisites:** Phase 5 Easy + Intermediate

---

## Table of Contents

1. [The N+1 Problem](#1-the-n1-problem)
2. [Connection Pooling](#2-connection-pooling)
3. [Query Optimization](#3-query-optimization)
4. [Pagination at Scale](#4-pagination-at-scale)
5. [The Repository Pattern](#5-the-repository-pattern)
6. [Unit of Work Pattern](#6-unit-of-work-pattern)
7. [Soft Deletes](#7-soft-deletes)
8. [Optimistic Locking](#8-optimistic-locking)
9. [HRMS Database Design](#9-hrms-database-design)
10. [Schema Design Exercises](#10-schema-design-exercises)

---

## 1. The N+1 Problem

The N+1 problem is the single most common database performance bug in ORM-based applications. Understand it deeply.

### What It Is

You make 1 query to get N objects, then make 1 query PER object to get related data = N+1 total queries.

**Example:**

```python
# ❌ N+1 Problem — DO NOT DO THIS

async def get_posts_with_authors_bad(db: AsyncSession) -> list[dict]:
    # Query 1: Get all posts
    result = await db.execute(select(Post).limit(20))
    posts = result.scalars().all()

    response = []
    for post in posts:  # 20 iterations
        # Query 2 through 21: Get author for EACH post individually
        author_result = await db.execute(
            select(User).where(User.id == post.author_id)
        )
        author = author_result.scalar_one()
        response.append({
            "title": post.title,
            "author": author.username
        })

    return response
    # Total: 1 + 20 = 21 queries!
    # For 100 posts: 101 queries!
    # For 1000 posts: 1001 queries!
```

### How to Detect It

```python
# Enable SQL logging in development
engine = create_async_engine(DATABASE_URL, echo=True)

# Or use sqlalchemy-query-counter or sqlalchemy-querycount
# Watch for repeated similar queries in logs:
# SELECT user.* FROM users WHERE users.id = '111...'
# SELECT user.* FROM users WHERE users.id = '222...'
# SELECT user.* FROM users WHERE users.id = '333...'  ← N+1!
```

### Fix 1: joinedload — SQL JOIN

Uses a JOIN to fetch related data in a single query. Best when you always need the related data.

```python
from sqlalchemy.orm import joinedload

async def get_posts_with_authors_good(db: AsyncSession) -> list[Post]:
    # Single query with JOIN
    result = await db.execute(
        select(Post)
        .options(joinedload(Post.author))  # Load author in same query
        .limit(20)
    )
    posts = result.unique().scalars().all()
    # Total: 1 query!
    # The JOIN happens in SQL:
    # SELECT posts.*, users.* FROM posts JOIN users ON posts.author_id = users.id
    return posts
```

### Fix 2: selectinload — Separate IN query

Makes a second query using WHERE IN. Better than joinedload for one-to-many (avoids row multiplication).

```python
from sqlalchemy.orm import selectinload

async def get_users_with_posts(db: AsyncSession) -> list[User]:
    result = await db.execute(
        select(User)
        .options(selectinload(User.posts))  # Second query with WHERE id IN (...)
    )
    users = result.scalars().all()
    # Total: 2 queries (not N+1!)
    # Query 1: SELECT * FROM users
    # Query 2: SELECT * FROM posts WHERE author_id IN ('id1', 'id2', 'id3', ...)
    return users
```

### Fix 3: Explicit JOIN in Query

For complex scenarios, write the JOIN explicitly:

```python
async def get_posts_with_all_data(db: AsyncSession) -> list[Row]:
    result = await db.execute(
        select(
            Post.id,
            Post.title,
            Post.view_count,
            User.username.label("author_username"),
            Category.name.label("category_name")
        )
        .join(User, Post.author_id == User.id)
        .outerjoin(Category, Post.category_id == Category.id)
        .where(Post.is_published == True)
        .order_by(Post.created_at.desc())
    )
    return result.mappings().all()
```

### Nested N+1 Chains

Be careful with chains:

```python
# ❌ Chain N+1 — extremely slow
for user in users:
    for post in user.posts:           # N queries for posts
        for comment in post.comments: # N*M queries for comments!

# ✅ Fix with nested selectinload
result = await db.execute(
    select(User)
    .options(
        selectinload(User.posts)
        .selectinload(Post.comments)  # Nested: load comments of posts
    )
)
```

---

## 2. Connection Pooling

Opening a new database connection for every request is expensive (takes ~50-100ms each). Connection pooling reuses connections.

```
Without pooling:              With pooling:
                              
Request 1 → open conn         Connection Pool
Request 1 ← close conn        [conn1] [conn2] [conn3] [conn4] [conn5]
Request 2 → open conn
Request 2 ← close conn        Request 1 → borrow conn1 → return conn1
                              Request 2 → borrow conn2 → return conn2
Every request: 50-100ms       Request 3 → borrow conn1 (reused!)
to open connection!           
```

### Configuration

```python
engine = create_async_engine(
    DATABASE_URL,
    pool_size=10,          # Number of connections to keep permanently
    max_overflow=20,       # Extra connections allowed at peak (beyond pool_size)
    pool_timeout=30,       # Seconds to wait for a connection before error
    pool_recycle=3600,     # Recycle connections after 1 hour (prevents stale connections)
    pool_pre_ping=True,    # Test connection before handing it out (handles dropped connections)
    echo_pool=True,        # Log pool events (for debugging)
)
```

### Sizing the Pool

```
Rule of thumb: pool_size = (CPU cores * 2) + effective_spindle_count

For a 4-core machine: pool_size = 4 * 2 + 1 = 9 → round to 10

For a web app with high concurrency:
- pool_size = 10-20 (permanently open)
- max_overflow = 10-30 (burst capacity)
- pool_timeout = 30 seconds
```

**PostgreSQL has a connection limit.** Check it with:
```sql
SHOW max_connections;  -- Typically 100 default

-- Current connections
SELECT count(*) FROM pg_stat_activity;
```

Your total connections = `pool_size + max_overflow` × number of app instances. Don't exceed the PostgreSQL limit.

---

## 3. Query Optimization

### Index on Foreign Keys

PostgreSQL does NOT automatically create indexes on foreign key columns. Always add them manually.

```sql
-- These are MANDATORY after creating any foreign key
CREATE INDEX idx_posts_author_id ON posts(author_id);
CREATE INDEX idx_posts_category_id ON posts(category_id);
CREATE INDEX idx_comments_post_id ON comments(post_id);
CREATE INDEX idx_comments_author_id ON comments(author_id);

-- Check which tables are missing FK indexes
SELECT
    tc.table_name,
    kcu.column_name
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu
    ON tc.constraint_name = kcu.constraint_name
WHERE tc.constraint_type = 'FOREIGN KEY'
  AND NOT EXISTS (
      SELECT 1 FROM pg_indexes
      WHERE tablename = tc.table_name
        AND indexdef LIKE '%' || kcu.column_name || '%'
  );
```

### Covering Indexes

A covering index includes all columns needed by a query, so PostgreSQL never touches the actual table.

```sql
-- Query: find published posts ordered by date, show title and author_id
SELECT title, author_id FROM posts
WHERE is_published = TRUE
ORDER BY published_at DESC;

-- Regular index: PostgreSQL still reads table rows to get title and author_id
CREATE INDEX idx_posts_published_at ON posts(published_at);

-- Covering index: includes all needed columns, table never touched (index-only scan)
CREATE INDEX idx_posts_published_covering ON posts(is_published, published_at DESC)
INCLUDE (title, author_id);
```

### Partial Indexes

Index only a subset of rows. Smaller and faster than full indexes.

```sql
-- Only index active, verified users (most queries only care about these)
CREATE INDEX idx_active_users_email ON users(email)
WHERE is_active = TRUE AND is_verified = TRUE;

-- Only index pending orders
CREATE INDEX idx_pending_orders ON orders(created_at)
WHERE status = 'pending';
```

---

## 4. Pagination at Scale

### The Problem with OFFSET at Scale

```sql
-- Page 1: fast (reads rows 0-10)
SELECT * FROM posts ORDER BY created_at DESC LIMIT 10 OFFSET 0;

-- Page 1000: VERY SLOW! (reads 10,000 rows just to discard first 9,990!)
SELECT * FROM posts ORDER BY created_at DESC LIMIT 10 OFFSET 9990;
```

At page 1000 of a large dataset, PostgreSQL must scan and discard 9,990 rows before returning your 10. This gets worse as the user goes deeper.

### Solution: Keyset Pagination (Cursor-based)

Instead of "skip N rows", you say "give me rows after this specific row."

```python
from uuid import UUID
from datetime import datetime
from fastapi import Query
from sqlalchemy import select, and_

# Encode cursor as "timestamp:id" to handle ties
@router.get("/posts")
async def list_posts_keyset(
    cursor_created_at: datetime | None = Query(None),
    cursor_id: UUID | None = Query(None),
    limit: int = Query(20, le=100),
    db: AsyncSession = Depends(get_db)
):
    query = select(Post).where(Post.is_published == True)

    if cursor_created_at and cursor_id:
        # Get rows that come AFTER the cursor
        query = query.where(
            # Either strictly older, or same timestamp with smaller id (for tie-breaking)
            (Post.created_at < cursor_created_at) |
            (
                (Post.created_at == cursor_created_at) &
                (Post.id < cursor_id)
            )
        )

    query = query.order_by(Post.created_at.desc(), Post.id.desc()).limit(limit + 1)
    result = await db.execute(query)
    posts = result.scalars().all()

    has_more = len(posts) > limit
    if has_more:
        posts = posts[:limit]

    # Return next cursor
    next_cursor = None
    if has_more and posts:
        last = posts[-1]
        next_cursor = {
            "created_at": last.created_at.isoformat(),
            "id": str(last.id)
        }

    return {
        "items": posts,
        "next_cursor": next_cursor,
        "has_more": has_more
    }
```

**Pros of keyset pagination:**
- O(log N) performance at any page depth
- Stable results (new inserts don't shift pages)
- Works well with real-time data

**Cons:**
- Can't jump to an arbitrary page number
- Cursor must be included in response and sent back by client

Use OFFSET only for admin panels or reports where users rarely go past page 10. Use keyset for public-facing APIs.

---

## 5. The Repository Pattern

The Repository Pattern creates an abstraction layer between your business logic and database queries. Routes and services should not write SQLAlchemy queries directly.

### Why?

- **Testability:** You can mock the repository in unit tests without a real database
- **Maintainability:** Database queries are in one place, not scattered across routes
- **Swap-ability:** You could theoretically change from SQLAlchemy to another ORM without touching your routes

```python
# repository.py
from typing import TypeVar, Generic, Type, Any
from uuid import UUID
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase

T = TypeVar("T")

class BaseRepository(Generic[T]):
    """Generic repository providing standard CRUD operations."""

    def __init__(self, model: Type[T], session: AsyncSession) -> None:
        self.model = model
        self.session = session

    async def get_by_id(self, id: UUID) -> T | None:
        result = await self.session.execute(
            select(self.model).where(self.model.id == id)
        )
        return result.scalar_one_or_none()

    async def get_all(self, skip: int = 0, limit: int = 100) -> list[T]:
        result = await self.session.execute(
            select(self.model).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def count(self) -> int:
        result = await self.session.execute(
            select(func.count()).select_from(self.model)
        )
        return result.scalar_one()

    async def create(self, **kwargs: Any) -> T:
        obj = self.model(**kwargs)
        self.session.add(obj)
        await self.session.flush()
        await self.session.refresh(obj)
        return obj

    async def update(self, obj: T, **kwargs: Any) -> T:
        for key, value in kwargs.items():
            setattr(obj, key, value)
        await self.session.flush()
        await self.session.refresh(obj)
        return obj

    async def delete(self, obj: T) -> None:
        await self.session.delete(obj)
        await self.session.flush()

class UserRepository(BaseRepository["User"]):
    """User-specific database operations."""

    def __init__(self, session: AsyncSession) -> None:
        from models import User
        super().__init__(User, session)

    async def get_by_email(self, email: str) -> "User | None":
        from models import User
        result = await self.session.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> "User | None":
        from models import User
        result = await self.session.execute(
            select(User).where(User.username == username)
        )
        return result.scalar_one_or_none()

    async def get_active_users(self, skip: int = 0, limit: int = 100) -> list["User"]:
        from models import User
        result = await self.session.execute(
            select(User)
            .where(User.is_active == True)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()
```

### Using Repositories in Routes

```python
# routes/users.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from repository import UserRepository

router = APIRouter()

@router.get("/users/{user_id}")
async def get_user(user_id: UUID, db: AsyncSession = Depends(get_db)):
    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@router.post("/users/")
async def create_user(email: str, username: str, db: AsyncSession = Depends(get_db)):
    repo = UserRepository(db)

    # Check duplicates using repository methods
    if await repo.get_by_email(email):
        raise HTTPException(status_code=400, detail="Email taken")
    if await repo.get_by_username(username):
        raise HTTPException(status_code=400, detail="Username taken")

    return await repo.create(
        email=email,
        username=username,
        password_hash="temp"
    )
```

---

## 6. Unit of Work Pattern

The Unit of Work tracks all changes during a business operation and commits or rolls back everything together.

```python
# services/user_service.py
from sqlalchemy.ext.asyncio import AsyncSession
from repository import UserRepository, PostRepository

class UserService:
    """Business logic layer. Uses repositories for data access."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)
        self.posts = PostRepository(session)

    async def transfer_posts(self, from_user_id: UUID, to_user_id: UUID) -> int:
        """
        Transfer all posts from one user to another.
        Both operations must succeed or both must fail — atomicity!
        """
        from_user = await self.users.get_by_id(from_user_id)
        to_user = await self.users.get_by_id(to_user_id)

        if not from_user or not to_user:
            raise ValueError("User not found")

        posts = await self.posts.get_by_author(from_user_id)
        for post in posts:
            await self.posts.update(post, author_id=to_user_id)

        # The actual commit happens in the get_db dependency
        # All changes are in the same session = one transaction
        return len(posts)

# In the route, the dependency commits everything:
@router.post("/users/{from_id}/transfer-posts/{to_id}")
async def transfer_posts(
    from_id: UUID,
    to_id: UUID,
    db: AsyncSession = Depends(get_db)  # get_db commits on success, rolls back on error
):
    service = UserService(db)
    count = await service.transfer_posts(from_id, to_id)
    return {"posts_transferred": count}
```

---

## 7. Soft Deletes

Instead of truly deleting records, mark them as deleted. This preserves historical data and relationships.

### Implementation Options

**Option A: `is_deleted` boolean**
```sql
ALTER TABLE posts ADD COLUMN is_deleted BOOLEAN DEFAULT FALSE;
```

**Option B: `deleted_at` timestamp (RECOMMENDED)**
```sql
ALTER TABLE posts ADD COLUMN deleted_at TIMESTAMPTZ DEFAULT NULL;
-- deleted_at IS NULL = exists / deleted_at IS NOT NULL = soft-deleted
```

Why Option B is better:
- You know WHEN it was deleted
- Easy to purge old soft-deleted records (deleted_at < 1 year ago)
- The timestamp itself is the "deleted" flag

```python
# models.py — Soft delete mixin
from datetime import datetime
from sqlalchemy import DateTime
from sqlalchemy.orm import Mapped, mapped_column

class SoftDeleteMixin:
    """Add to any model to support soft deletes."""
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        default=None,
        nullable=True
    )

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None

class Post(Base, SoftDeleteMixin):
    __tablename__ = "posts"
    # ... other columns

# repository.py — Override delete to soft-delete
class SoftDeleteRepository(BaseRepository[T]):

    async def delete(self, obj: T) -> None:
        """Soft delete instead of hard delete."""
        obj.deleted_at = datetime.utcnow()
        await self.session.flush()

    async def restore(self, obj: T) -> None:
        """Restore a soft-deleted record."""
        obj.deleted_at = None
        await self.session.flush()

    async def hard_delete(self, obj: T) -> None:
        """Actually delete from database."""
        await self.session.delete(obj)
        await self.session.flush()

    async def get_all(self, skip: int = 0, limit: int = 100) -> list[T]:
        """Override to exclude soft-deleted records by default."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.deleted_at.is_(None))  # Exclude deleted
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()
```

**Database-level default filter using views:**
```sql
-- Create a view that always excludes deleted records
CREATE VIEW active_posts AS
SELECT * FROM posts WHERE deleted_at IS NULL;

-- Partial index for performance (only index non-deleted rows)
CREATE INDEX idx_posts_active ON posts(created_at DESC)
WHERE deleted_at IS NULL;
```

---

## 8. Optimistic Locking

Optimistic locking prevents "lost update" problems when two users edit the same record simultaneously.

**The Problem:**
```
User A reads post: version=1, title="Old Title"
User B reads post: version=1, title="Old Title"
User A saves: title="Alice's Update", version=2
User B saves: title="Bob's Update", version=2  ← OVERWRITES Alice's change silently!
```

**The Solution:**
```sql
ALTER TABLE posts ADD COLUMN version INT DEFAULT 1 NOT NULL;
```

```python
# Optimistic locking with version check
async def update_post_optimistic(
    post_id: UUID,
    expected_version: int,
    new_title: str,
    db: AsyncSession
) -> Post:
    result = await db.execute(
        update(Post)
        .where(
            Post.id == post_id,
            Post.version == expected_version    # Only update if version matches!
        )
        .values(
            title=new_title,
            version=Post.version + 1,           # Increment version
            updated_at=datetime.utcnow()
        )
        .returning(Post)
    )
    updated_post = result.scalar_one_or_none()

    if not updated_post:
        raise HTTPException(
            status_code=409,  # Conflict
            detail="This record was modified by another user. Please refresh and try again."
        )
    return updated_post
```

---

## 9. HRMS Database Design

### Entity-Relationship Diagram

```
┌──────────────┐        ┌────────────────┐        ┌──────────────┐
│   companies  │        │  departments   │        │    users     │
├──────────────┤        ├────────────────┤        ├──────────────┤
│ id (PK)      │◄──────┤ company_id(FK) │        │ id (PK)      │
│ name         │  1:N   │ id (PK)        │◄──────┤ dept_id (FK) │
│ domain       │        │ name           │  1:N   │ email        │
│ created_at   │        │ manager_id(FK) │        │ first_name   │
└──────────────┘        │ parent_id (FK) │        │ last_name    │
                        └────────────────┘        │ password_hash│
                               │                  │ is_active    │
                               │ self-ref N:1      │ created_at   │
                               └──────────────────┴──────────────┘
                                                         │
                        ┌────────────────┐               │ M:N via user_roles
                        │     roles      │               │
                        ├────────────────┤               │
                        │ id (PK)        │◄──────────────┘
                        │ name           │
                        │ description    │
                        └────────────────┘
                               │
                        M:N via role_permissions
                               │
                        ┌──────────────────┐
                        │   permissions    │
                        ├──────────────────┤
                        │ id (PK)          │
                        │ resource         │ ← "employees", "reports"
                        │ action           │ ← "read", "write", "delete"
                        │ description      │
                        └──────────────────┘
```

### Full HRMS Schema

```sql
-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ==========================================
-- ORGANIZATIONS
-- ==========================================

CREATE TABLE companies (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name        VARCHAR(200) UNIQUE NOT NULL,
    domain      VARCHAR(100) UNIQUE,
    logo_url    TEXT,
    is_active   BOOLEAN DEFAULT TRUE,
    created_at  TIMESTAMPTZ DEFAULT NOW(),
    updated_at  TIMESTAMPTZ DEFAULT NOW()
);

-- ==========================================
-- DEPARTMENTS
-- ==========================================

CREATE TABLE departments (
    id           UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id   UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    name         VARCHAR(100) NOT NULL,
    code         VARCHAR(20),
    description  TEXT,
    parent_id    UUID REFERENCES departments(id) ON DELETE SET NULL,  -- Org hierarchy
    manager_id   UUID,   -- Will add FK to users after users table created
    is_active    BOOLEAN DEFAULT TRUE,
    created_at   TIMESTAMPTZ DEFAULT NOW(),
    updated_at   TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (company_id, code)
);

-- ==========================================
-- USERS (EMPLOYEES)
-- ==========================================

CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id      UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    department_id   UUID REFERENCES departments(id) ON DELETE SET NULL,
    email           VARCHAR(255) NOT NULL,
    password_hash   TEXT NOT NULL,
    first_name      VARCHAR(100) NOT NULL,
    last_name       VARCHAR(100) NOT NULL,
    employee_id     VARCHAR(50),
    phone           VARCHAR(20),
    avatar_url      TEXT,
    job_title       VARCHAR(100),
    date_of_joining DATE,
    date_of_birth   DATE,
    is_active       BOOLEAN DEFAULT TRUE,
    is_verified     BOOLEAN DEFAULT FALSE,
    last_login_at   TIMESTAMPTZ,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    deleted_at      TIMESTAMPTZ DEFAULT NULL,   -- Soft delete
    UNIQUE (company_id, email),
    UNIQUE (company_id, employee_id)
);

-- Now add the FK from departments to users (manager)
ALTER TABLE departments
ADD CONSTRAINT fk_departments_manager
FOREIGN KEY (manager_id) REFERENCES users(id) ON DELETE SET NULL;

-- ==========================================
-- ROLES & PERMISSIONS (RBAC)
-- ==========================================

CREATE TABLE roles (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id  UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    name        VARCHAR(100) NOT NULL,
    description TEXT,
    is_system   BOOLEAN DEFAULT FALSE,   -- System roles can't be deleted
    created_at  TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (company_id, name)
);

CREATE TABLE permissions (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    resource    VARCHAR(100) NOT NULL,   -- "employees", "departments", "reports"
    action      VARCHAR(50) NOT NULL,    -- "read", "write", "delete", "export"
    description TEXT,
    UNIQUE (resource, action)
);

-- Many-to-Many: roles <-> permissions
CREATE TABLE role_permissions (
    role_id       UUID NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    permission_id UUID NOT NULL REFERENCES permissions(id) ON DELETE CASCADE,
    granted_at    TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (role_id, permission_id)
);

-- Many-to-Many: users <-> roles
CREATE TABLE user_roles (
    user_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_id    UUID NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    assigned_at TIMESTAMPTZ DEFAULT NOW(),
    assigned_by UUID REFERENCES users(id) ON DELETE SET NULL,
    PRIMARY KEY (user_id, role_id)
);

-- ==========================================
-- INDEXES
-- ==========================================

CREATE INDEX idx_users_company_id ON users(company_id);
CREATE INDEX idx_users_department_id ON users(department_id);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_active ON users(company_id) WHERE is_active = TRUE AND deleted_at IS NULL;

CREATE INDEX idx_departments_company_id ON departments(company_id);
CREATE INDEX idx_departments_parent_id ON departments(parent_id);

CREATE INDEX idx_user_roles_user_id ON user_roles(user_id);
CREATE INDEX idx_user_roles_role_id ON user_roles(role_id);

CREATE INDEX idx_role_permissions_role_id ON role_permissions(role_id);

-- ==========================================
-- SEED DATA
-- ==========================================

-- Default permissions
INSERT INTO permissions (resource, action, description) VALUES
    ('employees', 'read',   'View employee records'),
    ('employees', 'write',  'Create/edit employee records'),
    ('employees', 'delete', 'Delete employee records'),
    ('departments', 'read',  'View departments'),
    ('departments', 'write', 'Create/edit departments'),
    ('reports', 'read',   'View reports'),
    ('reports', 'export', 'Export reports');
```

---

## 10. Schema Design Exercises

### Exercise 1: Library System

Design a schema for a public library. Requirements:
- Track books (a book can have multiple authors)
- Track members (library cardholders)
- Track loans (which member has which book, due date, return date)
- A book may have multiple copies
- Track fines for overdue returns

**Solution:**

```sql
CREATE TABLE authors (
    id         UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    first_name VARCHAR(100) NOT NULL,
    last_name  VARCHAR(100) NOT NULL,
    bio        TEXT
);

CREATE TABLE books (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    isbn        VARCHAR(13) UNIQUE NOT NULL,
    title       VARCHAR(300) NOT NULL,
    genre       VARCHAR(100),
    published   DATE,
    total_copies INT DEFAULT 1 CHECK (total_copies > 0)
);

CREATE TABLE book_authors (
    book_id   UUID NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    author_id UUID NOT NULL REFERENCES authors(id) ON DELETE CASCADE,
    PRIMARY KEY (book_id, author_id)
);

CREATE TABLE book_copies (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    book_id     UUID NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    copy_number INT NOT NULL,
    condition   VARCHAR(50) DEFAULT 'good',  -- good, fair, poor, lost
    UNIQUE (book_id, copy_number)
);

CREATE TABLE members (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email       VARCHAR(255) UNIQUE NOT NULL,
    name        VARCHAR(200) NOT NULL,
    card_number VARCHAR(20) UNIQUE NOT NULL,
    is_active   BOOLEAN DEFAULT TRUE,
    joined_at   DATE DEFAULT CURRENT_DATE
);

CREATE TABLE loans (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    copy_id     UUID NOT NULL REFERENCES book_copies(id),
    member_id   UUID NOT NULL REFERENCES members(id),
    loaned_at   TIMESTAMPTZ DEFAULT NOW(),
    due_at      TIMESTAMPTZ NOT NULL,
    returned_at TIMESTAMPTZ,
    CONSTRAINT one_loan_per_copy CHECK (
        returned_at IS NOT NULL OR
        NOT EXISTS (
            SELECT 1 FROM loans l2
            WHERE l2.copy_id = copy_id
              AND l2.returned_at IS NULL
              AND l2.id != id
        )
    )
);

CREATE TABLE fines (
    id         UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    loan_id    UUID NOT NULL REFERENCES loans(id),
    amount     DECIMAL(10, 2) NOT NULL CHECK (amount > 0),
    reason     TEXT NOT NULL,
    is_paid    BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

### Exercise 2: Hospital System

Design a schema for a hospital. Requirements:
- Patients with medical history
- Doctors with specializations
- Appointments (a doctor can have many patients, a patient can see many doctors)
- Prescriptions issued during appointments
- Medical records per patient

```sql
CREATE TABLE specializations (
    id   UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) UNIQUE NOT NULL
);

CREATE TABLE doctors (
    id                UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    full_name         VARCHAR(200) NOT NULL,
    license_number    VARCHAR(50) UNIQUE NOT NULL,
    specialization_id UUID REFERENCES specializations(id),
    phone             VARCHAR(20),
    email             VARCHAR(255) UNIQUE NOT NULL,
    is_available      BOOLEAN DEFAULT TRUE
);

CREATE TABLE patients (
    id           UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    full_name    VARCHAR(200) NOT NULL,
    date_of_birth DATE NOT NULL,
    blood_type   CHAR(3),
    allergies    TEXT[],         -- Array of known allergies
    phone        VARCHAR(20),
    email        VARCHAR(255),
    created_at   TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE appointments (
    id           UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id   UUID NOT NULL REFERENCES patients(id),
    doctor_id    UUID NOT NULL REFERENCES doctors(id),
    scheduled_at TIMESTAMPTZ NOT NULL,
    duration_min INT DEFAULT 30,
    status       VARCHAR(20) DEFAULT 'scheduled'
                 CHECK (status IN ('scheduled', 'completed', 'cancelled', 'no_show')),
    notes        TEXT,
    created_at   TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE prescriptions (
    id             UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    appointment_id UUID NOT NULL REFERENCES appointments(id),
    medication     VARCHAR(200) NOT NULL,
    dosage         VARCHAR(100),
    frequency      VARCHAR(100),   -- "twice daily", "as needed"
    duration_days  INT,
    instructions   TEXT,
    issued_at      TIMESTAMPTZ DEFAULT NOW()
);
```

### Exercise 3: E-Commerce System

```sql
CREATE TABLE product_categories (
    id        UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name      VARCHAR(100) NOT NULL,
    slug      VARCHAR(100) UNIQUE NOT NULL,
    parent_id UUID REFERENCES product_categories(id)  -- Nested categories
);

CREATE TABLE products (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    category_id UUID REFERENCES product_categories(id),
    name        VARCHAR(300) NOT NULL,
    slug        VARCHAR(300) UNIQUE NOT NULL,
    description TEXT,
    price       DECIMAL(10, 2) NOT NULL CHECK (price >= 0),
    sku         VARCHAR(100) UNIQUE,
    stock_qty   INT DEFAULT 0 CHECK (stock_qty >= 0),
    is_active   BOOLEAN DEFAULT TRUE,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE customers (
    id         UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email      VARCHAR(255) UNIQUE NOT NULL,
    name       VARCHAR(200),
    phone      VARCHAR(20),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE orders (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    customer_id     UUID NOT NULL REFERENCES customers(id),
    status          VARCHAR(30) DEFAULT 'pending'
                    CHECK (status IN ('pending', 'confirmed', 'shipped', 'delivered', 'cancelled', 'refunded')),
    shipping_addr   JSONB,           -- Store full address as JSON
    subtotal        DECIMAL(10, 2) NOT NULL,
    tax             DECIMAL(10, 2) DEFAULT 0,
    shipping_cost   DECIMAL(10, 2) DEFAULT 0,
    total           DECIMAL(10, 2) NOT NULL,
    notes           TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE order_items (
    id           UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_id     UUID NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id   UUID NOT NULL REFERENCES products(id),
    product_name VARCHAR(300) NOT NULL,    -- Snapshot product name at purchase time
    unit_price   DECIMAL(10, 2) NOT NULL,  -- Snapshot price at purchase time
    quantity     INT NOT NULL CHECK (quantity > 0),
    subtotal     DECIMAL(10, 2) NOT NULL   -- unit_price * quantity
);

CREATE TABLE cart_items (
    id         UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    customer_id UUID NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    product_id  UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    quantity    INT NOT NULL DEFAULT 1 CHECK (quantity > 0),
    added_at    TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (customer_id, product_id)       -- One cart item per product per customer
);

-- Useful indexes
CREATE INDEX idx_orders_customer_id ON orders(customer_id);
CREATE INDEX idx_orders_status ON orders(status);
CREATE INDEX idx_order_items_order_id ON order_items(order_id);
CREATE INDEX idx_products_category_id ON products(category_id);
CREATE INDEX idx_products_active ON products(price) WHERE is_active = TRUE;
```

### Common Query Challenges

```sql
-- 1. Products that have never been ordered
SELECT p.name, p.sku, p.stock_qty
FROM products p
WHERE NOT EXISTS (
    SELECT 1 FROM order_items oi WHERE oi.product_id = p.id
)
AND p.is_active = TRUE;

-- 2. Revenue by month
SELECT
    DATE_TRUNC('month', created_at) AS month,
    COUNT(*) AS order_count,
    SUM(total) AS revenue,
    AVG(total) AS avg_order_value
FROM orders
WHERE status IN ('delivered', 'shipped')
GROUP BY DATE_TRUNC('month', created_at)
ORDER BY month;

-- 3. Top 10 customers by lifetime value
SELECT
    c.email,
    c.name,
    COUNT(o.id) AS order_count,
    SUM(o.total) AS lifetime_value
FROM customers c
JOIN orders o ON c.id = o.customer_id
WHERE o.status != 'cancelled'
GROUP BY c.id, c.email, c.name
ORDER BY lifetime_value DESC
LIMIT 10;
```
