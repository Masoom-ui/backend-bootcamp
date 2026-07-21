# Step 2 — Complete Database Schema Design

> **Phase connection:** This draws from Phase 3 (SQLAlchemy), Phase 7 (async patterns), and Phase 14 (repository pattern). Every design decision here has a reason — and you should be able to explain it in an interview.

---

## Design Principles

Before writing a single `CREATE TABLE`, internalize these principles:

1. **Prefer normalized over denormalized** until you measure a performance problem. Premature denormalization creates data integrity bugs.
2. **Every table gets a UUID primary key** — not integers. Integers expose row counts and are guessable in URLs.
3. **Soft deletes on user-facing records** (`deleted_at` instead of `DELETE`). You almost always regret hard-deleting HR data.
4. **Audit columns everywhere** (`created_at`, `updated_at`) — these are free to add now and essential later.
5. **Foreign key constraints enforce integrity at the database level**, not just in application code. The DB is the last line of defense.
6. **Index selectively** — every index you add speeds up reads and slows down writes. Only add indexes for columns you actually query.

---

## Complete ER Diagram

```
┌─────────────────┐          ┌──────────────────────┐
│     users       │          │    user_profiles      │
├─────────────────┤          ├──────────────────────┤
│ id (PK)         │1────────1│ id (PK)               │
│ email           │          │ user_id (FK)          │
│ hashed_password │          │ phone                 │
│ first_name      │          │ avatar_url            │
│ last_name       │          │ bio                   │
│ is_active       │          │ address               │
│ is_verified     │          │ date_of_birth         │
│ failed_attempts │          └──────────────────────┘
│ locked_until    │
│ created_at      │      ┌────────────────────────────┐
│ updated_at      │      │     email_verifications     │
│ deleted_at      │1────M│ id (PK)                    │
└────────┬────────┘      │ user_id (FK)               │
         │               │ token_hash                 │
         │               │ expires_at                 │
         │               │ used_at                    │
         │               └────────────────────────────┘
         │
         │               ┌────────────────────────────┐
         │               │      password_resets        │
         │1────M─────────│ id (PK)                    │
         │               │ user_id (FK)               │
         │               │ token_hash                 │
         │               │ expires_at                 │
         │               │ used_at                    │
         │               └────────────────────────────┘
         │
         │               ┌────────────────────────────┐
         │               │      refresh_tokens         │
         │1────M─────────│ id (PK)                    │
         │               │ user_id (FK)               │
         │               │ token_hash                 │
         │               │ device_info                │
         │               │ ip_address                 │
         │               │ expires_at                 │
         │               │ revoked_at                 │
         │               └────────────────────────────┘
         │
         │
         │      ┌─────────────────────────────────────────────┐
         │      │              departments                     │
         │      ├─────────────────────────────────────────────┤
         │      │ id (PK)                                     │
         │      │ name                                        │
         │      │ code (UNIQUE)                               │
         │      │ description                                 │
         │      │ parent_department_id (FK → departments.id)  │ ← Self-join
         │      │ manager_id (FK → users.id)                  │
         │      │ is_active                                   │
         │      │ created_at / updated_at                     │
         │      └──────┬──────────────────────────────────────┘
         │             │1
         │             │
         │             │M    ┌─────────────────────────────────┐
         │             └─────│            teams                │
         │                   ├─────────────────────────────────┤
         │                   │ id (PK)                         │
         │                   │ name                            │
         │                   │ department_id (FK)              │
         │                   │ team_lead_id (FK → users.id)    │
         │                   │ is_active                       │
         │                   │ created_at / updated_at         │
         │                   └──────┬──────────────────────────┘
         │                          │1
         │                          │M
         │                   ┌──────▼──────────────────────────┐
         │                   │         team_members            │
         │                   ├─────────────────────────────────┤
         │1────────────────M─│ team_id (FK)                    │
         │                   │ user_id (FK)                    │
         │                   │ joined_at                       │
         │                   └─────────────────────────────────┘
         │
         │
         │      ┌─────────────────┐     ┌─────────────────────┐
         │      │     roles       │     │     permissions      │
         │      ├─────────────────┤     ├─────────────────────┤
         │      │ id (PK)         │M──M│ id (PK)              │
         │      │ name            │     │ resource            │
         │      │ description     │     │ action              │
         │      │ is_system_role  │     │ description         │
         │      └────────┬────────┘     └─────────────────────┘
         │               │                      via role_permissions
         │               │
         │      ┌────────▼──────────────────┐
         │      │         user_roles         │
         │      ├───────────────────────────┤
         │M─────│ user_id (FK)              │
         │      │ role_id (FK)              │
         │      │ department_id (FK) NULLABLE│ ← Scoped role
         │      │ granted_by (FK → users.id) │
         │      │ granted_at                │
         │      └───────────────────────────┘
         │
         │
         │      ┌─────────────────────┐
         │      │     leave_types     │
         │      ├─────────────────────┤
         │      │ id (PK)             │
         │      │ name                │
         │      │ days_per_year       │
         │      │ carry_forward_limit │
         │      │ is_paid             │
         │      │ is_active           │
         │      └──────┬──────────────┘
         │             │1
         │             │M
         │      ┌──────▼──────────────────────────────────┐
         │      │           leave_balances                 │
         │      ├─────────────────────────────────────────┤
         │M─────│ user_id (FK)                            │
         │      │ leave_type_id (FK)                      │
         │      │ year                                    │
         │      │ total_days                              │
         │      │ used_days                               │
         │      │ pending_days                            │
         │      └─────────────────────────────────────────┘
         │
         │      ┌───────────────────────────────────────────┐
         │      │            leave_requests                  │
         │      ├───────────────────────────────────────────┤
         │M─────│ user_id (FK)                              │
         │      │ leave_type_id (FK)                        │
         │      │ start_date                                │
         │      │ end_date                                  │
         │      │ reason                                    │
         │      │ status (pending|approved|rejected|cancelled)│
         │M─────│ approved_by (FK → users.id) NULLABLE      │
         │      │ approved_at                               │
         │      │ rejection_reason                          │
         │      └───────────────────────────────────────────┘
         │
         │
         │      ┌───────────────────────────────────────────┐
         │      │          attendance_records                │
         │      ├───────────────────────────────────────────┤
         │M─────│ user_id (FK)                              │
         │      │ date                                      │
         │      │ check_in                                  │
         │      │ check_out                                 │
         │      │ work_hours (computed)                     │
         │      │ status (present|absent|half_day|holiday)  │
         │      │ notes                                     │
         │      └───────────────────────────────────────────┘
         │
         │      ┌─────────────────────────────────────────┐
         │      │              projects                    │
         │      ├─────────────────────────────────────────┤
         │      │ id (PK)                                  │
         │      │ name                                     │
         │      │ code (UNIQUE)                            │
         │      │ description                              │
         │      │ status (planning|active|on_hold|done)    │
         │      │ start_date                               │
         │      │ end_date                                 │
         │M─────│ manager_id (FK → users.id)               │
         │      └──────┬──────────────────────────────────┘
         │             │1                  │1
         │             │M                  │M
         │      ┌──────▼────────┐   ┌──────▼──────────────────┐
         │      │project_members│   │         tasks            │
         │      ├───────────────┤   ├─────────────────────────┤
         │M─────│ user_id (FK)  │   │ id (PK)                 │
         │      │ project_id(FK)│   │ project_id (FK)         │
         │      │ role          │   │ title                   │
         │      └───────────────┘   │ description             │
         │                          │ status                  │
         │                          │ priority                │
         │M─────────────────────────│ assignee_id (FK)        │
         │M─────────────────────────│ created_by (FK)         │
         │                          │ due_date                │
         │                          └─────────────────────────┘
         │
         │M─────────────────────────────────────────────────────┐
         │                         documents                     │
         │                    ├─────────────────────────────────┤
         │                    │ id / name / file_url / size     │
         │                    │ mime_type / uploaded_by / dept  │
         │                    └─────────────────────────────────┘
         │
         │M─────────────────────────────────────────────────────┐
         │                       notifications                   │
         │                    ├─────────────────────────────────┤
         │                    │ id / user_id / title / body     │
         │                    │ type / read_at / created_at     │
         │                    └─────────────────────────────────┘
         │
         │M─────────────────────────────────────────────────────┐
                                  audit_logs                     
                             ├─────────────────────────────────┤
                             │ id / user_id / action / resource │
                             │ resource_id / changes_json       │
                             │ ip_address / created_at          │
                             └─────────────────────────────────┘
```

---

## Full SQL Schema

### Base Setup

```sql
-- Enable UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- For full-text search
CREATE EXTENSION IF NOT EXISTS "btree_gin"; -- For GIN indexes

-- Useful enums
CREATE TYPE leave_status AS ENUM ('pending', 'approved', 'rejected', 'cancelled');
CREATE TYPE attendance_status AS ENUM ('present', 'absent', 'half_day', 'holiday', 'on_leave');
CREATE TYPE project_status AS ENUM ('planning', 'active', 'on_hold', 'completed', 'cancelled');
CREATE TYPE task_status AS ENUM ('todo', 'in_progress', 'in_review', 'done', 'cancelled');
CREATE TYPE task_priority AS ENUM ('low', 'medium', 'high', 'critical');
CREATE TYPE notification_type AS ENUM ('info', 'success', 'warning', 'error', 'leave', 'task', 'system');
```

---

### Users

```sql
CREATE TABLE users (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email       VARCHAR(255) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    first_name  VARCHAR(100) NOT NULL,
    last_name   VARCHAR(100) NOT NULL,
    is_active   BOOLEAN NOT NULL DEFAULT true,
    is_verified BOOLEAN NOT NULL DEFAULT false,
    -- Security fields
    failed_attempts  SMALLINT NOT NULL DEFAULT 0,
    locked_until     TIMESTAMPTZ,
    last_login_at    TIMESTAMPTZ,
    last_login_ip    INET,
    -- Timestamps
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at  TIMESTAMPTZ          -- Soft delete
);

-- Design decisions:
-- 1. email is UNIQUE (natural key) — used for login
-- 2. hashed_password is VARCHAR not TEXT to hint at bounded length
-- 3. INET type for IP addresses — proper indexing + validation
-- 4. deleted_at for soft deletes — HR records must be auditable
-- 5. failed_attempts + locked_until for brute-force protection

CREATE INDEX idx_users_email ON users (email) WHERE deleted_at IS NULL;
CREATE INDEX idx_users_active ON users (is_active, is_verified) WHERE deleted_at IS NULL;
```

---

### User Profiles

```sql
CREATE TABLE user_profiles (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    phone           VARCHAR(20),
    avatar_url      TEXT,
    bio             TEXT,
    address         JSONB,             -- {street, city, state, country, postal_code}
    date_of_birth   DATE,
    employee_id     VARCHAR(50) UNIQUE, -- HR employee number
    join_date       DATE,
    designation     VARCHAR(100),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Design decision: address as JSONB instead of separate columns
-- because address structure varies by country and is rarely queried field-by-field.
-- If you needed to query by city, you'd add a generated column or normalize.

CREATE INDEX idx_user_profiles_employee_id ON user_profiles (employee_id) WHERE employee_id IS NOT NULL;
```

---

### Auth Tokens

```sql
CREATE TABLE email_verifications (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash  VARCHAR(64) NOT NULL UNIQUE, -- SHA-256 hex of the actual token
    expires_at  TIMESTAMPTZ NOT NULL,
    used_at     TIMESTAMPTZ,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Design decision: store token_hash not token.
-- If an attacker reads your DB, they get useless hashes.
-- The raw token is only sent in the email — never stored.

CREATE INDEX idx_email_verifications_user ON email_verifications (user_id);
CREATE INDEX idx_email_verifications_token ON email_verifications (token_hash);


CREATE TABLE password_resets (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash  VARCHAR(64) NOT NULL UNIQUE,
    expires_at  TIMESTAMPTZ NOT NULL,
    used_at     TIMESTAMPTZ,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_password_resets_user ON password_resets (user_id);
CREATE INDEX idx_password_resets_token ON password_resets (token_hash);


CREATE TABLE refresh_tokens (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash  VARCHAR(64) NOT NULL UNIQUE,
    device_info TEXT,                  -- "Chrome on macOS", stored as-is
    ip_address  INET,
    expires_at  TIMESTAMPTZ NOT NULL,
    revoked_at  TIMESTAMPTZ,           -- NULL = still valid
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Design decision: refresh tokens in the DB (not stateless like access tokens).
-- This allows you to revoke them — critical for "logout all devices".
-- The tradeoff: every token refresh hits the DB. With Redis caching of revoked tokens
-- you can mitigate this.

CREATE INDEX idx_refresh_tokens_user ON refresh_tokens (user_id);
CREATE INDEX idx_refresh_tokens_hash ON refresh_tokens (token_hash);
CREATE INDEX idx_refresh_tokens_active ON refresh_tokens (user_id, revoked_at)
    WHERE revoked_at IS NULL;
```

---

### Departments & Teams

```sql
CREATE TABLE departments (
    id                    UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name                  VARCHAR(100) NOT NULL,
    code                  VARCHAR(20) NOT NULL UNIQUE,  -- "ENG", "HR", "FIN"
    description           TEXT,
    parent_department_id  UUID REFERENCES departments(id) ON DELETE SET NULL,
    manager_id            UUID REFERENCES users(id) ON DELETE SET NULL,
    is_active             BOOLEAN NOT NULL DEFAULT true,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Design decision: self-referential FK for hierarchy.
-- ON DELETE SET NULL — deleting a parent department doesn't cascade-delete children,
-- it just makes them top-level. This prevents accidental mass data loss.

CREATE INDEX idx_departments_parent ON departments (parent_department_id);
CREATE INDEX idx_departments_manager ON departments (manager_id);


CREATE TABLE teams (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name          VARCHAR(100) NOT NULL,
    department_id UUID NOT NULL REFERENCES departments(id) ON DELETE CASCADE,
    team_lead_id  UUID REFERENCES users(id) ON DELETE SET NULL,
    is_active     BOOLEAN NOT NULL DEFAULT true,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_teams_department ON teams (department_id);


CREATE TABLE team_members (
    team_id   UUID NOT NULL REFERENCES teams(id) ON DELETE CASCADE,
    user_id   UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    joined_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (team_id, user_id)
);

CREATE INDEX idx_team_members_user ON team_members (user_id);
```

---

### RBAC

```sql
CREATE TABLE roles (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name            VARCHAR(50) NOT NULL UNIQUE,
    description     TEXT,
    is_system_role  BOOLEAN NOT NULL DEFAULT false, -- System roles cannot be deleted
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Seeded system roles:
-- INSERT INTO roles (name, is_system_role) VALUES
--   ('super_admin', true), ('admin', true), ('manager', true), ('employee', true);


CREATE TABLE permissions (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    resource    VARCHAR(50) NOT NULL,  -- "users", "leave_requests", "departments"
    action      VARCHAR(50) NOT NULL,  -- "create", "read", "update", "delete", "approve"
    description TEXT,
    UNIQUE (resource, action)
);

-- Design decision: resource + action pairs instead of a flat permission name.
-- This makes it easy to check "can user X perform action Y on resource Z"
-- and to list all permissions for a resource.


CREATE TABLE role_permissions (
    role_id       UUID NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    permission_id UUID NOT NULL REFERENCES permissions(id) ON DELETE CASCADE,
    PRIMARY KEY (role_id, permission_id)
);


CREATE TABLE user_roles (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id       UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_id       UUID NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    department_id UUID REFERENCES departments(id) ON DELETE CASCADE, -- NULL = global role
    granted_by    UUID REFERENCES users(id) ON DELETE SET NULL,
    granted_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, role_id, department_id)
);

-- Design decision: department_id makes roles scoped.
-- A user can be 'manager' in Engineering but 'employee' globally.
-- NULL department_id means the role applies company-wide.
-- The UNIQUE constraint prevents duplicate role grants.

CREATE INDEX idx_user_roles_user ON user_roles (user_id);
CREATE INDEX idx_user_roles_dept ON user_roles (user_id, department_id);
```

---

### Leave Management

```sql
CREATE TABLE leave_types (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name                VARCHAR(100) NOT NULL UNIQUE,
    days_per_year       NUMERIC(5,1) NOT NULL,
    carry_forward_limit NUMERIC(5,1) NOT NULL DEFAULT 0, -- Max days that carry to next year
    is_paid             BOOLEAN NOT NULL DEFAULT true,
    requires_approval   BOOLEAN NOT NULL DEFAULT true,
    is_active           BOOLEAN NOT NULL DEFAULT true,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


CREATE TABLE leave_balances (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    leave_type_id   UUID NOT NULL REFERENCES leave_types(id) ON DELETE CASCADE,
    year            SMALLINT NOT NULL,              -- Calendar year, e.g. 2024
    total_days      NUMERIC(5,1) NOT NULL,
    used_days       NUMERIC(5,1) NOT NULL DEFAULT 0,
    pending_days    NUMERIC(5,1) NOT NULL DEFAULT 0, -- Awaiting approval
    carried_over    NUMERIC(5,1) NOT NULL DEFAULT 0,
    UNIQUE (user_id, leave_type_id, year)           -- One balance record per type per year
);

-- Design decision: pending_days is tracked separately from used_days.
-- This prevents double-booking: if you have 5 days left and 3 are pending,
-- you can only request 2 more.

CREATE INDEX idx_leave_balances_user_year ON leave_balances (user_id, year);


CREATE TABLE leave_requests (
    id               UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id          UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    leave_type_id    UUID NOT NULL REFERENCES leave_types(id),
    start_date       DATE NOT NULL,
    end_date         DATE NOT NULL,
    total_days       NUMERIC(5,1) NOT NULL,        -- Pre-calculated, excludes weekends/holidays
    reason           TEXT,
    status           leave_status NOT NULL DEFAULT 'pending',
    approved_by      UUID REFERENCES users(id) ON DELETE SET NULL,
    approved_at      TIMESTAMPTZ,
    rejection_reason TEXT,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_dates CHECK (end_date >= start_date),
    CONSTRAINT chk_approval CHECK (
        (status IN ('approved', 'rejected') AND approved_by IS NOT NULL)
        OR status IN ('pending', 'cancelled')
    )
);

-- Design decision: CHECK constraints enforce business rules at the DB level.
-- You cannot mark a request as approved without setting approved_by.

CREATE INDEX idx_leave_requests_user ON leave_requests (user_id);
CREATE INDEX idx_leave_requests_status ON leave_requests (status) WHERE status = 'pending';
CREATE INDEX idx_leave_requests_dates ON leave_requests (start_date, end_date);
```

---

### Attendance

```sql
CREATE TABLE attendance_records (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    date        DATE NOT NULL,
    check_in    TIMESTAMPTZ,
    check_out   TIMESTAMPTZ,
    work_hours  NUMERIC(4,2),          -- Computed: (check_out - check_in) in hours
    status      attendance_status NOT NULL DEFAULT 'present',
    notes       TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (user_id, date),            -- Only one record per user per day
    CONSTRAINT chk_checkout CHECK (check_out IS NULL OR check_out > check_in)
);

CREATE INDEX idx_attendance_user_date ON attendance_records (user_id, date);
CREATE INDEX idx_attendance_date ON attendance_records (date);
```

---

### Projects & Tasks

```sql
CREATE TABLE projects (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name        VARCHAR(200) NOT NULL,
    code        VARCHAR(20) NOT NULL UNIQUE,
    description TEXT,
    status      project_status NOT NULL DEFAULT 'planning',
    start_date  DATE,
    end_date    DATE,
    manager_id  UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


CREATE TABLE project_members (
    project_id  UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role        VARCHAR(50) NOT NULL DEFAULT 'member',  -- "member", "lead", "reviewer"
    joined_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (project_id, user_id)
);


CREATE TABLE tasks (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id  UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title       VARCHAR(500) NOT NULL,
    description TEXT,
    status      task_status NOT NULL DEFAULT 'todo',
    priority    task_priority NOT NULL DEFAULT 'medium',
    assignee_id UUID REFERENCES users(id) ON DELETE SET NULL,
    created_by  UUID NOT NULL REFERENCES users(id),
    due_date    DATE,
    completed_at TIMESTAMPTZ,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_tasks_project ON tasks (project_id);
CREATE INDEX idx_tasks_assignee ON tasks (assignee_id) WHERE status != 'done';
```

---

### Documents

```sql
CREATE TABLE documents (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name          VARCHAR(500) NOT NULL,
    file_url      TEXT NOT NULL,          -- Storage path / blob URL
    file_size     BIGINT NOT NULL,        -- Bytes
    mime_type     VARCHAR(100) NOT NULL,
    uploaded_by   UUID NOT NULL REFERENCES users(id),
    department_id UUID REFERENCES departments(id) ON DELETE SET NULL,
    is_public     BOOLEAN NOT NULL DEFAULT false,
    tags          TEXT[],                 -- PostgreSQL array for tags
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_documents_dept ON documents (department_id);
CREATE INDEX idx_documents_uploader ON documents (uploaded_by);
CREATE INDEX idx_documents_tags ON documents USING GIN (tags);
```

---

### Notifications & Audit

```sql
CREATE TABLE notifications (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title       VARCHAR(200) NOT NULL,
    body        TEXT NOT NULL,
    type        notification_type NOT NULL DEFAULT 'info',
    metadata    JSONB,                    -- Extra context for the notification
    read_at     TIMESTAMPTZ,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_notifications_user ON notifications (user_id, created_at DESC);
CREATE INDEX idx_notifications_unread ON notifications (user_id) WHERE read_at IS NULL;


CREATE TABLE audit_logs (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID REFERENCES users(id) ON DELETE SET NULL,  -- NULL if system action
    action      VARCHAR(50) NOT NULL,     -- "create", "update", "delete", "login", etc.
    resource    VARCHAR(50) NOT NULL,     -- "users", "leave_requests", etc.
    resource_id UUID,                     -- The ID of the affected record
    changes     JSONB,                    -- {field: [old_value, new_value]}
    ip_address  INET,
    user_agent  TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Design decision: audit_logs is append-only. We never UPDATE or DELETE from this table.
-- Use PostgreSQL partitioning by month once it grows large.
-- This table is your legal paper trail.

CREATE INDEX idx_audit_logs_user ON audit_logs (user_id, created_at DESC);
CREATE INDEX idx_audit_logs_resource ON audit_logs (resource, resource_id);
CREATE INDEX idx_audit_logs_created ON audit_logs (created_at DESC);
```

---

## Key Design Decisions — Interview Ready

### 1. Why UUIDs instead of integers?

- Integer IDs leak information: `GET /users/5` tells an attacker there are at least 5 users
- Sequential integers allow enumeration attacks
- UUIDs are safe to expose in URLs and API responses
- Tradeoff: UUIDs are larger (16 bytes vs 4-8 bytes) and slower to index — acceptable for most applications

### 2. Why soft deletes?

HR data has legal retention requirements. In most jurisdictions, employee data must be retained for several years after termination. Hard deleting records could violate labor laws. The `deleted_at` pattern gives you "deleted" semantics in queries while preserving the data.

### 3. Why separate `used_days` and `pending_days` in leave_balances?

Prevents a race condition: two concurrent requests shouldn't both be approved if only one slot remains. The application code increments `pending_days` immediately when a request is submitted (inside a transaction), before approval. Available = total - used - pending.

### 4. Why store token hashes instead of tokens?

If your database is compromised:
- Stored raw tokens → attacker can immediately use them to log in as anyone
- Stored hashes → attacker gets useless SHA-256 hashes; raw tokens were only sent via email/HTTPS and never persisted

### 5. Why is `department_id` nullable in `user_roles`?

A user can have a role that applies globally (e.g., Super Admin) or a role scoped to a department (e.g., Manager of Engineering). Nullable FK with a unique constraint on `(user_id, role_id, department_id)` handles both cases cleanly.

---

## Indexes Summary

| Table | Index | Purpose |
|-------|-------|---------|
| users | email (partial, not deleted) | Login lookup |
| refresh_tokens | token_hash | Token validation |
| refresh_tokens | (user_id, revoked_at) partial | Active token lookup |
| leave_balances | (user_id, year) | Balance query per year |
| leave_requests | status partial (pending) | Manager dashboard |
| attendance_records | (user_id, date) | Daily check |
| notifications | (user_id, read_at) partial | Unread count |
| audit_logs | (resource, resource_id) | Audit history for a record |
| documents | tags (GIN) | Tag-based search |
