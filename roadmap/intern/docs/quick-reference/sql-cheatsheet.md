# SQL Cheat Sheet — PostgreSQL Reference

> Everything you need for day-to-day SQL work. PostgreSQL-focused.

---

## Data Types

| Type | Use for | Example |
|---|---|---|
| `SERIAL` / `BIGSERIAL` | Auto-increment integer PK | `id SERIAL PRIMARY KEY` |
| `UUID` | Globally unique ID | `id UUID DEFAULT gen_random_uuid()` |
| `INTEGER` / `BIGINT` | Whole numbers | `age INTEGER` |
| `NUMERIC(10,2)` | Money/decimals | `price NUMERIC(10,2)` |
| `VARCHAR(n)` | Short text with limit | `name VARCHAR(255)` |
| `TEXT` | Unlimited text | `description TEXT` |
| `BOOLEAN` | True/false | `is_active BOOLEAN DEFAULT true` |
| `DATE` | Date only | `date_of_birth DATE` |
| `TIMESTAMP` | Date + time | `created_at TIMESTAMP DEFAULT NOW()` |
| `TIMESTAMPTZ` | Date + time + timezone | `created_at TIMESTAMPTZ DEFAULT NOW()` |
| `JSONB` | JSON with indexing | `metadata JSONB` |

---

## DDL — Creating Tables

```sql
CREATE TABLE users (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email       VARCHAR(255) NOT NULL UNIQUE,
    name        VARCHAR(255) NOT NULL,
    is_active   BOOLEAN NOT NULL DEFAULT true,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Foreign key
CREATE TABLE posts (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title       VARCHAR(500) NOT NULL,
    body        TEXT NOT NULL,
    author_id   UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Junction table (many-to-many)
CREATE TABLE user_roles (
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_id     UUID NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    assigned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, role_id)   -- composite primary key
);

-- Modifying tables
ALTER TABLE users ADD COLUMN phone VARCHAR(20);
ALTER TABLE users DROP COLUMN phone;
ALTER TABLE users ALTER COLUMN name SET NOT NULL;
ALTER TABLE users ADD CONSTRAINT unique_phone UNIQUE (phone);

DROP TABLE users;                  -- delete table
DROP TABLE users CASCADE;          -- delete table + all dependent objects
TRUNCATE TABLE users;              -- delete all rows, keep structure
```

---

## DML — CRUD Operations

### INSERT

```sql
-- Single row
INSERT INTO users (email, name) VALUES ('alice@example.com', 'Alice');

-- Multiple rows
INSERT INTO users (email, name) VALUES
    ('bob@example.com', 'Bob'),
    ('carol@example.com', 'Carol');

-- Insert and return the created row
INSERT INTO users (email, name)
VALUES ('dave@example.com', 'Dave')
RETURNING *;

-- Insert or update on conflict (UPSERT)
INSERT INTO users (email, name)
VALUES ('alice@example.com', 'Alice Updated')
ON CONFLICT (email) DO UPDATE
    SET name = EXCLUDED.name,
        updated_at = NOW();
```

### SELECT

```sql
-- Basic
SELECT * FROM users;
SELECT id, email, name FROM users;

-- Filtering
SELECT * FROM users WHERE is_active = true;
SELECT * FROM users WHERE email = 'alice@example.com';
SELECT * FROM users WHERE created_at > NOW() - INTERVAL '7 days';
SELECT * FROM users WHERE name ILIKE '%alice%';   -- case-insensitive LIKE
SELECT * FROM users WHERE id IN ('uuid1', 'uuid2', 'uuid3');
SELECT * FROM users WHERE deleted_at IS NULL;

-- Ordering
SELECT * FROM users ORDER BY created_at DESC;
SELECT * FROM users ORDER BY name ASC, created_at DESC;

-- Limiting
SELECT * FROM users LIMIT 20 OFFSET 40;   -- page 3 of 20 per page

-- Aliases
SELECT u.id, u.email, d.name AS department_name
FROM users u
JOIN departments d ON u.department_id = d.id;

-- Distinct
SELECT DISTINCT department_id FROM users;

-- Count
SELECT COUNT(*) FROM users WHERE is_active = true;
SELECT COUNT(DISTINCT department_id) FROM users;
```

### UPDATE

```sql
-- Always use WHERE — never update without it!
UPDATE users
SET name = 'Alice Smith', updated_at = NOW()
WHERE id = 'uuid-here';

-- Update with RETURNING
UPDATE users
SET is_active = false
WHERE id = 'uuid-here'
RETURNING *;

-- Update based on another table
UPDATE users u
SET department_name = d.name
FROM departments d
WHERE u.department_id = d.id;
```

### DELETE

```sql
-- Always use WHERE — never delete without it!
DELETE FROM users WHERE id = 'uuid-here';

-- Delete with RETURNING
DELETE FROM users WHERE id = 'uuid-here' RETURNING *;

-- Soft delete (preferred in production)
UPDATE users
SET deleted_at = NOW()
WHERE id = 'uuid-here';
```

---

## JOINs

```sql
-- INNER JOIN — only rows that match in BOTH tables
SELECT u.name, p.title
FROM users u
INNER JOIN posts p ON p.author_id = u.id;

-- LEFT JOIN — all users, matching posts (or NULL if no posts)
SELECT u.name, COUNT(p.id) AS post_count
FROM users u
LEFT JOIN posts p ON p.author_id = u.id
GROUP BY u.id, u.name;

-- RIGHT JOIN — all posts (rarely used; flip table order and use LEFT JOIN)
SELECT u.name, p.title
FROM posts p
RIGHT JOIN users u ON p.author_id = u.id;

-- Multiple joins
SELECT u.name, p.title, c.body AS comment
FROM users u
JOIN posts p ON p.author_id = u.id
LEFT JOIN comments c ON c.post_id = p.id
WHERE u.is_active = true
ORDER BY p.created_at DESC;
```

---

## Aggregations

```sql
-- COUNT, SUM, AVG, MAX, MIN
SELECT
    department_id,
    COUNT(*)           AS total_employees,
    AVG(salary)        AS avg_salary,
    MAX(salary)        AS max_salary,
    MIN(salary)        AS min_salary
FROM employees
WHERE is_active = true
GROUP BY department_id
HAVING COUNT(*) > 5        -- filter AFTER grouping (vs WHERE which filters before)
ORDER BY total_employees DESC;
```

---

## Subqueries

```sql
-- Subquery in WHERE
SELECT * FROM users
WHERE id IN (
    SELECT author_id FROM posts WHERE created_at > NOW() - INTERVAL '30 days'
);

-- Subquery in FROM (derived table)
SELECT dept_name, avg_salary
FROM (
    SELECT d.name AS dept_name, AVG(e.salary) AS avg_salary
    FROM employees e
    JOIN departments d ON e.department_id = d.id
    GROUP BY d.name
) dept_stats
WHERE avg_salary > 80000;

-- Correlated subquery (references outer query)
SELECT name, salary,
    (SELECT AVG(salary) FROM employees e2 WHERE e2.department_id = e1.department_id) AS dept_avg
FROM employees e1;
```

---

## CTEs (Common Table Expressions)

```sql
-- Simple CTE
WITH active_users AS (
    SELECT * FROM users WHERE is_active = true AND deleted_at IS NULL
),
recent_posts AS (
    SELECT * FROM posts WHERE created_at > NOW() - INTERVAL '30 days'
)
SELECT au.name, COUNT(rp.id) AS recent_posts
FROM active_users au
LEFT JOIN recent_posts rp ON rp.author_id = au.id
GROUP BY au.id, au.name;

-- Recursive CTE (for hierarchical data — org chart, categories)
WITH RECURSIVE org_hierarchy AS (
    -- Anchor: start with the CEO (no manager)
    SELECT id, name, manager_id, 0 AS depth
    FROM employees
    WHERE manager_id IS NULL

    UNION ALL

    -- Recursive: add direct reports
    SELECT e.id, e.name, e.manager_id, oh.depth + 1
    FROM employees e
    JOIN org_hierarchy oh ON e.manager_id = oh.id
)
SELECT * FROM org_hierarchy ORDER BY depth, name;
```

---

## Window Functions

```sql
-- ROW_NUMBER — unique rank within partition
SELECT
    id, name, department_id, salary,
    ROW_NUMBER() OVER (PARTITION BY department_id ORDER BY salary DESC) AS rank_in_dept
FROM employees;

-- RANK — same values get same rank, gaps in sequence
-- DENSE_RANK — same values get same rank, no gaps

-- Running total
SELECT
    id, amount, created_at,
    SUM(amount) OVER (ORDER BY created_at) AS running_total
FROM orders;

-- LAG / LEAD — previous/next row's value
SELECT
    id, salary,
    LAG(salary) OVER (ORDER BY hire_date) AS previous_salary,
    LEAD(salary) OVER (ORDER BY hire_date) AS next_salary,
    salary - LAG(salary) OVER (ORDER BY hire_date) AS salary_increase
FROM employees;

-- NTILE — divide into N buckets
SELECT name, salary,
    NTILE(4) OVER (ORDER BY salary) AS quartile
FROM employees;
```

---

## Indexes

```sql
-- Basic index (speeds up WHERE on this column)
CREATE INDEX idx_users_email ON users (email);

-- Unique index (also enforces uniqueness)
CREATE UNIQUE INDEX idx_users_email_unique ON users (email);

-- Composite index (for queries filtering on multiple columns)
CREATE INDEX idx_posts_author_created ON posts (author_id, created_at DESC);

-- Partial index (only index rows that meet a condition — smaller, faster)
CREATE INDEX idx_active_users ON users (email) WHERE is_active = true;

-- Check if index is being used
EXPLAIN ANALYZE SELECT * FROM users WHERE email = 'alice@example.com';

-- Drop index
DROP INDEX idx_users_email;
```

**When to add indexes:**
- Foreign key columns (ALWAYS)
- Columns in WHERE clauses
- Columns in ORDER BY for paginated queries
- Columns with high cardinality (many distinct values)

**When NOT to add indexes:**
- Boolean columns (low cardinality — doesn't help much)
- Columns rarely queried
- Tables with very few rows

---

## Transactions

```sql
BEGIN;                              -- Start transaction

INSERT INTO accounts (user_id, balance) VALUES ('uuid1', 1000);
UPDATE accounts SET balance = balance - 100 WHERE user_id = 'uuid1';
UPDATE accounts SET balance = balance + 100 WHERE user_id = 'uuid2';

COMMIT;                             -- Persist changes

-- Or if something went wrong:
ROLLBACK;                           -- Undo everything since BEGIN

-- Savepoints (partial rollback)
BEGIN;
INSERT INTO orders ...;
SAVEPOINT after_order;
INSERT INTO order_items ...;        -- This might fail
ROLLBACK TO SAVEPOINT after_order;  -- Only rollback the items
COMMIT;                             -- Keep the order
```

---

## Useful Utilities

```sql
-- Current timestamp
SELECT NOW();
SELECT CURRENT_TIMESTAMP;

-- Formatting
SELECT TO_CHAR(created_at, 'YYYY-MM-DD HH24:MI:SS') FROM users;

-- String operations
SELECT UPPER(name), LOWER(email), LENGTH(name) FROM users;
SELECT CONCAT(first_name, ' ', last_name) AS full_name FROM users;
SELECT TRIM('  hello  ');
SELECT SUBSTRING(email, 1, POSITION('@' IN email) - 1) AS username FROM users;

-- Date operations
SELECT created_at, created_at + INTERVAL '7 days' AS expires_at FROM tokens;
SELECT AGE(NOW(), date_of_birth) AS age FROM users;
SELECT EXTRACT(YEAR FROM created_at) AS year FROM users;
SELECT DATE_TRUNC('month', created_at) AS month FROM users;

-- NULL handling
SELECT COALESCE(nickname, name, email) AS display_name FROM users;  -- first non-null
SELECT NULLIF(status, 'unknown') FROM users;  -- return NULL if value equals second arg

-- Type casting
SELECT '42'::INTEGER;
SELECT '2024-01-15'::DATE;
SELECT id::TEXT FROM users;
```

---

## EXPLAIN ANALYZE — Reading Query Plans

```sql
EXPLAIN ANALYZE SELECT * FROM users WHERE email = 'alice@example.com';
```

**Key terms in the output:**
- `Seq Scan` — scanning every row (bad for large tables — add an index!)
- `Index Scan` — using an index (good)
- `Index Only Scan` — even better — gets data from index alone
- `Hash Join` / `Nested Loop Join` — how tables are joined
- `actual time=X..Y` — actual execution time (ms)
- `rows=N` — number of rows processed
- `cost=X..Y` — estimated cost (relative units)

---

## Common Patterns in FastAPI + SQLAlchemy

```python
# SQLAlchemy equivalent of common SQL patterns:

# SELECT * FROM users WHERE is_active = true
stmt = select(User).where(User.is_active == True)

# SELECT * FROM users WHERE email = :email
stmt = select(User).where(User.email == email)

# SELECT ... ORDER BY created_at DESC LIMIT 20 OFFSET 40
stmt = select(User).order_by(User.created_at.desc()).offset(40).limit(20)

# SELECT COUNT(*) FROM users
stmt = select(func.count(User.id))

# JOIN
stmt = (
    select(User, Department)
    .join(Department, User.department_id == Department.id)
)

# Eager loading (avoid N+1)
from sqlalchemy.orm import selectinload, joinedload
stmt = select(User).options(selectinload(User.roles))
```
