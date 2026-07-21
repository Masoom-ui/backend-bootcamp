# 🔴 Advanced — Policy Engine & Enterprise Authorization

## Overview

This document covers the authorization patterns used in enterprise-grade systems: hierarchical role inheritance, policy-based authorization, multi-tenant RBAC, and comparison with real-world authorization systems. You will also build a minimal policy engine from scratch.

---

## Permission Inheritance — How Roles Inherit Permissions

In the intermediate module, roles were flat. In real systems, roles form a hierarchy where higher roles automatically inherit the permissions of lower roles.

```
┌─────────────────────────────────────────────────────────────────────┐
│               HIERARCHICAL ROLE INHERITANCE                         │
│                                                                     │
│   SuperAdmin                                                        │
│   └── inherits all Admin permissions +                              │
│       billing:read, billing:update, admin:impersonate               │
│                                                                     │
│       Admin                                                         │
│       └── inherits all Manager permissions +                        │
│           users:create, users:delete, admin:audit_logs              │
│                                                                     │
│           Manager                                                   │
│           └── inherits all Employee permissions +                   │
│               users:update (others), reports:export                 │
│                                                                     │
│               Employee                                              │
│               └── inherits Viewer permissions +                     │
│                   users:update (own), reports:create                │
│                                                                     │
│                   Viewer                                            │
│                   └── users:read, reports:read                      │
└─────────────────────────────────────────────────────────────────────┘
```

### Implementing Role Hierarchy in the Database

Add a `parent_role_id` column to roles:

```sql
ALTER TABLE roles ADD COLUMN parent_role_id INTEGER REFERENCES roles(id);

-- Set up the hierarchy
UPDATE roles SET parent_role_id = (SELECT id FROM roles WHERE name = 'viewer')
WHERE name = 'employee';

UPDATE roles SET parent_role_id = (SELECT id FROM roles WHERE name = 'employee')
WHERE name = 'manager';

UPDATE roles SET parent_role_id = (SELECT id FROM roles WHERE name = 'manager')
WHERE name = 'admin';

UPDATE roles SET parent_role_id = (SELECT id FROM roles WHERE name = 'admin')
WHERE name = 'super_admin';
```

### Recursive Permission Query

```sql
-- PostgreSQL recursive CTE to walk the role hierarchy
WITH RECURSIVE role_hierarchy AS (
    -- Base case: start with the user's directly assigned roles
    SELECT r.id, r.name, r.parent_role_id
    FROM roles r
    JOIN user_roles ur ON r.id = ur.role_id
    WHERE ur.user_id = $1
      AND (ur.expires_at IS NULL OR ur.expires_at > NOW())

    UNION ALL

    -- Recursive case: also include parent roles
    SELECT parent.id, parent.name, parent.parent_role_id
    FROM roles parent
    JOIN role_hierarchy child ON child.parent_role_id = parent.id
)
SELECT DISTINCT p.name
FROM role_hierarchy rh
JOIN role_permissions rp ON rh.id = rp.role_id
JOIN permissions p ON rp.permission_id = p.id;
```

### Python Implementation

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text


async def get_user_permissions_with_inheritance(
    db: AsyncSession,
    user_id: int,
) -> set[str]:
    """
    Load permissions including inherited permissions from parent roles.
    Uses a recursive CTE to walk the role hierarchy.
    """
    query = text("""
        WITH RECURSIVE role_hierarchy AS (
            SELECT r.id, r.name, r.parent_role_id
            FROM roles r
            JOIN user_roles ur ON r.id = ur.role_id
            WHERE ur.user_id = :user_id
              AND (ur.expires_at IS NULL OR ur.expires_at > NOW())

            UNION ALL

            SELECT parent.id, parent.name, parent.parent_role_id
            FROM roles parent
            JOIN role_hierarchy child ON child.parent_role_id = parent.id
        )
        SELECT DISTINCT p.name
        FROM role_hierarchy rh
        JOIN role_permissions rp ON rh.id = rp.role_id
        JOIN permissions p ON rp.permission_id = p.id
    """)

    result = await db.execute(query, {"user_id": user_id})
    return {row[0] for row in result.fetchall()}
```

---

## Dynamic Permissions — One-Off Grants

Sometimes you need to grant a specific permission to a specific user without changing their role. Example: a manager needs temporary access to billing for a month while the CFO is on leave.

### Direct User Permissions Table

```sql
-- Users can have permissions directly (bypassing roles)
CREATE TABLE user_permissions (
    user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    permission_id INTEGER NOT NULL REFERENCES permissions(id) ON DELETE CASCADE,
    granted_by    INTEGER REFERENCES users(id),
    granted_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at    TIMESTAMPTZ,                   -- temporary grants have expiry
    reason        TEXT,                          -- audit: why was this granted?
    PRIMARY KEY (user_id, permission_id)
);
```

### Updated Permission Loading Query

```sql
-- Combines role-based permissions AND direct user permissions
WITH RECURSIVE role_hierarchy AS (
    SELECT r.id FROM roles r
    JOIN user_roles ur ON r.id = ur.role_id
    WHERE ur.user_id = $1
      AND (ur.expires_at IS NULL OR ur.expires_at > NOW())
    UNION ALL
    SELECT parent.id FROM roles parent
    JOIN role_hierarchy child ON child.parent_role_id = parent.id
)

SELECT DISTINCT p.name FROM (
    -- From roles (with inheritance)
    SELECT p.name FROM role_hierarchy rh
    JOIN role_permissions rp ON rh.id = rp.role_id
    JOIN permissions p ON rp.permission_id = p.id

    UNION ALL

    -- Direct user permissions (one-off grants)
    SELECT p.name FROM user_permissions up
    JOIN permissions p ON up.permission_id = p.id
    WHERE up.user_id = $1
      AND (up.expires_at IS NULL OR up.expires_at > NOW())
) AS all_permissions;
```

---

## Permission Groups

Group related permissions for easier management:

```python
# Defined in code as constants — these do not live in the DB
# They are used when assigning roles to pre-populate permission sets

class PermissionGroups:
    """Named bundles of related permissions for common use cases."""

    USER_MANAGEMENT = frozenset({
        "users:create",
        "users:read",
        "users:update",
        "users:delete",
        "users:export",
    })

    REPORT_ACCESS = frozenset({
        "reports:read",
        "reports:create",
        "reports:export",
    })

    SETTINGS_FULL = frozenset({
        "settings:read",
        "settings:update",
    })

    ADMIN_FULL = frozenset({
        *USER_MANAGEMENT,
        *REPORT_ACCESS,
        *SETTINGS_FULL,
        "admin:audit_logs",
    })


# Usage when creating a role
async def create_admin_role(db: AsyncSession) -> None:
    await assign_permissions_to_role(
        db,
        role_name="admin",
        permissions=PermissionGroups.ADMIN_FULL,
    )
```

---

## Policy-Based Authorization — Casbin Overview

For very complex scenarios (row-level security, resource-specific rules), a **policy engine** is more appropriate than plain RBAC.

**Casbin** is the most popular Python/Go policy engine. It separates the *model* (what kind of authorization) from the *policy* (specific rules).

### Casbin Model File (`rbac_model.conf`)

```ini
[request_definition]
r = sub, obj, act

[policy_definition]
p = sub, obj, act

[role_definition]
g = _, _

[policy_effect]
e = some(where (p.eft == allow))

[matchers]
m = g(r.sub, p.sub) && r.obj == p.obj && r.act == p.act
```

### Casbin Policy File (`rbac_policy.csv`)

```
# Role assignments
g, alice, admin
g, bob, manager
g, carol, viewer

# Permissions
p, admin,   /users,   GET
p, admin,   /users,   POST
p, admin,   /users,   DELETE
p, manager, /users,   GET
p, viewer,  /users,   GET
p, viewer,  /reports, GET
```

### Using Casbin in FastAPI

```python
from casbin import AsyncEnforcer
from fastapi import Depends, HTTPException

enforcer = AsyncEnforcer("rbac_model.conf", "rbac_policy.csv")


def require_casbin(resource: str, action: str):
    async def dependency(current_user = Depends(get_current_user)):
        allowed = await enforcer.enforce(
            current_user.email,
            resource,
            action,
        )
        if not allowed:
            raise HTTPException(403, f"Access denied to {action} {resource}")
        return current_user
    return dependency


@router.get("/users", dependencies=[Depends(require_casbin("/users", "GET"))])
async def list_users(): ...
```

> **Why This Matters**: Casbin is overkill for most apps. Use plain RBAC (what you built in the intermediate module) unless you need complex conditions, resource-level policies, or ABAC. The rule: start simple, add complexity only when forced to.

---

## Multi-Tenant RBAC

In a SaaS application, each **tenant** (organization/company) has its own isolated user base and roles. A user might be Admin in Tenant A but only a Viewer in Tenant B.

```
┌─────────────────────────────────────────────────────────────────────┐
│                     MULTI-TENANT STRUCTURE                          │
│                                                                     │
│   Platform Level (Super Admin only)                                 │
│   ├── Tenant: AcmeCorp                                              │
│   │   ├── alice → Admin (within AcmeCorp)                           │
│   │   ├── bob   → Manager (within AcmeCorp)                         │
│   │   └── carol → Viewer (within AcmeCorp)                          │
│   │                                                                 │
│   └── Tenant: Globex                                                │
│       ├── alice → Viewer (within Globex!)  ← different role!        │
│       └── dave  → Admin (within Globex)                             │
└─────────────────────────────────────────────────────────────────────┘
```

### Schema Changes for Multi-Tenancy

```sql
CREATE TABLE tenants (
    id         SERIAL PRIMARY KEY,
    name       VARCHAR(255) UNIQUE NOT NULL,
    is_active  BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Add tenant scope to user_roles
ALTER TABLE user_roles ADD COLUMN tenant_id INTEGER REFERENCES tenants(id);

-- Index for tenant-scoped queries
CREATE INDEX idx_user_roles_tenant ON user_roles(user_id, tenant_id);
```

### Tenant-Scoped Permission Check

```python
def require_permission_in_tenant(permission_name: str):
    async def dependency(
        tenant_id: int,  # from path parameter or JWT claim
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        service = PermissionService(db)
        # Check permission within the specific tenant context
        has_perm = await service.check_permission_in_tenant(
            user_id=current_user.id,
            permission_name=permission_name,
            tenant_id=tenant_id,
        )
        if not has_perm:
            raise HTTPException(403, f"Permission denied in this tenant")
        return current_user
    return dependency
```

### Extracting Tenant from JWT

When a user logs in, include their current tenant in the JWT claims:

```python
def create_access_token(user_id: int, tenant_id: int) -> str:
    payload = {
        "sub": str(user_id),
        "tenant_id": tenant_id,
        "exp": datetime.utcnow() + timedelta(hours=1),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")
```

---

## Comparing Real-World Authorization Systems

### AWS IAM Policy Structure

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AllowS3ReadInUsersPrefix",
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:ListBucket"],
      "Resource": [
        "arn:aws:s3:::company-bucket",
        "arn:aws:s3:::company-bucket/users/*"
      ],
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-1"
        }
      }
    },
    {
      "Sid": "DenyDeleteEverywhere",
      "Effect": "Deny",
      "Action": "s3:DeleteObject",
      "Resource": "*"
    }
  ]
}
```

**Lessons to steal for your system:**
- `Effect: Allow/Deny` — explicit deny beats implicit allow (implement this in your policy engine)
- `Resource` scoping — permissions scoped to specific objects, not just types
- `Condition` — ABAC-style conditions on top of RBAC

### Azure RBAC

Azure uses **built-in roles** (like Owner, Contributor, Reader) and **custom roles** with fine-grained permissions:

```json
{
  "Name": "Virtual Machine Contributor",
  "Actions": [
    "Microsoft.Compute/virtualMachines/*",
    "Microsoft.Network/networkInterfaces/*"
  ],
  "NotActions": [
    "Microsoft.Compute/virtualMachines/delete"
  ],
  "AssignableScopes": ["/subscriptions/{subscriptionId}"]
}
```

**Lesson**: `NotActions` — explicit permission revocation even within broader grants. You can implement this with a `DENY` permission type in your system.

### GitHub Repository Permissions

```
Organization level:
  Owner → full org control
  Member → limited org access

Repository level (per repo):
  Admin → full repo control
  Maintain → manage repo without sensitive settings
  Write → push code
  Triage → manage issues/PRs
  Read → view only

Effective permission = max(org_role_permissions, repo_role_permissions)
```

**Lesson**: Scoped roles at different resource levels. A user can have different roles for different repositories.

### Google Drive Sharing Model

```
Item-level roles:
  Owner      → full control, can change sharing
  Editor     → can modify content
  Commenter  → can add comments only
  Viewer     → read-only

Inheritance:
  Folder sharing flows down to all children
  Child items can have more restrictive permissions
  Child items CANNOT have less restrictive than parent (by default)
```

**Lesson**: Permission inheritance on resource hierarchy (folder → file). This is resource-level RBAC combined with ACL.

---

## Building a Simple Policy Engine From Scratch

A policy engine evaluates rules to make authorization decisions. Here is a minimal one:

```python
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable


class Effect(Enum):
    ALLOW = "allow"
    DENY = "deny"


@dataclass
class PolicyRule:
    """A single authorization rule."""
    subjects: set[str]       # roles or user IDs this rule applies to
    resources: set[str]      # resources this rule applies to (use "*" for all)
    actions: set[str]        # actions this rule applies to (use "*" for all)
    effect: Effect           # ALLOW or DENY
    conditions: list[Callable[..., bool]] = field(default_factory=list)

    def matches(
        self,
        subject: str,
        resource: str,
        action: str,
        context: dict | None = None,
    ) -> bool:
        subject_match = subject in self.subjects or "*" in self.subjects
        resource_match = resource in self.resources or "*" in self.resources
        action_match = action in self.actions or "*" in self.actions

        if not (subject_match and resource_match and action_match):
            return False

        # Evaluate optional conditions
        for condition in self.conditions:
            if not condition(context or {}):
                return False

        return True


class PolicyEngine:
    """
    Evaluates a list of PolicyRules.
    Rules are evaluated in order. Explicit DENY always wins.
    """

    def __init__(self) -> None:
        self._rules: list[PolicyRule] = []

    def add_rule(self, rule: PolicyRule) -> None:
        self._rules.append(rule)

    def evaluate(
        self,
        subject: str,
        resource: str,
        action: str,
        context: dict | None = None,
    ) -> tuple[Effect, str]:
        """
        Returns (Effect.ALLOW, reason) or (Effect.DENY, reason).
        Explicit DENY always overrides any ALLOW.
        """
        matched_allow = False
        allow_reason = ""

        for rule in self._rules:
            if rule.matches(subject, resource, action, context):
                if rule.effect == Effect.DENY:
                    # Explicit deny — stop immediately
                    return Effect.DENY, f"Denied by rule: {rule}"
                elif rule.effect == Effect.ALLOW:
                    matched_allow = True
                    allow_reason = f"Allowed by rule: {rule}"

        if matched_allow:
            return Effect.ALLOW, allow_reason

        # Default deny — no matching allow rule
        return Effect.DENY, "No matching allow rule found (default deny)"


# Example usage
engine = PolicyEngine()

# Admin can do anything
engine.add_rule(PolicyRule(
    subjects={"admin"},
    resources={"*"},
    actions={"*"},
    effect=Effect.ALLOW,
))

# Manager can read/export reports
engine.add_rule(PolicyRule(
    subjects={"manager"},
    resources={"reports"},
    actions={"read", "export"},
    effect=Effect.ALLOW,
))

# Nobody can delete during maintenance window
def not_maintenance_window(ctx: dict) -> bool:
    return not ctx.get("maintenance_mode", False)

engine.add_rule(PolicyRule(
    subjects={"*"},
    resources={"*"},
    actions={"delete"},
    effect=Effect.DENY,
    conditions=[not_maintenance_window],
))

# Test
effect, reason = engine.evaluate("admin", "users", "delete", {"maintenance_mode": True})
print(f"{effect}: {reason}")   # DENY: Denied by rule: ...

effect, reason = engine.evaluate("admin", "users", "read", {})
print(f"{effect}: {reason}")   # ALLOW: Allowed by rule: ...
```

---

## Audit Logging for Authorization Decisions

Every authorization decision must be logged. This is required for:
- Security incident investigation
- Compliance audits (SOC 2, ISO 27001, HIPAA)
- Debugging access issues

```sql
CREATE TABLE authorization_audit_log (
    id            BIGSERIAL PRIMARY KEY,
    user_id       INTEGER NOT NULL REFERENCES users(id),
    permission    VARCHAR(200) NOT NULL,
    resource_type VARCHAR(100),
    resource_id   INTEGER,
    decision      VARCHAR(10) NOT NULL CHECK (decision IN ('ALLOW', 'DENY')),
    reason        TEXT,
    ip_address    INET,
    user_agent    TEXT,
    request_path  TEXT,
    request_method VARCHAR(10),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Index for efficient querying by user and time
CREATE INDEX idx_audit_log_user_time ON authorization_audit_log(user_id, created_at DESC);
CREATE INDEX idx_audit_log_decision ON authorization_audit_log(decision, created_at DESC);
```

```python
async def log_authorization_event(
    db: AsyncSession,
    user_id: int,
    permission: str,
    decision: str,   # "ALLOW" or "DENY"
    request: Request | None = None,
    reason: str = "",
) -> None:
    """Write an authorization event to the audit log."""
    ip = request.client.host if request else None
    ua = request.headers.get("user-agent") if request else None
    path = str(request.url.path) if request else None
    method = request.method if request else None

    await db.execute(
        """
        INSERT INTO authorization_audit_log
            (user_id, permission, decision, reason, ip_address, user_agent,
             request_path, request_method)
        VALUES (:uid, :perm, :decision, :reason, :ip, :ua, :path, :method)
        """,
        {
            "uid": user_id, "perm": permission, "decision": decision,
            "reason": reason, "ip": ip, "ua": ua, "path": path, "method": method,
        },
    )
    await db.commit()
```

### Querying the Audit Log

```sql
-- Who has been denied access in the last hour?
SELECT u.email, a.permission, COUNT(*) as denial_count
FROM authorization_audit_log a
JOIN users u ON a.user_id = u.id
WHERE a.decision = 'DENY'
  AND a.created_at > NOW() - INTERVAL '1 hour'
GROUP BY u.email, a.permission
ORDER BY denial_count DESC;

-- All actions by a specific user today
SELECT * FROM authorization_audit_log
WHERE user_id = 42
  AND created_at > NOW() - INTERVAL '1 day'
ORDER BY created_at DESC;
```

---

## Summary

You now have enterprise-grade authorization knowledge:
- **Permission inheritance** via recursive role hierarchy (CTE query)
- **Dynamic one-off permissions** via `user_permissions` table
- **Policy engines** — building one from scratch and using Casbin
- **Multi-tenant RBAC** — tenant-scoped roles for SaaS applications
- **Real-world authorization** — AWS IAM, Azure RBAC, GitHub, Google Drive
- **Audit logging** — every decision recorded for compliance

The next step is integrating these concepts with the Architecture phases (Phase 8) to understand where authorization logic belongs in a clean architecture.
