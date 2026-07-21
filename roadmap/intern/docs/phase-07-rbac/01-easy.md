# 🟢 Easy — Understanding RBAC

## The Full Authorization Flow

Before writing a single line of code, understand the pipeline that every authorization check goes through:

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                     COMPLETE AUTHORIZATION PIPELINE                          │
│                                                                              │
│  HTTP Request                                                                │
│      │                                                                       │
│      ▼                                                                       │
│  ┌─────────────────┐                                                         │
│  │ AUTHENTICATION  │  ← Phase 6: Verify JWT token signature & expiry        │
│  │                 │    Extract user_id from token payload                  │
│  └────────┬────────┘                                                         │
│           │                                                                  │
│           ▼                                                                  │
│  ┌─────────────────┐                                                         │
│  │    IDENTITY     │  ← Load User record from database                      │
│  │                 │    user = { id: 42, email: "alice@co.com" }            │
│  └────────┬────────┘                                                         │
│           │                                                                  │
│           ▼                                                                  │
│  ┌─────────────────┐                                                         │
│  │     ROLES       │  ← Load roles assigned to this user                   │
│  │                 │    roles = ["manager", "report_viewer"]                │
│  └────────┬────────┘                                                         │
│           │                                                                  │
│           ▼                                                                  │
│  ┌─────────────────┐                                                         │
│  │  PERMISSIONS    │  ← Expand roles into flat permission set               │
│  │                 │    perms = ["users:read", "reports:export", ...]       │
│  └────────┬────────┘                                                         │
│           │                                                                  │
│           ▼                                                                  │
│  ┌─────────────────┐                                                         │
│  │    POLICY       │  ← Does the user's permission set satisfy the         │
│  │                 │    requirement for this specific endpoint?             │
│  └────────┬────────┘                                                         │
│           │                                                                  │
│           ▼                                                                  │
│  ┌─────────────────┐                                                         │
│  │  DECISION       │  ← ALLOW or DENY                                       │
│  │  ALLOW / DENY   │    200 OK or 403 Forbidden                             │
│  └─────────────────┘                                                         │
└──────────────────────────────────────────────────────────────────────────────┘
```

This pipeline runs on **every single request** to a protected endpoint. Later in this module you will learn how to make it fast using Redis caching.

---

## Authentication vs Authorization — Practical Examples

These two words are used interchangeably by non-engineers. You must never confuse them.

| Scenario | Authentication | Authorization |
|----------|---------------|---------------|
| You log into Gmail | ✅ You proved you are alice@gmail.com | — |
| You try to read Bob's email | — | ❌ Denied — you can only read your own |
| Admin logs into your SaaS app | ✅ Identity confirmed via JWT | — |
| Admin tries to delete a user | — | ✅ Allowed — admin has `users:delete` permission |
| Regular user tries to delete a user | — | ❌ Denied — missing `users:delete` permission |
| You log into AWS console | ✅ MFA passed, identity confirmed | — |
| You try to launch an EC2 instance | — | ✅ Checked — IAM policy allows `ec2:RunInstances` |
| You try to access another team's S3 bucket | — | ❌ Denied — IAM policy does not include that bucket |

### The key insight

> Authentication asks: **"Are you who you say you are?"**
> Authorization asks: **"Are you allowed to do what you are trying to do?"**

You can have authentication without authorization (any logged-in user can do anything — common in tiny apps, terrible at scale). You cannot have meaningful authorization without authentication (how would you know *whose* permissions to check?).

---

## What Is a Role?

A **role** is a named collection of permissions that can be assigned to users. Instead of saying "Alice has permission X, Y, Z and Bob has permission X, Y", you say "Alice and Bob are both Managers and Managers have permissions X, Y. Alice is also a Report Viewer and Report Viewers have permission Z."

### Common Roles in a SaaS Application

```
┌─────────────────────────────────────────────────────────────────┐
│ ROLE HIERARCHY (top = most privileged)                          │
│                                                                 │
│  Super Admin                                                    │
│  ├── Manages the entire platform                                │
│  ├── Can impersonate any user                                   │
│  ├── Billing, infrastructure settings                           │
│  └── Rarely assigned — often only internal ops team            │
│                                                                 │
│  Admin                                                          │
│  ├── Manages users within their organization                    │
│  ├── Creates/deletes accounts                                   │
│  ├── Views all reports                                          │
│  └── Cannot access billing unless also Super Admin             │
│                                                                 │
│  Manager                                                        │
│  ├── Views and manages their team's data                        │
│  ├── Exports reports                                            │
│  ├── Creates tasks, assigns work                                │
│  └── Cannot manage other managers                               │
│                                                                 │
│  Employee                                                       │
│  ├── Reads and writes their own data                            │
│  ├── Views team-level reports                                   │
│  └── Cannot export or delete                                    │
│                                                                 │
│  Viewer                                                         │
│  ├── Read-only access to shared content                         │
│  └── No write, update, or delete capabilities                   │
│                                                                 │
│  Guest                                                          │
│  ├── Unauthenticated or newly registered                        │
│  └── Access to public content only                              │
└─────────────────────────────────────────────────────────────────┘
```

---

## What Is a Permission?

A **permission** is the atomic unit of authorization. It represents a single allowed action on a specific resource.

### Permission Naming Convention

The industry standard is `resource:action` format:

```
users:create         → create a new user
users:read           → view user profiles
users:update         → modify user data
users:delete         → delete a user account
users:export         → export user list to CSV

reports:read         → view reports
reports:export       → download/export reports
reports:create       → generate new reports

settings:read        → view app settings
settings:update      → change app settings

billing:read         → view billing info
billing:update       → change payment method
billing:cancel       → cancel subscription

admin:impersonate    → log in as another user
admin:audit_logs     → view security audit trail
```

### Why `resource:action` Format?

1. **Readable**: `reports:export` is self-documenting
2. **Groupable**: easy to grant all `reports:*` permissions
3. **Queryable**: `SELECT * FROM permissions WHERE name LIKE 'reports:%'`
4. **Consistent**: every engineer on the team uses the same format

---

## Role-Permission Mapping Matrix

This is the source of truth for your authorization system. In production, this lives in the database. Here is a typical SaaS application matrix:

```
┌────────────────────┬───────────┬───────┬─────────┬──────────┬────────┬───────┐
│ Permission         │ SuperAdmin│ Admin │ Manager │ Employee │ Viewer │ Guest │
├────────────────────┼───────────┼───────┼─────────┼──────────┼────────┼───────┤
│ users:create       │     ✅    │   ✅  │    ❌   │    ❌    │   ❌   │   ❌  │
│ users:read         │     ✅    │   ✅  │    ✅   │    ✅    │   ✅   │   ❌  │
│ users:update       │     ✅    │   ✅  │    ✅   │  own only│   ❌   │   ❌  │
│ users:delete       │     ✅    │   ✅  │    ❌   │    ❌    │   ❌   │   ❌  │
│ users:export       │     ✅    │   ✅  │    ✅   │    ❌    │   ❌   │   ❌  │
├────────────────────┼───────────┼───────┼─────────┼──────────┼────────┼───────┤
│ reports:read       │     ✅    │   ✅  │    ✅   │    ✅    │   ✅   │   ❌  │
│ reports:create     │     ✅    │   ✅  │    ✅   │    ❌    │   ❌   │   ❌  │
│ reports:export     │     ✅    │   ✅  │    ✅   │    ❌    │   ❌   │   ❌  │
│ reports:delete     │     ✅    │   ✅  │    ❌   │    ❌    │   ❌   │   ❌  │
├────────────────────┼───────────┼───────┼─────────┼──────────┼────────┼───────┤
│ settings:read      │     ✅    │   ✅  │    ✅   │    ❌    │   ❌   │   ❌  │
│ settings:update    │     ✅    │   ✅  │    ❌   │    ❌    │   ❌   │   ❌  │
├────────────────────┼───────────┼───────┼─────────┼──────────┼────────┼───────┤
│ billing:read       │     ✅    │   ❌  │    ❌   │    ❌    │   ❌   │   ❌  │
│ billing:update     │     ✅    │   ❌  │    ❌   │    ❌    │   ❌   │   ❌  │
├────────────────────┼───────────┼───────┼─────────┼──────────┼────────┼───────┤
│ admin:impersonate  │     ✅    │   ❌  │    ❌   │    ❌    │   ❌   │   ❌  │
│ admin:audit_logs   │     ✅    │   ✅  │    ❌   │    ❌    │   ❌   │   ❌  │
└────────────────────┴───────────┴───────┴─────────┴──────────┴────────┴───────┘
```

> **Why This Matters**: This matrix is your authorization contract. Product managers define it, engineers implement it, security teams audit it. Storing it in a database means you can change permissions at runtime without redeploying code.

---

## Why RBAC Beats Hardcoded Checks

### The Trap Every Junior Engineer Falls Into

```python
# ❌ TERRIBLE — what you see in many early-stage startups

@router.delete("/users/{user_id}")
async def delete_user(user_id: int, current_user = Depends(get_current_user)):
    # Hardcoded user ID check — breaks when admin changes
    if current_user.id not in [1, 5, 23]:
        raise HTTPException(status_code=403)

    # Hardcoded email check — breaks when people leave the company
    if current_user.email != "admin@company.com":
        raise HTTPException(status_code=403)

    # Role string buried in logic — inconsistent with other endpoints
    if current_user.role != "admin":
        raise HTTPException(status_code=403)
```

Problems with this approach:
1. Adding a new admin requires a code change + deployment
2. Different endpoints use different checks — inconsistent
3. No audit trail of authorization decisions
4. Cannot revoke access without code change
5. Unit testing requires mocking specific user IDs
6. Impossible to answer "who can delete users?" without reading every endpoint

### The RBAC Way

```python
# ✅ CORRECT — declarative, database-driven

@router.delete("/users/{user_id}",
               dependencies=[Depends(require_permission("users:delete"))])
async def delete_user(user_id: int):
    # No authorization code here — it's handled by the dependency
    ...
```

Benefits:
1. Granting `users:delete` to a new admin is a database `INSERT` — no deployment
2. Every endpoint uses the same pattern
3. Every denial is logged automatically by the dependency
4. Revoking access is a database `DELETE` — instant
5. Unit tests inject a mock user with known permissions
6. Answering "who can delete users?" is one SQL query

---

## Real-World Examples

### GitHub Repository Permissions

GitHub uses a hybrid RBAC/ACL model. Each repository has roles scoped to that repo:

```
Repository Role: Read
  → view code, issues, pull requests

Repository Role: Triage
  → Read + manage issues/PRs without write access

Repository Role: Write
  → Triage + push to non-protected branches

Repository Role: Maintain
  → Write + manage repo settings (excluding sensitive settings)

Repository Role: Admin
  → Full control including sensitive settings, delete repo
```

Notice: these roles are **per-repository**, not global. This is RBAC with **resource scoping** — a concept you will implement in Phase 7 Advanced.

### Google Drive Sharing

```
File/Folder sharing levels:
  Viewer     → Can view (read only)
  Commenter  → Can view and comment
  Editor     → Can view, comment, and edit
  Owner      → Full control, can share with others, delete

Organization level:
  Anyone with the link → Public (no auth required)
  Anyone in domain     → Requires Google Workspace account
  Specific people      → Named users only
```

This is ACL + RBAC combined. The sharing level (Viewer/Editor/Owner) is role-like. The specific people list is ACL-like.

### AWS IAM

AWS IAM is full ABAC/RBAC. Every API call checks an IAM policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject"
      ],
      "Resource": "arn:aws:s3:::my-bucket/*",
      "Condition": {
        "StringEquals": {
          "s3:prefix": ["uploads/"]
        }
      }
    }
  ]
}
```

Notice the parallels to what you are building:
- `Effect: Allow/Deny` → your `ALLOW/DENY` decision
- `Action: s3:GetObject` → your `resource:action` permission names
- `Resource:` → resource-level scoping
- `Condition:` → ABAC-style attribute conditions

---

## Mental Model: The Badge System

Think of RBAC like a physical office badge system:

```
┌─────────────────────────────────────────────────────────────────┐
│                    OFFICE BADGE ANALOGY                         │
│                                                                 │
│  Employee (User) → Badge (JWT Token) → Color/Level (Role)      │
│                                                                 │
│  Red Badge    (Super Admin)  → Opens every door                 │
│  Orange Badge (Admin)        → Opens most doors, not vault      │
│  Blue Badge   (Employee)     → Opens office floors only         │
│  White Badge  (Guest/Visitor)→ Lobby only, escorted             │
│                                                                 │
│  When you try to open a door (access endpoint):                 │
│    Scanner reads your badge (check JWT → get roles)             │
│    Looks up what color can open this door (check permission)    │
│    Beeps green or red (ALLOW or DENY)                           │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Key Vocabulary

| Term | Definition |
|------|-----------|
| **Principal** | The entity requesting access (a user, service account, API key) |
| **Resource** | The thing being accessed (endpoint, file, database record) |
| **Action** | What the principal wants to do (read, write, delete) |
| **Role** | A named set of permissions assigned to principals |
| **Permission** | An atomic grant to perform an action on a resource |
| **Policy** | Rules that determine how permissions combine to make a decision |
| **Grant** | Assigning a role or permission to a principal |
| **Revoke** | Removing a role or permission from a principal |
| **Privilege Escalation** | A bug where a user gains more permissions than intended |
| **Least Privilege** | Security principle: grant only the minimum permissions needed |

---

## Summary

- **Authentication** = who are you → **Authorization** = what can you do
- **Roles** are named bundles of permissions assigned to users
- **Permissions** are atomic `resource:action` grants
- The RBAC pipeline: Identity → Roles → Permissions → Policy → Decision
- Hardcoded checks are unmaintainable; database-driven RBAC scales to any size
- Real systems (GitHub, AWS, Google Drive) all use variations of these concepts

**Next**: [02-intermediate.md](./02-intermediate.md) — Implement this in FastAPI with a real database schema.
