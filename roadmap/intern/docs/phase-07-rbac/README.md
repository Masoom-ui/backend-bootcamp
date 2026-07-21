# Phase 7: RBAC & Authorization

## What This Module Is About

In Phase 6 you implemented **authentication** — verifying *who* the user is via JWT tokens. This module answers the next question: **once we know who the user is, what are they allowed to do?**

That question is **authorization**, and it is an entirely separate concern from authentication. Conflating the two is one of the most common design mistakes in enterprise software.

---

## The Core Distinction

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                 │
│   AUTHENTICATION          AUTHORIZATION                         │
│   ──────────────          ─────────────                         │
│   "Who are you?"          "What can you do?"                    │
│                                                                 │
│   Proves identity         Grants or denies access               │
│   Login / JWT             Roles / Permissions / Policies        │
│   Phase 6 ✅              Phase 7 ← you are here                │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Authorization Models — Choosing the Right One

There are three dominant authorization models in production systems. Understanding when to use each is a sign of engineering maturity.

### 1. ACL — Access Control List

The simplest model. Each resource has a list of users who can access it.

```
File "report.pdf":
  - alice → read, write
  - bob   → read
  - carol → read, write, delete
```

**Good for:** File systems, simple sharing (Google Drive at its core)
**Bad for:** Large user bases — maintaining per-resource lists becomes unmanageable

### 2. RBAC — Role-Based Access Control

Users are assigned **roles**. Roles have **permissions**. You check permissions, not individual users.

```
User alice  → Role: Manager
Role Manager → Permissions: [view_reports, export_data, manage_team]
```

**Good for:** Most enterprise applications — SaaS, internal tools, APIs
**Bad for:** Very fine-grained access (row-level security)

### 3. ABAC — Attribute-Based Access Control

Access decisions are based on **attributes** of the user, resource, and environment.

```
Policy: Allow access IF
  user.department == resource.department
  AND user.clearance_level >= resource.sensitivity
  AND time.hour BETWEEN 8 AND 18
```

**Good for:** Complex compliance requirements, government systems, healthcare
**Bad for:** Simple apps — over-engineering

---

## Why This Module Matters

### The Cost of Getting Authorization Wrong

- **Security breaches**: A user accessing another user's data is a GDPR violation
- **Privilege escalation**: A regular user performing admin actions
- **Audit failures**: No record of who accessed what when
- **Refactoring hell**: Hardcoded `if user.id == 1:` checks scattered everywhere

### What Good Authorization Looks Like

```python
# ❌ Bad — hardcoded, unscalable, unmaintainable
@router.delete("/users/{user_id}")
async def delete_user(user_id: int, current_user = Depends(get_current_user)):
    if current_user.email != "admin@company.com":  # NEVER do this
        raise HTTPException(403)
    ...

# ✅ Good — declarative, database-driven, auditable
@router.delete("/users/{user_id}",
               dependencies=[Depends(require_permission("users:delete"))])
async def delete_user(user_id: int):
    ...
```

---

## Module Structure

| File | Difficulty | Topic |
|------|-----------|-------|
| [01-easy.md](./01-easy.md) | 🟢 Easy | Understanding RBAC — concepts, roles, permissions |
| [02-intermediate.md](./02-intermediate.md) | 🟡 Intermediate | Implementing RBAC in FastAPI with database |
| [03-advanced.md](./03-advanced.md) | 🔴 Advanced | Policy engine, multi-tenancy, enterprise patterns |

## Code References

| File | Description |
|------|-------------|
| [rbac_models.py](../../code-refs/phase-07-rbac/rbac_models.py) | SQLAlchemy models for roles, permissions, mappings |
| [rbac_dependencies.py](../../code-refs/phase-07-rbac/rbac_dependencies.py) | FastAPI dependency injection for authorization |
| [permission_service.py](../../code-refs/phase-07-rbac/permission_service.py) | Service layer for permission management |

---

## Prerequisites

Before starting this module, ensure you have completed:
- Phase 6: Authentication & JWT (you must understand `get_current_user`)
- Phase 4: Database with SQLAlchemy
- Phase 5: FastAPI dependency injection

---

## Learning Outcomes

By the end of this module you will be able to:

1. Design a normalized RBAC database schema
2. Implement permission-checking FastAPI dependencies
3. Protect any endpoint with declarative permission requirements
4. Cache permissions in Redis to avoid N+1 database queries
5. Implement permission inheritance and hierarchical roles
6. Explain the difference between RBAC, ABAC, and ACL to a technical interviewer
7. Audit authorization decisions for compliance
