# 🟡 Intermediate — Advanced SQL & FastAPI Integration

> **Target:** Write professional SQL, integrate SQLAlchemy ORM with FastAPI, manage schema changes with Alembic.
> **Time estimate:** 8–12 hours
> **Prerequisites:** Phase 5 Easy, FastAPI basics, Python classes

---

## Table of Contents

1. [Advanced SQL Queries](#1-advanced-sql-queries)
   - GROUP BY and Aggregations
   - HAVING clause
   - Subqueries
   - CTEs (Common Table Expressions)
   - Window Functions
2. [Views](#2-views)
3. [Indexes](#3-indexes)
4. [EXPLAIN ANALYZE](#4-explain-analyze)
5. [Transactions and ACID](#5-transactions-and-acid)
6. [Database Normalization](#6-database-normalization)
7. [SQLAlchemy with FastAPI](#7-sqlalchemy-with-fastapi)
8. [Alembic Migrations](#8-alembic-migrations)

---

## 1. Advanced SQL Queries

### GROUP BY and Aggregate Functions

GROUP BY collapses multiple rows into groups, then lets you compute aggregate values per group.

```sql
-- How many posts does each author have?
SELECT
    author_id,
    COUNT(*) AS total_posts,
    COUNT(*) FILTER (WHERE is_published = TRUE) AS published_posts,
    MAX(created_at) AS latest_post_date
FROM posts
GROUP BY author_id;

-- GROUP BY with JOIN to get author names
SELECT
    u.username,
    u.email,
    COUNT(p.id) AS total_posts,
    SUM(p.view_count) AS total_views,
    AVG(p.view_count) AS avg_views,
    MAX(p.view_count) AS best_post_views,
    MIN(p.view_count) AS worst_post_views
FROM users u
LEFT JOIN posts p ON u.id = p.author_id
GROUP BY u.id, u.username, u.email
ORDER BY total_posts DESC;
```

**All Aggregate Functions:**

| Function | Description |
|---------|-------------|
| `COUNT(*)` | Count all rows |
| `COUNT(col)` | Count non-NULL values |
| `COUNT(DISTINCT col)` | Count unique non-NULL values |
| `SUM(col)` | Sum of values |
| `AVG(col)` | Average (ignores NULLs) |
| `MAX(col)` | Maximum value |
| `MIN(col)` | Minimum value |
| `STRING_AGG(col, separator)` | Concatenate strings |
| `ARRAY_AGG(col)` | Collect into array |
| `BOOL_AND(col)` | TRUE only if all are TRUE |
| `BOOL_OR(col)` | TRUE if any is TRUE |

```sql
-- STRING_AGG — get all tags as a comma-separated string
SELECT
    p.title,
    STRING_AGG(t.name, ', ' ORDER BY t.name) AS tags
FROM posts p
LEFT JOIN post_tags pt ON p.id = pt.post_id
LEFT JOIN tags t ON pt.tag_id = t.id
GROUP BY p.id, p.title;

-- Monthly post counts
SELECT
    DATE_TRUNC('month', created_at) AS month,
    COUNT(*) AS posts_published
FROM posts
WHERE is_published = TRUE
GROUP BY DATE_TRUNC('month', created_at)
ORDER BY month;
```

### HAVING Clause

WHERE filters rows BEFORE grouping. HAVING filters groups AFTER aggregation.

```sql
-- ❌ Can't use aggregate in WHERE
-- SELECT author_id FROM posts WHERE COUNT(*) > 5 GROUP BY author_id;  -- ERROR!

-- ✅ Use HAVING to filter groups
SELECT
    author_id,
    COUNT(*) AS post_count
FROM posts
GROUP BY author_id
HAVING COUNT(*) > 5;   -- Only authors with more than 5 posts

-- Combined WHERE and HAVING
SELECT
    author_id,
    COUNT(*) AS published_posts,
    AVG(view_count) AS avg_views
FROM posts
WHERE is_published = TRUE           -- Filter BEFORE grouping (only published)
GROUP BY author_id
HAVING AVG(view_count) > 100        -- Filter AFTER grouping (popular authors)
ORDER BY avg_views DESC;
```

### Subqueries

A subquery is a SELECT inside another SQL statement.

#### Non-Correlated Subquery
Executes once, independently of the outer query.

```sql
-- Find all posts by authors who have a verified email
SELECT id, title
FROM posts
WHERE author_id IN (
    SELECT id FROM users WHERE is_verified = TRUE
);

-- Posts with above-average view count
SELECT title, view_count
FROM posts
WHERE view_count > (
    SELECT AVG(view_count) FROM posts WHERE is_published = TRUE
);

-- Subquery in FROM clause (inline view)
SELECT username, post_count
FROM (
    SELECT u.username, COUNT(p.id) AS post_count
    FROM users u
    LEFT JOIN posts p ON u.id = p.author_id
    GROUP BY u.id, u.username
) AS user_stats
WHERE post_count > 10;
```

#### Correlated Subquery
References the outer query — executes once per row in the outer query.

```sql
-- Find posts that have more comments than the average comment count for that author's posts
SELECT p.id, p.title, p.author_id
FROM posts p
WHERE (
    SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id
) > (
    SELECT AVG(comment_count)
    FROM (
        SELECT COUNT(*) AS comment_count
        FROM comments c2
        JOIN posts p2 ON c2.post_id = p2.id
        WHERE p2.author_id = p.author_id     -- ← References outer query!
        GROUP BY c2.post_id
    ) sub
);
```

> **Performance note:** Correlated subqueries can be slow on large tables. Consider rewriting as a JOIN with a CTE.

### CTEs (Common Table Expressions)

CTEs use the `WITH` keyword to define named temporary result sets. They make complex queries readable.

```sql
-- Without CTE — hard to read
SELECT username, post_count, rank
FROM (
    SELECT username, COUNT(*) AS post_count,
           RANK() OVER (ORDER BY COUNT(*) DESC) as rank
    FROM users u JOIN posts p ON u.id = p.author_id
    GROUP BY u.id, u.username
) ranked_authors
WHERE rank <= 10;

-- With CTE — clear and readable
WITH author_post_counts AS (
    SELECT
        u.id AS user_id,
        u.username,
        COUNT(p.id) AS post_count
    FROM users u
    LEFT JOIN posts p ON u.id = p.author_id AND p.is_published = TRUE
    GROUP BY u.id, u.username
),
ranked_authors AS (
    SELECT
        user_id,
        username,
        post_count,
        RANK() OVER (ORDER BY post_count DESC) AS rank
    FROM author_post_counts
)
SELECT username, post_count, rank
FROM ranked_authors
WHERE rank <= 10;
```

**Chained CTEs for complex analysis:**

```sql
WITH
-- Step 1: Monthly active users
monthly_users AS (
    SELECT
        DATE_TRUNC('month', created_at) AS month,
        COUNT(DISTINCT author_id) AS active_users
    FROM posts
    WHERE is_published = TRUE
    GROUP BY DATE_TRUNC('month', created_at)
),
-- Step 2: Month-over-month growth
user_growth AS (
    SELECT
        month,
        active_users,
        LAG(active_users) OVER (ORDER BY month) AS prev_month_users
    FROM monthly_users
)
-- Step 3: Calculate growth percentage
SELECT
    month,
    active_users,
    prev_month_users,
    ROUND(
        (active_users - prev_month_users)::DECIMAL / NULLIF(prev_month_users, 0) * 100,
        2
    ) AS growth_pct
FROM user_growth
ORDER BY month;
```

### Window Functions

Window functions perform calculations across a set of rows related to the current row — without collapsing rows like GROUP BY does.

```sql
-- Syntax: function() OVER (PARTITION BY ... ORDER BY ...)

-- ROW_NUMBER: assigns sequential number within each partition
SELECT
    username,
    post_count,
    ROW_NUMBER() OVER (ORDER BY post_count DESC) AS overall_rank
FROM (
    SELECT u.username, COUNT(p.id) AS post_count
    FROM users u LEFT JOIN posts p ON u.id = p.author_id
    GROUP BY u.id, u.username
) counts;

-- RANK: same as ROW_NUMBER but ties get the same rank, next rank skips
-- Example: 1, 2, 2, 4 (no 3!)
SELECT
    username,
    post_count,
    RANK() OVER (ORDER BY post_count DESC) AS rank
FROM author_stats;

-- DENSE_RANK: ties get same rank, next rank does NOT skip
-- Example: 1, 2, 2, 3 (no gaps!)
SELECT
    username,
    post_count,
    DENSE_RANK() OVER (ORDER BY post_count DESC) AS dense_rank
FROM author_stats;

-- PARTITION BY: rank within groups
SELECT
    p.title,
    c.name AS category,
    p.view_count,
    RANK() OVER (
        PARTITION BY p.category_id   -- Reset rank for each category
        ORDER BY p.view_count DESC
    ) AS rank_in_category
FROM posts p
JOIN categories c ON p.category_id = c.id
WHERE p.is_published = TRUE;
```

**LAG and LEAD — access adjacent rows:**

```sql
-- Compare each post's views to the previous post's views by that author
SELECT
    p.title,
    p.view_count,
    p.created_at,
    LAG(p.view_count) OVER (
        PARTITION BY p.author_id
        ORDER BY p.created_at
    ) AS prev_post_views,
    LEAD(p.view_count) OVER (
        PARTITION BY p.author_id
        ORDER BY p.created_at
    ) AS next_post_views
FROM posts p
ORDER BY p.author_id, p.created_at;

-- Running total of views over time
SELECT
    DATE(created_at) AS date,
    view_count,
    SUM(view_count) OVER (ORDER BY created_at) AS running_total_views
FROM posts
WHERE is_published = TRUE
ORDER BY created_at;
```

---

## 2. Views

A View is a saved query that acts like a virtual table.

```sql
-- Create a view
CREATE VIEW published_posts_with_author AS
SELECT
    p.id,
    p.title,
    p.slug,
    p.excerpt,
    p.view_count,
    p.published_at,
    u.username AS author_username,
    u.full_name AS author_full_name,
    u.avatar_url AS author_avatar,
    c.name AS category_name,
    c.slug AS category_slug
FROM posts p
JOIN users u ON p.author_id = u.id
LEFT JOIN categories c ON p.category_id = c.id
WHERE p.is_published = TRUE;

-- Query the view just like a table
SELECT * FROM published_posts_with_author
WHERE category_name = 'Technology'
ORDER BY published_at DESC
LIMIT 10;

-- Drop a view
DROP VIEW IF EXISTS published_posts_with_author;

-- Materialized View — stores the result physically (must be manually refreshed)
CREATE MATERIALIZED VIEW post_stats AS
SELECT
    p.id,
    COUNT(DISTINCT c.id) AS comment_count,
    COUNT(DISTINCT pl.user_id) AS like_count
FROM posts p
LEFT JOIN comments c ON p.id = c.post_id
LEFT JOIN post_likes pl ON p.id = pl.post_id
GROUP BY p.id;

-- Refresh materialized view
REFRESH MATERIALIZED VIEW post_stats;
```

---

## 3. Indexes

Indexes are data structures that speed up queries at the cost of slightly slower writes and more disk space.

```sql
-- B-tree index (default) — good for equality and range queries
CREATE INDEX idx_posts_author_id ON posts(author_id);
CREATE INDEX idx_posts_created_at ON posts(created_at);

-- Unique index — enforces uniqueness AND speeds up lookups
CREATE UNIQUE INDEX idx_users_email ON users(email);

-- Composite index — useful when you often filter by multiple columns together
CREATE INDEX idx_posts_author_published ON posts(author_id, is_published);
-- This index helps: WHERE author_id = $1 AND is_published = TRUE
-- But NOT: WHERE is_published = TRUE (leftmost column must be in query)

-- Partial index — index only rows matching a condition (smaller, faster)
CREATE INDEX idx_posts_published ON posts(published_at)
WHERE is_published = TRUE;     -- Only index published posts
-- SELECT * FROM posts WHERE is_published = TRUE ORDER BY published_at  → fast!

-- Expression index — index the result of a function
CREATE INDEX idx_users_lower_email ON users(LOWER(email));
-- SELECT * FROM users WHERE LOWER(email) = LOWER($1)  → uses this index
```

**When to add an index:**
- Columns used in WHERE clauses frequently
- Columns used in JOIN conditions (foreign keys)
- Columns used in ORDER BY on large tables
- Columns with high cardinality (many unique values)

**When NOT to add an index:**
- Small tables (full scan is faster than index lookup)
- Columns that are rarely queried
- Columns with very low cardinality (boolean, status with 2-3 values)
- Tables with extremely high write rates (indexes slow down writes)

---

## 4. EXPLAIN ANALYZE

`EXPLAIN ANALYZE` shows you exactly how PostgreSQL executes a query. Essential for optimization.

```sql
EXPLAIN ANALYZE
SELECT p.title, u.username
FROM posts p
JOIN users u ON p.author_id = u.id
WHERE p.is_published = TRUE
ORDER BY p.created_at DESC
LIMIT 10;
```

Sample output:
```
Limit  (cost=0.00..8.25 rows=10 width=64) (actual time=0.152..0.198 rows=10 loops=1)
  -> Sort  (cost=0.00..125.30 rows=1000 width=64) (actual time=0.149..0.181 rows=10 loops=1)
       Sort Key: p.created_at DESC
       Sort Method: top-N heapsort  Memory: 26kB
       -> Hash Join  (cost=18.50..80.00 rows=1000 width=64) (actual time=0.072..0.132 rows=50 loops=1)
             Hash Cond: (p.author_id = u.id)
             -> Seq Scan on posts p  (cost=0.00..51.00 rows=1000 width=48)
                     Filter: (is_published = TRUE)
             -> Hash  (cost=14.00..14.00 rows=360 width=24) (actual time=0.045..0.045 rows=10 loops=1)
                   Buckets: 1024  Batches: 1  Memory Usage: 9kB
                   -> Seq Scan on users u  (cost=0.00..14.00 rows=360 width=24)
Planning Time: 0.589 ms
Execution Time: 0.237 ms
```

**Key things to look for:**
- `Seq Scan` — scanning every row in a table. Bad on large tables → add an index
- `Index Scan` — using an index. 
- `actual time=X..Y` — actual execution time in milliseconds
- `rows=N` — how many rows were processed/returned
- High `cost` numbers — potential bottlenecks

---

## 5. Transactions and ACID

### Transactions

A transaction is a sequence of SQL operations that execute as a single unit. Either ALL succeed or NONE do.

```sql
-- Transfer money between accounts (classic example)
BEGIN;

UPDATE accounts SET balance = balance - 100 WHERE id = 'alice-account';
UPDATE accounts SET balance = balance + 100 WHERE id = 'bob-account';

-- Check if both accounts are still valid
DO $$
BEGIN
    IF (SELECT balance FROM accounts WHERE id = 'alice-account') < 0 THEN
        RAISE EXCEPTION 'Insufficient funds';
    END IF;
END
$$;

COMMIT;  -- Make changes permanent

-- If anything fails, nothing is committed.
-- You can also manually undo:
ROLLBACK;  -- Undo everything since BEGIN

-- SAVEPOINT — partial rollback
BEGIN;
UPDATE inventory SET quantity = quantity - 1 WHERE product_id = 'widget';
SAVEPOINT after_inventory;  -- Mark a save point

UPDATE orders SET status = 'processing' WHERE id = 'order-123';
-- Oops, order update failed for some reason...
ROLLBACK TO SAVEPOINT after_inventory;  -- Only undo the order update
-- Inventory update is still pending

COMMIT;  -- Commit the inventory update
```

### ACID Properties

**ACID** is the gold standard for database transaction reliability. Every transaction in PostgreSQL is ACID-compliant.

#### A — Atomicity
"All or nothing." A transaction either completes entirely or not at all.

**Real example:** You're booking a flight:
1. Deduct seat from available seats
2. Charge credit card
3. Create booking record
4. Send confirmation email

If step 2 fails (card declined), atomicity ensures step 1 is rolled back — the seat goes back to available. Without atomicity, you'd have a missing seat with no booking.

#### C — Consistency
The database always moves from one valid state to another valid state. All constraints must be satisfied.

**Real example:** Your `employees` table has a constraint that `salary > 0`. If you try to set a salary to -5000, the transaction fails and rolls back. The database stays consistent.

#### I — Isolation
Concurrent transactions don't interfere with each other. It's as if they run sequentially.

**Real example:** Two users both trying to buy the last concert ticket simultaneously. Isolation ensures only one succeeds — the other gets an error, not a double booking.

**Isolation levels in PostgreSQL:**
```sql
-- Set isolation level for a transaction
BEGIN ISOLATION LEVEL SERIALIZABLE;

-- Levels from weakest to strongest:
-- READ UNCOMMITTED — can read dirty (uncommitted) data (PostgreSQL treats as READ COMMITTED)
-- READ COMMITTED (default) — only reads committed data
-- REPEATABLE READ — same query always returns same result within transaction
-- SERIALIZABLE — full isolation, transactions appear to run one at a time
```

#### D — Durability
Once a transaction commits, it stays committed — even if the server crashes immediately after.

**Real example:** User completes a purchase. The server crashes 0.1 seconds later. When the server restarts, the purchase is still in the database. The WAL (Write-Ahead Log) ensures this.

---

## 6. Database Normalization

Normalization is the process of organizing tables to reduce data redundancy and improve data integrity.

### 1NF — First Normal Form

**Rule:** Every column contains atomic (indivisible) values. No repeating groups.

```sql
-- ❌ Violates 1NF — tags are not atomic (multiple values in one cell)
CREATE TABLE posts_bad (
    id    INT,
    title TEXT,
    tags  TEXT   -- "python, django, api" — bad!
);

-- ✅ 1NF compliant — use a separate table
CREATE TABLE posts (
    id    UUID PRIMARY KEY,
    title TEXT
);
CREATE TABLE post_tags (
    post_id UUID REFERENCES posts(id),
    tag     TEXT,
    PRIMARY KEY (post_id, tag)
);
```

### 2NF — Second Normal Form

**Rule:** Must be in 1NF, and every non-key column must depend on the ENTIRE primary key (no partial dependencies). Only relevant when primary key is composite.

```sql
-- ❌ Violates 2NF — student_name depends only on student_id, not on (student_id, course_id)
CREATE TABLE enrollments_bad (
    student_id   UUID,
    course_id    UUID,
    student_name TEXT,   -- Depends only on student_id!
    grade        CHAR(2),
    PRIMARY KEY (student_id, course_id)
);

-- ✅ 2NF compliant — separate the partial dependency
CREATE TABLE students (
    id   UUID PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE enrollments (
    student_id UUID REFERENCES students(id),
    course_id  UUID REFERENCES courses(id),
    grade      CHAR(2),
    PRIMARY KEY (student_id, course_id)
);
```

### 3NF — Third Normal Form

**Rule:** Must be in 2NF, and no non-key column depends on another non-key column (no transitive dependencies).

```sql
-- ❌ Violates 3NF — zip_code → city → state (city depends on zip, not on user_id)
CREATE TABLE users_bad (
    id       UUID PRIMARY KEY,
    name     TEXT,
    zip_code VARCHAR(10),
    city     TEXT,    -- Determined by zip_code, not by user id!
    state    VARCHAR(2)
);

-- ✅ 3NF compliant
CREATE TABLE zip_codes (
    zip_code VARCHAR(10) PRIMARY KEY,
    city     TEXT NOT NULL,
    state    VARCHAR(2) NOT NULL
);
CREATE TABLE users (
    id       UUID PRIMARY KEY,
    name     TEXT,
    zip_code VARCHAR(10) REFERENCES zip_codes(zip_code)
);
```

### When to Denormalize

Normalization is not always optimal for performance. In read-heavy systems, denormalization (intentionally introducing redundancy) can dramatically speed up queries.

```sql
-- Normalized: Need 3 JOINs to get comment with author and post info
SELECT c.content, u.username, p.title
FROM comments c
JOIN users u ON c.author_id = u.id
JOIN posts p ON c.post_id = p.id
WHERE c.id = $1;

-- Denormalized: Cache author_username directly in comments
ALTER TABLE comments ADD COLUMN author_username VARCHAR(50);
-- Now this query needs no JOIN:
SELECT content, author_username FROM comments WHERE id = $1;
-- Trade-off: when user changes username, must update all their comments!
```

**Denormalize when:**
- The normalized query is too slow and indexes don't help
- The denormalized column rarely changes
- The performance gain is measurable and significant

---

## 7. SQLAlchemy with FastAPI

SQLAlchemy is Python's most popular ORM. We use the async version with FastAPI.

### Installation

```bash
pip install sqlalchemy asyncpg alembic
# For sync scripts: pip install psycopg2-binary
```

### Why Async?

FastAPI is async. If your database calls are synchronous, they block the event loop — meaning while one request is waiting for the database, NO other request can be processed. With async SQLAlchemy, the event loop can handle other requests while waiting for the database.

```
Sync:  req1 → wait DB → respond | req2 → wait DB → respond (sequential)
Async: req1 → wait DB ─────────────────────────────────┐ respond
                  ↓ yields control                      ↑
              req2 → wait DB ────────────────┐ respond  |
                          ↓ yields control   ↑          |
                      req3 → wait DB ─┐ respond         |
```

### Engine and Session Setup

```python
# database.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

DATABASE_URL = "postgresql+asyncpg://user:password@localhost:5432/mydb"

# Engine: the core connection to PostgreSQL
engine = create_async_engine(
    DATABASE_URL,
    echo=True,          # Log all SQL (disable in production)
    pool_size=10,       # Keep 10 connections ready
    max_overflow=20,    # Allow 20 extra connections at peak
)

# Session factory: creates database sessions
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,   # Keep objects usable after commit
    autocommit=False,
    autoflush=False,
)

# Base class for all models
class Base(DeclarativeBase):
    pass
```

### Defining Models

```python
# models.py
import uuid
from datetime import datetime
from sqlalchemy import String, Boolean, Text, ForeignKey, Integer, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from database import Base

class User(Base):
    __tablename__ = "users"

    # mapped_column with Mapped[type] gives type hints
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    # Relationship: one user has many posts
    posts: Mapped[list["Post"]] = relationship("Post", back_populates="author")

class Post(Base):
    __tablename__ = "posts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)
    view_count: Mapped[int] = mapped_column(Integer, default=0)
    author_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    # Relationship back to user
    author: Mapped["User"] = relationship("User", back_populates="posts")
    comments: Mapped[list["Comment"]] = relationship("Comment", back_populates="post")
```

### FastAPI Dependency

```python
# In database.py
from typing import AsyncGenerator
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that provides a database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
```

### CRUD with SQLAlchemy ORM

```python
# routes/users.py
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database import get_db
from models import User

router = APIRouter(prefix="/users", tags=["users"])

# CREATE
@router.post("/")
async def create_user(email: str, username: str, db: AsyncSession = Depends(get_db)):
    # Check for duplicates
    result = await db.execute(select(User).where(User.email == email))
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    new_user = User(email=email, username=username, password_hash="temp")
    db.add(new_user)
    await db.flush()       # Send to DB but don't commit yet (allows getting id)
    await db.refresh(new_user)  # Reload from DB to get default values
    return new_user

# READ one
@router.get("/{user_id}")
async def get_user(user_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

# READ many with filtering
@router.get("/")
async def list_users(
    skip: int = 0,
    limit: int = 20,
    is_active: bool = True,
    db: AsyncSession = Depends(get_db)
):
    query = select(User).where(User.is_active == is_active)
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()

# UPDATE
@router.patch("/{user_id}")
async def update_user(user_id: UUID, full_name: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.full_name = full_name
    user.updated_at = datetime.utcnow()
    await db.flush()
    await db.refresh(user)
    return user

# DELETE
@router.delete("/{user_id}")
async def delete_user(user_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    await db.delete(user)
    return {"message": "User deleted"}
```

### Raw SQL with SQLAlchemy

```python
from sqlalchemy import text

async def get_post_stats(post_id: UUID, db: AsyncSession) -> dict:
    """Get detailed stats for a post using raw SQL."""
    query = text("""
        SELECT
            p.id,
            p.title,
            COUNT(DISTINCT c.id) AS comment_count,
            COUNT(DISTINCT pl.user_id) AS like_count,
            p.view_count
        FROM posts p
        LEFT JOIN comments c ON c.post_id = p.id AND c.is_approved = TRUE
        LEFT JOIN post_likes pl ON pl.post_id = p.id
        WHERE p.id = :post_id
        GROUP BY p.id, p.title, p.view_count
    """)
    result = await db.execute(query, {"post_id": str(post_id)})
    row = result.mappings().first()
    if not row:
        return {}
    return dict(row)
```

---

## 8. Alembic Migrations

Migrations are version-controlled changes to your database schema. Instead of manually running SQL, you write migration scripts that can be applied and rolled back.

### Why Migrations Matter

Without migrations:
- How do you update the production database schema when you deploy?
- How does a new developer set up their local database?
- How do you roll back a schema change that caused a bug?

With Alembic: every schema change is tracked, reproducible, and reversible.

### Setup

```bash
# Install
pip install alembic

# Initialize Alembic in your project
alembic init alembic

# This creates:
# alembic/
#   env.py           ← Configuration
#   versions/        ← Migration files live here
#   script.py.mako   ← Template for new migrations
# alembic.ini        ← Main config file
```

### Configure alembic.ini

```ini
# alembic.ini
[alembic]
script_location = alembic
sqlalchemy.url = postgresql+psycopg2://user:password@localhost/mydb
# For async, set this in env.py instead
```

### Configure env.py

```python
# alembic/env.py
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context
import sys
import os

# Make sure app is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from database import Base
from models import User, Post, Comment  # Import all models so Alembic can see them

config = context.config
fileConfig(config.config_file_name)

target_metadata = Base.metadata  # Tells Alembic what tables to look for

def run_migrations_online():
    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,        # Detect column type changes
            compare_server_default=True  # Detect default value changes
        )
        with context.begin_transaction():
            context.run_migrations()

run_migrations_online()
```

### Creating and Running Migrations

```bash
# Auto-generate migration by comparing models to current DB state
alembic revision --autogenerate -m "create users and posts tables"

# This creates: alembic/versions/abc123_create_users_and_posts_tables.py
```

The generated file looks like:

```python
# alembic/versions/abc123_create_users_and_posts.py
"""create users and posts tables

Revision ID: abc123
Revises:
Create Date: 2024-01-15 10:30:00
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = 'abc123'
down_revision = None  # First migration

def upgrade() -> None:
    """Forward migration — creates the tables."""
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('username', sa.String(50), nullable=False),
        sa.Column('password_hash', sa.Text(), nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.UniqueConstraint('email', name='uq_users_email'),
        sa.UniqueConstraint('username', name='uq_users_username'),
    )

def downgrade() -> None:
    """Reverse migration — drops the tables."""
    op.drop_table('users')
```

### Running Migrations

```bash
# Apply all pending migrations
alembic upgrade head

# Apply a specific number of migrations
alembic upgrade +2  # Apply next 2 migrations

# Roll back one migration
alembic downgrade -1

# Roll back to a specific revision
alembic downgrade abc123

# See current state
alembic current

# See migration history
alembic history --verbose

# Add a column to existing table
alembic revision --autogenerate -m "add avatar_url to users"
```

### Migration for Schema Changes

```python
# Example: adding a column with a default value
def upgrade() -> None:
    op.add_column(
        'users',
        sa.Column('avatar_url', sa.Text(), nullable=True)
    )

def downgrade() -> None:
    op.drop_column('users', 'avatar_url')

# Example: creating an index
def upgrade() -> None:
    op.create_index(
        'idx_posts_author_id',
        'posts',
        ['author_id'],
    )

def downgrade() -> None:
    op.drop_index('idx_posts_author_id', 'posts')
```

### Migration Best Practices

1. **Never edit a migration that has been applied to any shared database** (especially production). Create a new migration instead.

2. **Keep migrations small and focused.** One logical change per migration.

3. **Test both upgrade AND downgrade** before applying to production.

4. **Data migrations** (moving/transforming data) should be done in a separate migration from schema changes.

5. **Add NOT NULL columns carefully** in production:
```python
# Safe way to add a NOT NULL column with a default
def upgrade() -> None:
    # Step 1: Add nullable column
    op.add_column('posts', sa.Column('word_count', sa.Integer(), nullable=True))
    # Step 2: Fill in existing data
    op.execute("UPDATE posts SET word_count = array_length(regexp_split_to_array(content, ' '), 1)")
    # Step 3: Make NOT NULL
    op.alter_column('posts', 'word_count', nullable=False)
```

6. **Include migration in deployment pipeline.** Run `alembic upgrade head` as part of your deployment script.
