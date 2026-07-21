# 🟢 Easy — SQL Fundamentals

> **Target:** Understand relational databases from scratch and write confident SQL queries.
> **Time estimate:** 4–6 hours
> **Practice project:** Build the schema for a simple blog system

---

## Table of Contents

1. [What Is a Database?](#1-what-is-a-database)
2. [Tables, Rows, and Columns](#2-tables-rows-and-columns)
3. [Primary Keys](#3-primary-keys)
4. [Foreign Keys](#4-foreign-keys)
5. [Constraints](#5-constraints)
6. [SQL Data Types](#6-sql-data-types)
7. [CREATE TABLE](#7-create-table)
8. [INSERT INTO](#8-insert-into)
9. [SELECT Queries](#9-select-queries)
10. [UPDATE](#10-update)
11. [DELETE](#11-delete)
12. [Relationships](#12-relationships)
13. [JOINs](#13-joins)
14. [Complete Blog System Example](#14-complete-blog-system-example)
15. [Practice Exercises](#15-practice-exercises)

---

## 1. What Is a Database?

Think of a database as a super-powered spreadsheet application that:
- Can store billions of rows without slowing down
- Lets multiple users read and write simultaneously without corrupting data
- Enforces rules (you can't insert a duplicate email)
- Can answer complex questions across multiple "sheets" instantly

**The spreadsheet analogy:**

```
Google Sheets                    PostgreSQL
─────────────────────────────────────────────
Spreadsheet file          →      Database
Individual sheet tab      →      Table
Column header             →      Column (with data type!)
Row of data               →      Row / Record / Tuple
Sheet with formulas       →      View
```

The key difference: in a spreadsheet, any cell can contain anything. In a database, each column has a **strict data type** and **rules**. You cannot put "hello" in an integer column. This strictness is a feature, not a bug — it prevents bad data from entering your system.

---

## 2. Tables, Rows, and Columns

A **table** is a collection of related data organized into rows and columns.

```
Table: users
┌─────┬──────────────────┬──────────────────┬────────────┬────────────┐
│ id  │ email            │ username         │ is_active  │ created_at │
├─────┼──────────────────┼──────────────────┼────────────┼────────────┤
│  1  │ alice@email.com  │ alice            │ true       │ 2024-01-15 │  ← Row/Record
│  2  │ bob@email.com    │ bob_codes        │ true       │ 2024-01-16 │
│  3  │ carol@email.com  │ carol_dev        │ false      │ 2024-01-17 │
└─────┴──────────────────┴──────────────────┴────────────┴────────────┘
   ↑            ↑                  ↑               ↑            ↑
 Column      Column             Column          Column       Column
```

Key vocabulary:
- **Schema** — the overall structure (which tables exist, which columns they have)
- **Record/Row/Tuple** — one item in the table (one user, one post, etc.)
- **Field/Column/Attribute** — a piece of data about every record
- **Value** — the data in a specific row + column intersection

---

## 3. Primary Keys

Every table needs a **Primary Key (PK)** — a column (or combination of columns) that **uniquely identifies** every row.

Think of it like a social security number for each row. No two rows can have the same primary key, and a primary key can never be NULL.

### Why Every Table Needs One

Without a primary key, you can't reliably reference a specific row. Imagine trying to delete "the user named Bob" when you have 3 users named Bob.

### Option 1: Auto-Increment Integer

```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,  -- PostgreSQL auto-increment
    email TEXT NOT NULL
);

-- Rows get ids: 1, 2, 3, 4, 5...
```

**Pros:**
- Simple, small (4 or 8 bytes)
- Easy to understand and debug
- Slightly faster for indexed lookups

**Cons:**
- Exposes business data (competitor can see you have 847 users)
- Difficult to merge databases (IDs will conflict)
- Predictable — security risk in some systems

### Option 2: UUID (Universally Unique Identifier)

```sql
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";  -- Enable UUID functions

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email TEXT NOT NULL
);

-- Rows get ids like: 550e8400-e29b-41d4-a716-446655440000
```

**Pros:**
- Globally unique — safe to merge databases
- Non-sequential — doesn't expose business info
- Can be generated on the client before inserting
- Safer for public-facing APIs

**Cons:**
- Larger (16 bytes vs 4)
- Less human-readable when debugging
- Slightly slower inserts due to index fragmentation

> **Recommendation for this bootcamp:** Use UUID for all entities that are exposed via API (users, posts, orders). Use SERIAL for internal junction/mapping tables.

---

## 4. Foreign Keys

A **Foreign Key (FK)** is a column in one table that references the **Primary Key** of another table. It creates a relationship between tables.

```
users table                    posts table
┌──────┬────────────┐         ┌──────┬───────────┬─────────────┐
│  id  │  email     │         │  id  │  title    │  user_id    │
├──────┼────────────┤         ├──────┼───────────┼─────────────┤
│  1   │ alice@...  │◄──────┐ │  1   │ "Hello"   │     1       │
│  2   │ bob@...    │       └─┤  2   │ "FastAPI" │     1       │ Alice has 2 posts
└──────┴────────────┘         │  3   │ "SQL"     │     2       │ Bob has 1 post
                              └──────┴───────────┴─────────────┘
                                                        ↑
                                                Foreign Key → users.id
```

```sql
CREATE TABLE posts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title TEXT NOT NULL,
    content TEXT,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE
    --                    ↑ foreign key          ↑ what happens when user is deleted
);
```

### ON DELETE Options

| Option | Behavior |
|--------|---------|
| `CASCADE` | Delete posts when user is deleted |
| `SET NULL` | Set `user_id = NULL` when user is deleted |
| `RESTRICT` | Prevent deleting user if they have posts |
| `NO ACTION` | Same as RESTRICT (default) |

---

## 5. Constraints

Constraints are rules enforced at the database level. They run **before** data is stored, preventing bad data from ever getting in.

```sql
CREATE TABLE employees (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- NOT NULL: this column must always have a value
    email       VARCHAR(255) NOT NULL,
    first_name  TEXT NOT NULL,
    last_name   TEXT NOT NULL,
    
    -- UNIQUE: no two rows can have the same value in this column
    employee_id VARCHAR(20) UNIQUE NOT NULL,
    
    -- CHECK: value must satisfy this condition
    age         INT CHECK (age >= 18 AND age <= 100),
    salary      DECIMAL(10, 2) CHECK (salary > 0),
    
    -- DEFAULT: value to use if none is provided
    is_active   BOOLEAN DEFAULT TRUE,
    created_at  TIMESTAMP DEFAULT NOW(),
    
    -- UNIQUE constraint can span multiple columns
    CONSTRAINT unique_email_per_company UNIQUE (email, company_id)
);
```

Why enforce constraints at the database level instead of just in Python?

1. **Multiple entry points** — your FastAPI app, an admin script, a batch import, a BI tool — all go through the same database. Only the database can enforce rules for ALL of them.
2. **Performance** — database-level constraints are much faster than application-level checks.
3. **Reliability** — Python validation can have bugs. Database constraints never run buggy code.

---

## 6. SQL Data Types

PostgreSQL supports many data types. Here are the ones you'll use most:

```sql
-- Integers
id          INT             -- 4 bytes, -2B to +2B
big_id      BIGINT          -- 8 bytes, huge range (use for large tables)
small_num   SMALLINT        -- 2 bytes, -32K to +32K

-- Exact numbers (money, quantities)
price       DECIMAL(10, 2)  -- 10 total digits, 2 after decimal. "10.2" means 99999999.99 max
quantity    NUMERIC(5, 0)   -- Same as DECIMAL

-- Floating point (scientific calculations, NOT money)
lat         FLOAT           -- Imprecise! Never use for money
lng         DOUBLE PRECISION

-- Strings
name        VARCHAR(100)    -- Max 100 characters (enforced)
bio         TEXT            -- Unlimited length (no limit)
code        CHAR(6)         -- Exactly 6 characters, padded with spaces

-- Booleans
is_active   BOOLEAN         -- true / false / NULL

-- Dates and Times
birth_date  DATE            -- 2024-01-15
login_time  TIME            -- 14:30:00
created_at  TIMESTAMP       -- 2024-01-15 14:30:00 (no timezone)
updated_at  TIMESTAMPTZ     -- 2024-01-15 14:30:00+05:30 (with timezone, RECOMMENDED)

-- UUID
id          UUID            -- 550e8400-e29b-41d4-a716-446655440000

-- JSON (powerful PostgreSQL feature)
metadata    JSONB           -- Binary JSON, indexed and queryable (prefer over JSON)
config      JSON            -- Text JSON, not indexed

-- Arrays
tags        TEXT[]          -- Array of text values
scores      INT[]           -- Array of integers

-- Enums
status      TEXT CHECK (status IN ('active', 'inactive', 'pending'))
-- Or define a proper enum type:
-- CREATE TYPE user_status AS ENUM ('active', 'inactive', 'pending');
```

> **Money rule:** NEVER store money as FLOAT or DOUBLE PRECISION. Floating-point arithmetic has rounding errors. Use DECIMAL/NUMERIC always.

---

## 7. CREATE TABLE

```sql
-- Basic syntax
CREATE TABLE table_name (
    column_name  data_type  constraints,
    column_name  data_type  constraints,
    ...
    table_level_constraints
);
```

### Real Example: Blog System Tables

```sql
-- Enable UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Users table
CREATE TABLE users (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email       VARCHAR(255) UNIQUE NOT NULL,
    username    VARCHAR(50) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,          -- NEVER store plain text!
    full_name   VARCHAR(100),
    bio         TEXT,
    avatar_url  TEXT,
    is_active   BOOLEAN DEFAULT TRUE,
    is_verified BOOLEAN DEFAULT FALSE,
    created_at  TIMESTAMPTZ DEFAULT NOW(),
    updated_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Categories table
CREATE TABLE categories (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name        VARCHAR(100) UNIQUE NOT NULL,
    slug        VARCHAR(100) UNIQUE NOT NULL,  -- URL-friendly name
    description TEXT,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Posts table
CREATE TABLE posts (
    id           UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title        VARCHAR(300) NOT NULL,
    slug         VARCHAR(300) UNIQUE NOT NULL,
    content      TEXT NOT NULL,
    excerpt      TEXT,
    is_published BOOLEAN DEFAULT FALSE,
    view_count   INT DEFAULT 0 CHECK (view_count >= 0),
    author_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id  UUID REFERENCES categories(id) ON DELETE SET NULL,
    published_at TIMESTAMPTZ,
    created_at   TIMESTAMPTZ DEFAULT NOW(),
    updated_at   TIMESTAMPTZ DEFAULT NOW()
);

-- Comments table
CREATE TABLE comments (
    id         UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    content    TEXT NOT NULL,
    is_approved BOOLEAN DEFAULT FALSE,
    post_id    UUID NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    author_id  UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    parent_id  UUID REFERENCES comments(id) ON DELETE CASCADE,  -- For nested comments
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Tags table
CREATE TABLE tags (
    id   UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(50) UNIQUE NOT NULL,
    slug VARCHAR(50) UNIQUE NOT NULL
);

-- post_tags junction table (Many-to-Many: posts ↔ tags)
CREATE TABLE post_tags (
    post_id UUID NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    tag_id  UUID NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (post_id, tag_id)  -- Composite primary key
);
```

---

## 8. INSERT INTO

```sql
-- Insert a single row
INSERT INTO users (email, username, password_hash, full_name)
VALUES ('alice@example.com', 'alice', '$2b$12$...hashed...', 'Alice Smith');

-- Insert multiple rows at once (more efficient than multiple single inserts)
INSERT INTO categories (name, slug, description) VALUES
    ('Technology', 'technology', 'Tech news and tutorials'),
    ('Design', 'design', 'UI/UX and visual design'),
    ('Business', 'business', 'Entrepreneurship and finance');

-- Insert and get the generated ID back
INSERT INTO users (email, username, password_hash)
VALUES ('bob@example.com', 'bob_codes', '$2b$12$...hash...')
RETURNING id, created_at;  -- Returns the inserted row's id and created_at

-- Insert or update (UPSERT) — very useful for sync operations
INSERT INTO users (email, username, password_hash)
VALUES ('alice@example.com', 'alice_updated', '$2b$12$...newhash...')
ON CONFLICT (email)                     -- If email already exists...
DO UPDATE SET                           -- ...then update instead
    username = EXCLUDED.username,       -- EXCLUDED refers to the row we tried to insert
    updated_at = NOW();
```

---

## 9. SELECT Queries

SELECT is the most important SQL command. Master it thoroughly.

```sql
-- Select all columns (avoid in production — always specify columns you need)
SELECT * FROM users;

-- Select specific columns (always do this in production)
SELECT id, email, username, created_at FROM users;

-- WHERE clause — filter rows
SELECT id, email, username FROM users
WHERE is_active = TRUE;

-- Multiple conditions
SELECT * FROM posts
WHERE is_published = TRUE
  AND author_id = '550e8400-e29b-41d4-a716-446655440000';

-- OR condition
SELECT * FROM users
WHERE email = 'alice@example.com'
   OR username = 'alice';

-- Pattern matching with LIKE
SELECT * FROM users
WHERE email LIKE '%@gmail.com';   -- ends with @gmail.com
-- % means "any characters", _ means "exactly one character"
-- ILIKE is case-insensitive LIKE

-- IN clause — check if value is in a list
SELECT * FROM posts
WHERE category_id IN (
    'uuid-1-here',
    'uuid-2-here',
    'uuid-3-here'
);

-- NOT IN
SELECT * FROM users
WHERE id NOT IN (SELECT user_id FROM banned_users);

-- IS NULL / IS NOT NULL (never use = NULL, it doesn't work!)
SELECT * FROM posts WHERE published_at IS NULL;      -- Draft posts
SELECT * FROM posts WHERE published_at IS NOT NULL;  -- Published posts

-- ORDER BY — sort results
SELECT * FROM posts
ORDER BY created_at DESC;  -- Newest first

SELECT * FROM users
ORDER BY last_name ASC, first_name ASC;  -- Multiple sort columns

-- LIMIT — max number of rows to return
SELECT * FROM posts
ORDER BY created_at DESC
LIMIT 10;  -- Get 10 most recent posts

-- OFFSET — skip rows (used for pagination)
SELECT * FROM posts
ORDER BY created_at DESC
LIMIT 10
OFFSET 20;  -- Skip first 20, get rows 21-30 (page 3)

-- DISTINCT — remove duplicates
SELECT DISTINCT category_id FROM posts;

-- COUNT rows
SELECT COUNT(*) FROM users;
SELECT COUNT(*) FROM users WHERE is_active = TRUE;

-- BETWEEN
SELECT * FROM posts
WHERE created_at BETWEEN '2024-01-01' AND '2024-12-31';

-- Aliasing columns
SELECT
    id,
    email,
    created_at AS joined_date,        -- Rename column in output
    UPPER(username) AS display_name    -- Transform and rename
FROM users;
```

### Comparison Operators

| Operator | Meaning |
|---------|---------|
| `=` | Equal |
| `!=` or `<>` | Not equal |
| `>` | Greater than |
| `<` | Less than |
| `>=` | Greater than or equal |
| `<=` | Less than or equal |
| `IS NULL` | Is null (NEVER use `= NULL`) |
| `IS NOT NULL` | Is not null |
| `LIKE` | Pattern match (case-sensitive) |
| `ILIKE` | Pattern match (case-insensitive) |
| `IN (...)` | Value is in list |
| `BETWEEN a AND b` | Inclusive range |

---

## 10. UPDATE

> ⚠️ **CRITICAL: Always use WHERE with UPDATE!** Running UPDATE without WHERE will update EVERY ROW in the table.

```sql
-- ❌ DANGEROUS — updates ALL users
UPDATE users SET is_active = FALSE;

-- ✅ CORRECT — updates only the specific user
UPDATE users
SET is_active = FALSE
WHERE id = '550e8400-e29b-41d4-a716-446655440000';

-- Update multiple columns at once
UPDATE users
SET
    full_name = 'Alice Johnson',
    bio = 'Software Engineer at Acme Corp',
    updated_at = NOW()
WHERE id = '550e8400-e29b-41d4-a716-446655440000';

-- Update based on a condition
UPDATE posts
SET is_published = TRUE, published_at = NOW()
WHERE author_id = 'some-uuid'
  AND created_at < NOW() - INTERVAL '7 days';

-- Increment a counter safely
UPDATE posts
SET view_count = view_count + 1
WHERE id = 'post-uuid-here';

-- Update and return the updated row
UPDATE users
SET updated_at = NOW(), full_name = 'New Name'
WHERE id = 'user-uuid'
RETURNING id, full_name, updated_at;
```

---

## 11. DELETE

> ⚠️ **CRITICAL: Always use WHERE with DELETE!** Running DELETE without WHERE will delete EVERY ROW in the table. This cannot be undone without a backup.

```sql
-- ❌ CATASTROPHIC — deletes all posts
DELETE FROM posts;

-- ✅ CORRECT — deletes only the specific post
DELETE FROM posts
WHERE id = '550e8400-e29b-41d4-a716-446655440000';

-- Delete with condition
DELETE FROM users
WHERE is_active = FALSE
  AND created_at < NOW() - INTERVAL '1 year';  -- Inactive for over a year

-- Delete and return deleted row info
DELETE FROM posts
WHERE id = 'post-uuid'
RETURNING id, title, author_id;

-- Soft delete (PREFERRED in production — see Phase 5 Advanced)
-- Instead of actually deleting, mark as deleted
UPDATE posts
SET deleted_at = NOW(), is_deleted = TRUE
WHERE id = 'post-uuid';
```

### DROP TABLE vs TRUNCATE vs DELETE

```sql
-- DELETE — removes specific rows, can be rolled back, WHERE applies
DELETE FROM posts WHERE id = 'uuid';

-- TRUNCATE — removes ALL rows instantly, much faster than DELETE, cannot filter
TRUNCATE TABLE posts;  -- ALL rows gone!

-- DROP TABLE — removes the entire table and all its data forever
DROP TABLE posts;          -- Fails if other tables reference this one
DROP TABLE IF EXISTS posts; -- No error if table doesn't exist
DROP TABLE posts CASCADE;   -- Also drops dependent objects (foreign keys, views)
```

> **DROP TABLE is the nuclear option.** In a production database, you should almost never do this. Use migrations to manage schema changes safely.

---

## 12. Relationships

Relationships define how tables connect to each other. Getting relationships right is the core skill of database design.

### One-to-One

Each row in Table A relates to exactly one row in Table B, and vice versa.

**Example:** `users` → `user_profiles`

```sql
CREATE TABLE users (
    id    UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email TEXT UNIQUE NOT NULL
);

CREATE TABLE user_profiles (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    --                ↑ UNIQUE enforces the one-to-one constraint
    bio         TEXT,
    website     TEXT,
    twitter     VARCHAR(100),
    linkedin    VARCHAR(100),
    avatar_url  TEXT
);
```

The `UNIQUE` constraint on `user_id` is what makes it one-to-one. Without it, one user could have many profiles (one-to-many).

### One-to-Many

The most common relationship. One row in Table A can relate to many rows in Table B.

**Examples:**
- One user → many posts
- One department → many employees  
- One order → many order items
- One parent comment → many child comments

```sql
CREATE TABLE users (
    id    UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email TEXT UNIQUE NOT NULL
);

CREATE TABLE posts (
    id        UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title     TEXT NOT NULL,
    author_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE
    --                      ↑ foreign key creates the relationship
    -- No UNIQUE here — one user can have many posts
);
```

Rule: the foreign key goes on the "many" side. Each post knows which user it belongs to.

### Many-to-Many

Each row in Table A can relate to many rows in Table B, and each row in Table B can relate to many rows in Table A.

**Examples:**
- Students ↔ Courses (one student takes many courses, one course has many students)
- Posts ↔ Tags (one post has many tags, one tag applies to many posts)
- Employees ↔ Projects (one employee works on many projects, one project has many employees)

You cannot represent Many-to-Many with just two tables. You need a **junction table** (also called association table, bridge table, or pivot table).

```sql
CREATE TABLE students (
    id   UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL
);

CREATE TABLE courses (
    id    UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title TEXT NOT NULL
);

-- Junction table: represents the enrollment relationship
CREATE TABLE enrollments (
    student_id  UUID NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    course_id   UUID NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    enrolled_at TIMESTAMPTZ DEFAULT NOW(),
    grade       CHAR(2),  -- Extra data about the relationship
    
    PRIMARY KEY (student_id, course_id)  -- Composite PK prevents duplicate enrollments
);
```

Query: "Which courses is Alice enrolled in?"
```sql
SELECT c.title, e.grade
FROM courses c
JOIN enrollments e ON c.id = e.course_id
JOIN students s ON e.student_id = s.id
WHERE s.name = 'Alice';
```

---

## 13. JOINs

JOINs combine rows from two or more tables based on a related column.

```
users                          posts
┌────┬──────────┐              ┌────┬──────────┬──────────┐
│ id │ email    │              │ id │ title    │ user_id  │
├────┼──────────┤              ├────┼──────────┼──────────┤
│  1 │ alice@.. │              │ A  │ "Post 1" │    1     │
│  2 │ bob@..   │              │ B  │ "Post 2" │    1     │
│  3 │ carol@.. │              │ C  │ "Post 3" │    2     │
└────┴──────────┘              └────┴──────────┴──────────┘
```

### INNER JOIN — Only matching rows

Returns rows where there is a match in BOTH tables. Carol (id=3) has no posts, so she won't appear.

```sql
SELECT u.email, p.title
FROM users u
INNER JOIN posts p ON u.id = p.user_id;

-- Result:
-- alice@.. | Post 1
-- alice@.. | Post 2
-- bob@..   | Post 3
-- (carol does NOT appear — no matching posts)
```

### LEFT JOIN — All rows from left table

Returns ALL rows from the left table, and matching rows from the right. If no match, right side columns are NULL.

```sql
SELECT u.email, p.title
FROM users u
LEFT JOIN posts p ON u.id = p.user_id;

-- Result:
-- alice@.. | Post 1
-- alice@.. | Post 2
-- bob@..   | Post 3
-- carol@.. | NULL      ← Carol appears, but no post title
```

Use LEFT JOIN when you want to keep all records from the left table even if they have no match.

### RIGHT JOIN — All rows from right table

Returns ALL rows from the right table, and matching rows from the left. Rarely used — you can always rewrite as a LEFT JOIN by swapping table order.

```sql
SELECT u.email, p.title
FROM users u
RIGHT JOIN posts p ON u.id = p.user_id;

-- Result:
-- alice@.. | Post 1
-- alice@.. | Post 2
-- bob@..   | Post 3
-- (carol does NOT appear — only ALL posts are kept)
```

### FULL OUTER JOIN — All rows from both tables

Returns all rows from both tables. NULL fills in for missing matches on either side.

```sql
SELECT u.email, p.title
FROM users u
FULL OUTER JOIN posts p ON u.id = p.user_id;

-- Result:
-- alice@.. | Post 1
-- alice@.. | Post 2
-- bob@..   | Post 3
-- carol@.. | NULL      ← user with no posts
-- NULL     | Post 4    ← orphaned post (if any — shouldn't happen with FK constraints)
```

### Self JOIN — Joining a table to itself

Useful for hierarchical data like org charts, categories with parents, or comment threads.

```sql
-- employees table with a manager_id that references the same table
CREATE TABLE employees (
    id         UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name       TEXT NOT NULL,
    manager_id UUID REFERENCES employees(id)  -- Self-referential FK
);

-- Find each employee and their manager's name
SELECT
    e.name AS employee_name,
    m.name AS manager_name
FROM employees e
LEFT JOIN employees m ON e.manager_id = m.id;
-- LEFT JOIN because the CEO has no manager (manager_id IS NULL)
```

### Multiple JOINs

```sql
-- Get posts with author info and comment count
SELECT
    p.id,
    p.title,
    u.username AS author,
    u.email AS author_email,
    c.name AS category,
    COUNT(cm.id) AS comment_count
FROM posts p
INNER JOIN users u ON p.author_id = u.id
LEFT JOIN categories c ON p.category_id = c.id
LEFT JOIN comments cm ON cm.post_id = p.id
WHERE p.is_published = TRUE
GROUP BY p.id, p.title, u.username, u.email, c.name
ORDER BY p.created_at DESC;
```

---

## 14. Complete Blog System Example

Let's put everything together with a complete, working schema for a blog system.

```sql
-- ==========================================
-- BLOG SYSTEM COMPLETE SCHEMA
-- ==========================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Users
CREATE TABLE users (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email         VARCHAR(255) UNIQUE NOT NULL,
    username      VARCHAR(50) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    full_name     VARCHAR(100),
    bio           TEXT,
    avatar_url    TEXT,
    is_active     BOOLEAN DEFAULT TRUE,
    is_verified   BOOLEAN DEFAULT FALSE,
    created_at    TIMESTAMPTZ DEFAULT NOW(),
    updated_at    TIMESTAMPTZ DEFAULT NOW()
);

-- Categories
CREATE TABLE categories (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name        VARCHAR(100) UNIQUE NOT NULL,
    slug        VARCHAR(100) UNIQUE NOT NULL,
    description TEXT
);

-- Posts
CREATE TABLE posts (
    id           UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title        VARCHAR(300) NOT NULL,
    slug         VARCHAR(300) UNIQUE NOT NULL,
    content      TEXT NOT NULL,
    excerpt      TEXT,
    is_published BOOLEAN DEFAULT FALSE,
    view_count   INT DEFAULT 0,
    author_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id  UUID REFERENCES categories(id) ON DELETE SET NULL,
    published_at TIMESTAMPTZ,
    created_at   TIMESTAMPTZ DEFAULT NOW(),
    updated_at   TIMESTAMPTZ DEFAULT NOW()
);

-- Tags
CREATE TABLE tags (
    id   UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(50) UNIQUE NOT NULL,
    slug VARCHAR(50) UNIQUE NOT NULL
);

-- Post-Tag junction
CREATE TABLE post_tags (
    post_id UUID NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    tag_id  UUID NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (post_id, tag_id)
);

-- Comments (supports nesting via parent_id)
CREATE TABLE comments (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    content     TEXT NOT NULL,
    is_approved BOOLEAN DEFAULT FALSE,
    post_id     UUID NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    author_id   UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    parent_id   UUID REFERENCES comments(id) ON DELETE CASCADE,
    created_at  TIMESTAMPTZ DEFAULT NOW(),
    updated_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Post likes
CREATE TABLE post_likes (
    user_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    post_id    UUID NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (user_id, post_id)
);

-- Indexes for performance
CREATE INDEX idx_posts_author_id ON posts(author_id);
CREATE INDEX idx_posts_category_id ON posts(category_id);
CREATE INDEX idx_posts_published_at ON posts(published_at) WHERE is_published = TRUE;
CREATE INDEX idx_comments_post_id ON comments(post_id);
CREATE INDEX idx_comments_author_id ON comments(author_id);
```

### Sample Queries

```sql
-- 1. Get published posts with author username and category name
SELECT
    p.id,
    p.title,
    p.slug,
    p.excerpt,
    p.published_at,
    p.view_count,
    u.username AS author_username,
    u.full_name AS author_name,
    c.name AS category_name
FROM posts p
JOIN users u ON p.author_id = u.id
LEFT JOIN categories c ON p.category_id = c.id
WHERE p.is_published = TRUE
ORDER BY p.published_at DESC
LIMIT 10;

-- 2. Get a post with all its tags
SELECT
    p.title,
    p.content,
    ARRAY_AGG(t.name) AS tags       -- Aggregate tags into an array
FROM posts p
LEFT JOIN post_tags pt ON p.id = pt.post_id
LEFT JOIN tags t ON pt.tag_id = t.id
WHERE p.slug = 'my-first-post'
GROUP BY p.id, p.title, p.content;

-- 3. Get top 5 authors by published post count
SELECT
    u.username,
    u.full_name,
    COUNT(p.id) AS post_count
FROM users u
LEFT JOIN posts p ON u.id = p.author_id AND p.is_published = TRUE
GROUP BY u.id, u.username, u.full_name
ORDER BY post_count DESC
LIMIT 5;

-- 4. Find posts that have no comments yet
SELECT p.id, p.title, p.published_at
FROM posts p
LEFT JOIN comments c ON p.id = c.post_id
WHERE p.is_published = TRUE
  AND c.id IS NULL     -- No matching comment found
ORDER BY p.published_at DESC;

-- 5. Get comment threads for a post (top-level comments only)
SELECT
    c.id,
    c.content,
    c.created_at,
    u.username AS author,
    COUNT(replies.id) AS reply_count
FROM comments c
JOIN users u ON c.author_id = u.id
LEFT JOIN comments replies ON replies.parent_id = c.id
WHERE c.post_id = 'post-uuid-here'
  AND c.parent_id IS NULL          -- Top-level only
  AND c.is_approved = TRUE
GROUP BY c.id, c.content, c.created_at, u.username
ORDER BY c.created_at ASC;
```

---

## 15. Practice Exercises

### Exercise 1: Schema Design
Design a schema for a **simple task management app** (like Trello simplified). You need to store:
- Users with email and name
- Boards (each user can have multiple boards)
- Lists within boards (e.g., "To Do", "In Progress", "Done")
- Cards within lists
- Card assignments (multiple users can be assigned to a card)

Draw the ER diagram and write the CREATE TABLE statements.

### Exercise 2: Write the Queries
Given the blog schema above, write SQL to:
1. Find all posts by a user with username 'alice'
2. Get all tags for a post with slug 'introduction-to-sql'
3. Count comments per post, show top 5 most commented posts
4. Find users who liked a post but never commented on it
5. Get all posts in category 'Technology' with more than 100 views

### Exercise 3: Spot the Bug
What's wrong with this SQL?

```sql
-- Bug 1
UPDATE users SET is_admin = TRUE;

-- Bug 2
SELECT * FROM users WHERE email = NULL;

-- Bug 3
DELETE FROM posts;

-- Bug 4 (subtle)
SELECT * FROM posts WHERE view_count = NULL OR view_count > 100;
```

### Answers to Exercise 3
1. Missing WHERE — updates ALL users to admin!
2. Should be `WHERE email IS NULL` — `= NULL` always returns false
3. Missing WHERE — deletes ALL posts!
4. The `view_count = NULL` check doesn't work — use `view_count IS NULL`
