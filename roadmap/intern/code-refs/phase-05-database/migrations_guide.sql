-- ============================================================================
-- HRMS Database Migrations Guide
-- PostgreSQL-compatible SQL
-- ============================================================================
-- This file serves as a reference for:
--   1. Complete schema creation (run once on a fresh database)
--   2. Sample seed data
--   3. Common operational queries
--   4. Performance indexes
-- ============================================================================
-- In production, use Alembic for schema management instead of raw SQL.
-- See docs/phase-05-database/02-intermediate.md for Alembic setup guide.
-- ============================================================================


-- ============================================================================
-- SECTION 1: SCHEMA CREATION
-- ============================================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";    -- For gen_random_uuid() alternative

-- ─────────────────────────────────────────────
-- 1.1 Companies
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS companies (
    id          UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    name        VARCHAR(200) NOT NULL,
    domain      VARCHAR(100),
    logo_url    TEXT,
    is_active   BOOLEAN     NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_companies_name   UNIQUE (name),
    CONSTRAINT uq_companies_domain UNIQUE (domain)
);

COMMENT ON TABLE  companies          IS 'Top-level organizational entities';
COMMENT ON COLUMN companies.domain   IS 'Email domain for SSO, e.g. acme.com';

-- ─────────────────────────────────────────────
-- 1.2 Departments
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS departments (
    id           UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id   UUID        NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    name         VARCHAR(100) NOT NULL,
    code         VARCHAR(20),
    description  TEXT,
    parent_id    UUID        REFERENCES departments(id) ON DELETE SET NULL,
    manager_id   UUID,       -- FK added after users table
    is_active    BOOLEAN     NOT NULL DEFAULT TRUE,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_dept_company_code UNIQUE (company_id, code)
);

-- ─────────────────────────────────────────────
-- 1.3 Users
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id              UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id      UUID        NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    department_id   UUID        REFERENCES departments(id) ON DELETE SET NULL,
    email           VARCHAR(255) NOT NULL,
    password_hash   TEXT        NOT NULL,
    first_name      VARCHAR(100) NOT NULL,
    last_name       VARCHAR(100) NOT NULL,
    employee_id     VARCHAR(50),
    phone           VARCHAR(20),
    avatar_url      TEXT,
    job_title       VARCHAR(100),
    date_of_joining DATE,
    date_of_birth   DATE,
    is_active       BOOLEAN     NOT NULL DEFAULT TRUE,
    is_verified     BOOLEAN     NOT NULL DEFAULT FALSE,
    last_login_at   TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at      TIMESTAMPTZ,           -- NULL = active, NOT NULL = soft-deleted
    CONSTRAINT uq_users_company_email        UNIQUE (company_id, email),
    CONSTRAINT uq_users_company_employee_id  UNIQUE (company_id, employee_id)
);

-- Now we can add the FK from departments to users (circular reference solution)
ALTER TABLE departments
    ADD CONSTRAINT fk_departments_manager
    FOREIGN KEY (manager_id) REFERENCES users(id) ON DELETE SET NULL;

-- ─────────────────────────────────────────────
-- 1.4 Roles
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS roles (
    id          UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id  UUID        NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    name        VARCHAR(100) NOT NULL,
    description TEXT,
    is_system   BOOLEAN     NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_roles_company_name UNIQUE (company_id, name)
);

-- ─────────────────────────────────────────────
-- 1.5 Permissions
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS permissions (
    id          UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    resource    VARCHAR(100) NOT NULL,
    action      VARCHAR(50)  NOT NULL,
    description TEXT,
    CONSTRAINT uq_permissions_resource_action UNIQUE (resource, action)
);

-- ─────────────────────────────────────────────
-- 1.6 Association Tables
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS role_permissions (
    role_id       UUID NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    permission_id UUID NOT NULL REFERENCES permissions(id) ON DELETE CASCADE,
    granted_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (role_id, permission_id)
);

CREATE TABLE IF NOT EXISTS user_roles (
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_id     UUID NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    assigned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    assigned_by UUID REFERENCES users(id) ON DELETE SET NULL,
    PRIMARY KEY (user_id, role_id)
);

-- ─────────────────────────────────────────────
-- 1.7 Refresh Tokens
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS refresh_tokens (
    id          UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID        NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash  TEXT        NOT NULL UNIQUE,
    expires_at  TIMESTAMPTZ NOT NULL,
    revoked_at  TIMESTAMPTZ,
    device_info VARCHAR(255),
    ip_address  VARCHAR(45),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- ============================================================================
-- SECTION 2: INDEXES
-- ============================================================================

-- Foreign key indexes (ALWAYS add these — PostgreSQL does not auto-create them)
CREATE INDEX IF NOT EXISTS idx_departments_company_id  ON departments(company_id);
CREATE INDEX IF NOT EXISTS idx_departments_parent_id   ON departments(parent_id);
CREATE INDEX IF NOT EXISTS idx_departments_manager_id  ON departments(manager_id);

CREATE INDEX IF NOT EXISTS idx_users_company_id        ON users(company_id);
CREATE INDEX IF NOT EXISTS idx_users_department_id     ON users(department_id);
CREATE INDEX IF NOT EXISTS idx_users_email             ON users(email);

CREATE INDEX IF NOT EXISTS idx_roles_company_id        ON roles(company_id);

CREATE INDEX IF NOT EXISTS idx_user_roles_user_id      ON user_roles(user_id);
CREATE INDEX IF NOT EXISTS idx_user_roles_role_id      ON user_roles(role_id);

CREATE INDEX IF NOT EXISTS idx_role_perms_role_id      ON role_permissions(role_id);
CREATE INDEX IF NOT EXISTS idx_role_perms_perm_id      ON role_permissions(permission_id);

CREATE INDEX IF NOT EXISTS idx_refresh_tokens_user_id  ON refresh_tokens(user_id);

-- Partial indexes (only index rows matching the condition — smaller and faster)
CREATE INDEX IF NOT EXISTS idx_users_active
    ON users(company_id, last_name, first_name)
    WHERE is_active = TRUE AND deleted_at IS NULL;

CREATE INDEX IF NOT EXISTS idx_refresh_tokens_valid
    ON refresh_tokens(user_id, expires_at)
    WHERE revoked_at IS NULL;


-- ============================================================================
-- SECTION 3: SEED DATA
-- ============================================================================

-- ─────────────────────────────────────────────
-- 3.1 Default Permissions
-- ─────────────────────────────────────────────
INSERT INTO permissions (resource, action, description) VALUES
    ('employees',   'read',   'View employee records'),
    ('employees',   'write',  'Create and edit employee records'),
    ('employees',   'delete', 'Delete employee records'),
    ('departments', 'read',   'View department information'),
    ('departments', 'write',  'Create and edit departments'),
    ('departments', 'delete', 'Delete departments'),
    ('roles',       'read',   'View roles and permissions'),
    ('roles',       'write',  'Create and edit roles'),
    ('reports',     'read',   'View reports and analytics'),
    ('reports',     'export', 'Export reports to CSV/Excel')
ON CONFLICT (resource, action) DO NOTHING;

-- ─────────────────────────────────────────────
-- 3.2 Demo Company and Users (DEV ONLY)
-- ─────────────────────────────────────────────
-- WARNING: Remove this section before production use!
-- Passwords below are bcrypt hashes of "Demo@1234"

DO $$
DECLARE
    v_company_id     UUID;
    v_dept_eng_id    UUID;
    v_dept_hr_id     UUID;
    v_admin_user_id  UUID;
    v_hr_user_id     UUID;
    v_role_admin_id  UUID;
    v_role_hr_id     UUID;
    v_perm_all       UUID[];
BEGIN
    -- Create demo company
    INSERT INTO companies (id, name, domain)
    VALUES (uuid_generate_v4(), 'Acme Corp', 'acme.example.com')
    ON CONFLICT (name) DO NOTHING
    RETURNING id INTO v_company_id;

    IF v_company_id IS NULL THEN
        SELECT id INTO v_company_id FROM companies WHERE name = 'Acme Corp';
    END IF;

    -- Create departments
    INSERT INTO departments (id, company_id, name, code)
    VALUES (uuid_generate_v4(), v_company_id, 'Engineering', 'ENG')
    ON CONFLICT (company_id, code) DO NOTHING
    RETURNING id INTO v_dept_eng_id;

    INSERT INTO departments (id, company_id, name, code)
    VALUES (uuid_generate_v4(), v_company_id, 'Human Resources', 'HR')
    ON CONFLICT (company_id, code) DO NOTHING
    RETURNING id INTO v_dept_hr_id;

    -- Create admin user
    INSERT INTO users (id, company_id, department_id, email, password_hash, first_name, last_name, is_verified)
    VALUES (
        uuid_generate_v4(),
        v_company_id,
        v_dept_eng_id,
        'admin@acme.example.com',
        '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj5oSVb5nJnK',  -- "Demo@1234"
        'Admin',
        'User',
        TRUE
    )
    ON CONFLICT (company_id, email) DO NOTHING
    RETURNING id INTO v_admin_user_id;

    RAISE NOTICE 'Demo data seeded: company_id=%', v_company_id;
END;
$$;


-- ============================================================================
-- SECTION 4: COMMON QUERIES REFERENCE
-- ============================================================================

-- ─────────────────────────────────────────────
-- 4.1 User Queries
-- ─────────────────────────────────────────────

-- Get user with their roles and permissions
SELECT
    u.id,
    u.email,
    u.first_name,
    u.last_name,
    u.job_title,
    d.name AS department,
    ARRAY_AGG(DISTINCT r.name) AS roles,
    ARRAY_AGG(DISTINCT CONCAT(p.resource, ':', p.action)) AS permissions
FROM users u
LEFT JOIN departments d ON u.department_id = d.id
LEFT JOIN user_roles ur ON u.id = ur.user_id
LEFT JOIN roles r ON ur.role_id = r.id
LEFT JOIN role_permissions rp ON r.id = rp.role_id
LEFT JOIN permissions p ON rp.permission_id = p.id
WHERE u.id = 'REPLACE-WITH-USER-UUID'
  AND u.deleted_at IS NULL
GROUP BY u.id, u.email, u.first_name, u.last_name, u.job_title, d.name;


-- Check if user has specific permission
SELECT EXISTS (
    SELECT 1
    FROM users u
    JOIN user_roles ur ON u.id = ur.user_id
    JOIN roles r ON ur.role_id = r.id
    JOIN role_permissions rp ON r.id = rp.role_id
    JOIN permissions p ON rp.permission_id = p.id
    WHERE u.id = 'REPLACE-WITH-USER-UUID'
      AND u.deleted_at IS NULL
      AND u.is_active = TRUE
      AND p.resource = 'employees'
      AND p.action = 'write'
) AS has_permission;


-- List users in a department with their roles
SELECT
    u.employee_id,
    CONCAT(u.first_name, ' ', u.last_name) AS full_name,
    u.email,
    u.job_title,
    u.last_login_at,
    STRING_AGG(r.name, ', ' ORDER BY r.name) AS roles
FROM users u
LEFT JOIN user_roles ur ON u.id = ur.user_id
LEFT JOIN roles r ON ur.role_id = r.id
WHERE u.department_id = 'REPLACE-WITH-DEPT-UUID'
  AND u.is_active = TRUE
  AND u.deleted_at IS NULL
GROUP BY u.id, u.employee_id, u.first_name, u.last_name, u.email, u.job_title, u.last_login_at
ORDER BY u.last_name, u.first_name;


-- ─────────────────────────────────────────────
-- 4.2 Org Chart Query (recursive CTE)
-- ─────────────────────────────────────────────

-- Get full org hierarchy for a company
WITH RECURSIVE dept_tree AS (
    -- Base case: root departments (no parent)
    SELECT
        id,
        name,
        parent_id,
        0 AS depth,
        name::TEXT AS path
    FROM departments
    WHERE company_id = 'REPLACE-WITH-COMPANY-UUID'
      AND parent_id IS NULL
      AND is_active = TRUE

    UNION ALL

    -- Recursive case: children of current level
    SELECT
        d.id,
        d.name,
        d.parent_id,
        dt.depth + 1,
        (dt.path || ' > ' || d.name)::TEXT AS path
    FROM departments d
    JOIN dept_tree dt ON d.parent_id = dt.id
    WHERE d.is_active = TRUE
)
SELECT
    REPEAT('  ', depth) || name AS indented_name,
    path,
    depth,
    (SELECT COUNT(*) FROM users WHERE department_id = dept_tree.id AND deleted_at IS NULL) AS headcount
FROM dept_tree
ORDER BY path;


-- ─────────────────────────────────────────────
-- 4.3 Analytics Queries
-- ─────────────────────────────────────────────

-- Headcount by department
SELECT
    d.name AS department,
    COUNT(u.id) AS headcount,
    COUNT(u.id) FILTER (WHERE u.is_active = TRUE) AS active_count,
    MAX(u.date_of_joining) AS latest_hire_date
FROM departments d
LEFT JOIN users u ON d.id = u.department_id AND u.deleted_at IS NULL
WHERE d.company_id = 'REPLACE-WITH-COMPANY-UUID'
  AND d.is_active = TRUE
GROUP BY d.id, d.name
ORDER BY headcount DESC;


-- Users hired per month (last 12 months)
SELECT
    TO_CHAR(DATE_TRUNC('month', date_of_joining), 'YYYY-MM') AS month,
    COUNT(*) AS new_hires
FROM users
WHERE company_id = 'REPLACE-WITH-COMPANY-UUID'
  AND date_of_joining >= NOW() - INTERVAL '12 months'
  AND deleted_at IS NULL
GROUP BY DATE_TRUNC('month', date_of_joining)
ORDER BY DATE_TRUNC('month', date_of_joining);


-- Users who haven't logged in for 30 days (inactive accounts)
SELECT
    u.email,
    CONCAT(u.first_name, ' ', u.last_name) AS full_name,
    u.last_login_at,
    EXTRACT(DAY FROM NOW() - u.last_login_at) AS days_since_login
FROM users u
WHERE u.company_id = 'REPLACE-WITH-COMPANY-UUID'
  AND u.is_active = TRUE
  AND u.deleted_at IS NULL
  AND (u.last_login_at < NOW() - INTERVAL '30 days' OR u.last_login_at IS NULL)
ORDER BY u.last_login_at ASC NULLS FIRST;


-- ─────────────────────────────────────────────
-- 4.4 Maintenance Queries
-- ─────────────────────────────────────────────

-- Clean up expired refresh tokens (run periodically as a cron job)
DELETE FROM refresh_tokens
WHERE expires_at < NOW() - INTERVAL '1 day'
   OR revoked_at IS NOT NULL;

-- Find orphaned records (referential integrity check)
SELECT 'users_without_company' AS issue, COUNT(*) AS count
FROM users u
WHERE NOT EXISTS (SELECT 1 FROM companies c WHERE c.id = u.company_id)
UNION ALL
SELECT 'depts_without_company', COUNT(*)
FROM departments d
WHERE NOT EXISTS (SELECT 1 FROM companies c WHERE c.id = d.company_id);

-- Table sizes (useful for capacity planning)
SELECT
    relname AS table_name,
    pg_size_pretty(pg_total_relation_size(relid)) AS total_size,
    pg_size_pretty(pg_relation_size(relid)) AS data_size,
    pg_size_pretty(pg_total_relation_size(relid) - pg_relation_size(relid)) AS index_size
FROM pg_catalog.pg_statio_user_tables
ORDER BY pg_total_relation_size(relid) DESC;
