# Step 3 — Complete API Design

> **Phase connection:** This draws from Phase 2 (FastAPI routing), Phase 4 (Pydantic), Phase 5 (Auth), and Phase 14 (API design patterns). The API contract is the most important document in a backend project — once consumers depend on it, breaking changes are costly.

---

## Design Principles

1. **Versioned from day one** — all endpoints live under `/api/v1/`. When you need breaking changes, introduce `/api/v2/` without breaking existing clients.
2. **Consistent response envelope** — every response follows the same shape: `{data: ..., meta: ..., errors: [...]}`.
3. **HTTP semantics** — `GET` is read-only, `POST` creates, `PUT` replaces, `PATCH` partially updates, `DELETE` removes. Don't use `POST` for everything.
4. **Meaningful HTTP status codes** — `200 OK`, `201 Created`, `204 No Content`, `400 Bad Request`, `401 Unauthorized`, `403 Forbidden`, `404 Not Found`, `409 Conflict`, `422 Unprocessable Entity`, `429 Too Many Requests`.
5. **Pagination on all list endpoints** — no endpoint returns an unbounded list.

---

## Standard Response Schemas

```python
# All list responses
{
  "data": [...],
  "meta": {
    "total": 150,
    "page": 1,
    "per_page": 20,
    "pages": 8
  }
}

# Single resource
{
  "data": { ... }
}

# Error response
{
  "detail": "Leave request not found",
  "code": "LEAVE_REQUEST_NOT_FOUND",    # Machine-readable error code
  "field": null                          # Set if error is field-specific
}

# Validation error (422)
{
  "detail": [
    {"loc": ["body", "email"], "msg": "value is not a valid email", "type": "value_error.email"}
  ]
}
```

---

## Authentication Endpoints

Base path: `POST /api/v1/auth/`

---

### `POST /api/v1/auth/register`

Register a new user. Sends email verification link.

**Permission required:** None (public)

**Rate limit:** 5 requests per hour per IP

**Request body:**
```json
{
  "email": "jane.smith@company.com",
  "password": "SecurePass123!",
  "first_name": "Jane",
  "last_name": "Smith"
}
```

**Password rules:**
- Minimum 8 characters
- At least one uppercase letter
- At least one lowercase letter
- At least one digit
- At least one special character

**Response `201 Created`:**
```json
{
  "data": {
    "id": "018d4f2a-1b3c-...",
    "email": "jane.smith@company.com",
    "first_name": "Jane",
    "last_name": "Smith",
    "is_verified": false,
    "created_at": "2024-01-15T10:30:00Z"
  }
}
```

**Error responses:**
- `409 Conflict` — email already registered
- `422 Unprocessable Entity` — validation errors

---

### `POST /api/v1/auth/login`

Authenticate and receive tokens.

**Permission required:** None (public)

**Rate limit:** 10 requests per 15 minutes per IP

**Request body:**
```json
{
  "email": "jane.smith@company.com",
  "password": "SecurePass123!",
  "device_info": "Chrome on macOS"    // Optional
}
```

**Response `200 OK`:**
```json
{
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "refresh_token": "a1b2c3d4e5f6...",
    "token_type": "bearer",
    "expires_in": 900,
    "user": {
      "id": "018d4f2a-...",
      "email": "jane.smith@company.com",
      "first_name": "Jane",
      "last_name": "Smith",
      "roles": ["employee"],
      "is_verified": true
    }
  }
}
```

**Error responses:**
- `401 Unauthorized` — invalid credentials
- `403 Forbidden` — account not verified
- `403 Forbidden` — account locked (with `locked_until` in response)

---

### `POST /api/v1/auth/logout`

Revoke the current refresh token.

**Permission required:** Authenticated (Bearer token)

**Request body:**
```json
{
  "refresh_token": "a1b2c3d4e5f6..."
}
```

**Response `204 No Content`**

---

### `POST /api/v1/auth/refresh`

Exchange a valid refresh token for a new access token + refresh token.

**Permission required:** None (uses refresh token in body)

**Note:** This implements token rotation — the old refresh token is revoked, a new one is issued. This prevents refresh token reuse attacks.

**Request body:**
```json
{
  "refresh_token": "a1b2c3d4e5f6..."
}
```

**Response `200 OK`:**
```json
{
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "refresh_token": "newtoken123...",
    "token_type": "bearer",
    "expires_in": 900
  }
}
```

**Error responses:**
- `401 Unauthorized` — refresh token invalid or expired

---

### `POST /api/v1/auth/forgot-password`

Send a password reset email.

**Permission required:** None (public)

**Rate limit:** 3 requests per hour per email address

**Request body:**
```json
{
  "email": "jane.smith@company.com"
}
```

**Response `200 OK`:** Always returns 200, even if email doesn't exist (security: don't reveal whether email is registered)
```json
{
  "data": {
    "message": "If that email is registered, you will receive a reset link shortly."
  }
}
```

---

### `POST /api/v1/auth/reset-password/{token}`

Reset password using token from email.

**Permission required:** None (uses URL token)

**Request body:**
```json
{
  "new_password": "NewSecurePass456!",
  "confirm_password": "NewSecurePass456!"
}
```

**Response `200 OK`:**
```json
{
  "data": {
    "message": "Password reset successfully. Please log in."
  }
}
```

**Error responses:**
- `400 Bad Request` — token expired or already used
- `422 Unprocessable Entity` — passwords don't match or too weak

---

### `POST /api/v1/auth/verify-email/{token}`

Verify email address from the link sent after registration.

**Permission required:** None

**Response `200 OK`:**
```json
{
  "data": {
    "message": "Email verified successfully.",
    "user": { "id": "...", "email": "..." }
  }
}
```

---

### `GET /api/v1/auth/me`

Get the currently authenticated user.

**Permission required:** Authenticated

**Response `200 OK`:**
```json
{
  "data": {
    "id": "018d4f2a-...",
    "email": "jane.smith@company.com",
    "first_name": "Jane",
    "last_name": "Smith",
    "is_active": true,
    "is_verified": true,
    "roles": [
      {"name": "manager", "department": "Engineering"},
      {"name": "employee", "department": null}
    ],
    "permissions": ["leave_requests:approve", "users:read", ...],
    "profile": {
      "phone": "+1-555-0123",
      "avatar_url": "https://...",
      "designation": "Senior Software Engineer"
    },
    "created_at": "2024-01-15T10:30:00Z"
  }
}
```

---

## User Endpoints

Base path: `/api/v1/users/`

---

### `GET /api/v1/users`

List all users with filters and pagination. **Admin only.**

**Permission required:** `users:read` (Admin+)

**Query parameters:**
```
?page=1
&per_page=20
&search=jane                    // Search by name or email
&department_id=uuid
&is_active=true
&is_verified=true
&role=manager
&sort=created_at
&order=desc
```

**Response `200 OK`:**
```json
{
  "data": [
    {
      "id": "...",
      "email": "jane@...",
      "first_name": "Jane",
      "last_name": "Smith",
      "is_active": true,
      "roles": ["manager"],
      "department": {"id": "...", "name": "Engineering"},
      "created_at": "2024-01-15T10:30:00Z"
    }
  ],
  "meta": { "total": 150, "page": 1, "per_page": 20, "pages": 8 }
}
```

---

### `POST /api/v1/users`

Create a new user (admin bypasses email verification flow).

**Permission required:** `users:create` (Admin+)

**Request body:**
```json
{
  "email": "new.employee@company.com",
  "first_name": "New",
  "last_name": "Employee",
  "department_id": "uuid",
  "role": "employee",
  "employee_id": "EMP-2024-001",
  "designation": "Junior Developer",
  "join_date": "2024-02-01",
  "send_welcome_email": true
}
```

**Response `201 Created`:** Full user object with temporary password in email

---

### `GET /api/v1/users/{user_id}`

Get a specific user.

**Permission required:** 
- `users:read` (Admin+) for any user
- Authenticated (for own profile only)

**Response `200 OK`:** Full user object

---

### `PUT /api/v1/users/{user_id}`

Update a user. Full replacement of updatable fields.

**Permission required:** 
- `users:update` (Admin+) for any user
- Authenticated for own profile (limited fields)

**Request body:**
```json
{
  "first_name": "Jane",
  "last_name": "Smith-Johnson",
  "is_active": true
}
```

---

### `DELETE /api/v1/users/{user_id}`

Soft-delete a user.

**Permission required:** `users:delete` (Admin+)

**Business rules:**
- Cannot delete yourself
- Cannot delete the last Super Admin
- Sets `deleted_at`, keeps record

**Response `204 No Content`**

---

### `GET /api/v1/users/{user_id}/permissions`

Get all effective permissions for a user (from all their roles).

**Permission required:** Admin+, or own user

**Response `200 OK`:**
```json
{
  "data": {
    "roles": ["manager", "employee"],
    "permissions": [
      {"resource": "leave_requests", "action": "approve"},
      {"resource": "users", "action": "read"},
      ...
    ]
  }
}
```

---

### `POST /api/v1/users/{user_id}/roles`

Assign a role to a user.

**Permission required:** `roles:assign` (Admin+)

**Request body:**
```json
{
  "role_id": "uuid",
  "department_id": "uuid"    // Optional — for scoped roles
}
```

---

## Department Endpoints

Base path: `/api/v1/departments/`

---

### `GET /api/v1/departments`

**Permission required:** Authenticated

**Response:** Hierarchical list of departments with member counts

---

### `POST /api/v1/departments`

**Permission required:** `departments:create` (Admin+)

**Request body:**
```json
{
  "name": "Platform Engineering",
  "code": "PLAT",
  "description": "Infrastructure and platform team",
  "parent_department_id": "uuid",    // Optional
  "manager_id": "uuid"               // Optional
}
```

---

### `GET /api/v1/departments/{dept_id}/members`

**Permission required:** Authenticated

**Response:** Paginated list of users in the department + sub-departments

---

### `GET /api/v1/departments/{dept_id}/teams`

**Permission required:** Authenticated

---

### `POST /api/v1/departments/{dept_id}/teams`

**Permission required:** `teams:create` (Manager of dept, or Admin+)

---

## Leave Management Endpoints

Base path: `/api/v1/leave/`

---

### `GET /api/v1/leave/types`

**Permission required:** Authenticated

**Response:** All active leave types with employee's current balance

---

### `GET /api/v1/leave/balance`

**Permission required:** Authenticated

Get current year leave balance for the authenticated user.

**Query params:** `?year=2024&user_id=uuid` (admin can specify user)

**Response `200 OK`:**
```json
{
  "data": [
    {
      "leave_type": {"id": "...", "name": "Annual Leave"},
      "year": 2024,
      "total_days": 20.0,
      "used_days": 7.0,
      "pending_days": 3.0,
      "available_days": 10.0,
      "carried_over": 2.0
    }
  ]
}
```

---

### `POST /api/v1/leave/requests`

Submit a leave request.

**Permission required:** Authenticated

**Request body:**
```json
{
  "leave_type_id": "uuid",
  "start_date": "2024-03-01",
  "end_date": "2024-03-05",
  "reason": "Annual vacation"
}
```

**Business rules:**
- `start_date` must be in the future (minimum 1 day notice, configurable)
- Must have sufficient balance
- No overlapping pending/approved requests

**Response `201 Created`:** Leave request with calculated `total_days`

---

### `GET /api/v1/leave/requests`

**Permission required:**
- Employee: own requests only
- Manager: team's requests  
- Admin+: all requests

**Query params:** `?status=pending&user_id=uuid&year=2024&page=1`

---

### `GET /api/v1/leave/requests/{request_id}`

**Permission required:** Owner, Manager of requester's dept, or Admin+

---

### `DELETE /api/v1/leave/requests/{request_id}`

Cancel a leave request (employee action).

**Permission required:** Owner only

**Business rules:**
- Can only cancel `pending` requests
- Can cancel `approved` requests if `start_date` is in the future

---

### `PUT /api/v1/leave/requests/{request_id}/approve`

Approve a leave request.

**Permission required:** `leave_requests:approve` + Manager of requester's department

**Request body:**
```json
{
  "comment": "Approved. Enjoy your vacation."    // Optional
}
```

**Side effects:**
- Moves `pending_days` to `used_days` in leave_balance
- Creates notification for employee
- Sends email via Celery

---

### `PUT /api/v1/leave/requests/{request_id}/reject`

Reject a leave request.

**Permission required:** `leave_requests:approve` + Manager of requester's department

**Request body:**
```json
{
  "reason": "Team is fully booked during this period."
}
```

---

### `GET /api/v1/leave/calendar`

Team leave calendar view.

**Permission required:** Authenticated (sees team's leaves; Manager sees dept)

**Query params:** `?month=3&year=2024&department_id=uuid`

**Response:** Days with who is on leave

---

## Attendance Endpoints

Base path: `/api/v1/attendance/`

---

### `POST /api/v1/attendance/check-in`

Record check-in for today.

**Permission required:** Authenticated

**Business rules:**
- Only one check-in per day
- Creates attendance record with status `present`

**Response `201 Created`:**
```json
{
  "data": {
    "id": "...",
    "date": "2024-01-15",
    "check_in": "2024-01-15T09:05:23Z",
    "check_out": null,
    "status": "present"
  }
}
```

---

### `POST /api/v1/attendance/check-out`

Record check-out and calculate work hours.

**Permission required:** Authenticated

**Business rules:**
- Must have checked in today
- Cannot check out if already checked out

**Response `200 OK`:**
```json
{
  "data": {
    "id": "...",
    "date": "2024-01-15",
    "check_in": "2024-01-15T09:05:23Z",
    "check_out": "2024-01-15T18:12:00Z",
    "work_hours": 9.11,
    "status": "present"
  }
}
```

---

### `GET /api/v1/attendance/my`

Get own attendance records.

**Permission required:** Authenticated

**Query params:** `?start_date=2024-01-01&end_date=2024-01-31&page=1`

---

### `GET /api/v1/attendance/report`

Attendance report for manager/admin.

**Permission required:** `attendance:read_all` (Manager+)

**Query params:** `?user_id=uuid&month=1&year=2024&department_id=uuid`

**Response:** Summary with total days, present days, absent days, average work hours

---

## Project & Task Endpoints

Base path: `/api/v1/projects/`

---

### `GET /api/v1/projects` — List projects (user's projects)
### `POST /api/v1/projects` — Create project (`projects:create`)
### `GET /api/v1/projects/{id}` — Get project
### `PUT /api/v1/projects/{id}` — Update project (project manager)
### `DELETE /api/v1/projects/{id}` — Archive project (Admin+)

### `POST /api/v1/projects/{id}/members` — Add member
### `DELETE /api/v1/projects/{id}/members/{user_id}` — Remove member

### `GET /api/v1/projects/{id}/tasks` — List tasks
### `POST /api/v1/projects/{id}/tasks` — Create task
### `PUT /api/v1/projects/{id}/tasks/{task_id}` — Update task
### `PATCH /api/v1/projects/{id}/tasks/{task_id}/status` — Update status only

---

## Notification Endpoints

---

### `GET /api/v1/notifications`

**Permission required:** Authenticated

**Query params:** `?unread_only=true&page=1&per_page=20`

---

### `PUT /api/v1/notifications/{id}/read`

Mark a notification as read.

---

### `PUT /api/v1/notifications/read-all`

Mark all notifications as read.

---

### `WebSocket /ws/notifications`

Real-time notification stream.

**Auth:** Query param `?token=<access_token>` (WebSocket doesn't support headers natively)

**Message format:**
```json
{
  "type": "notification",
  "data": {
    "id": "...",
    "title": "Leave Approved",
    "body": "Your leave request for March 1-5 has been approved.",
    "type": "leave"
  }
}
```

---

## Health & Monitoring Endpoints

---

### `GET /health` — Liveness probe

Returns 200 if the process is alive.

```json
{
  "status": "alive",
  "version": "1.0.0"
}
```

### `GET /health/ready` — Readiness probe

Returns 200 only if DB and Redis are reachable.

```json
{
  "status": "ready",
  "checks": {
    "database": {"status": "ok", "latency_ms": 2.3},
    "redis": {"status": "ok", "latency_ms": 0.8}
  }
}
```

### `GET /metrics` — Prometheus metrics

Scraped by Prometheus. Protected by network policy (not publicly accessible).

---

## Error Code Reference

| Code | HTTP Status | Meaning |
|------|-------------|---------|
| `INVALID_CREDENTIALS` | 401 | Wrong email or password |
| `TOKEN_EXPIRED` | 401 | JWT or refresh token expired |
| `TOKEN_INVALID` | 401 | Token can't be decoded |
| `ACCOUNT_NOT_VERIFIED` | 403 | Email not verified |
| `ACCOUNT_LOCKED` | 403 | Too many failed login attempts |
| `PERMISSION_DENIED` | 403 | User lacks required permission |
| `USER_NOT_FOUND` | 404 | User doesn't exist |
| `EMAIL_ALREADY_REGISTERED` | 409 | Duplicate registration |
| `LEAVE_INSUFFICIENT_BALANCE` | 422 | Not enough leave days |
| `LEAVE_OVERLAPPING` | 422 | Dates overlap with existing request |
| `ATTENDANCE_ALREADY_CHECKED_IN` | 422 | Already checked in today |
| `ATTENDANCE_NOT_CHECKED_IN` | 422 | Check-out without check-in |
| `RATE_LIMIT_EXCEEDED` | 429 | Too many requests |
