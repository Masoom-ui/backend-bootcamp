# HTTP Status Codes — Complete Reference

> Every status code you'll encounter as a backend developer, with real scenarios and FastAPI examples.

---

## Categories at a Glance

| Range | Category | Meaning |
|---|---|---|
| `1xx` | Informational | Request received, processing |
| `2xx` | Success | Request was received, understood, accepted |
| `3xx` | Redirection | Further action needed |
| `4xx` | Client Error | The request has an error |
| `5xx` | Server Error | The server failed |

---

## 2xx — Success

### 200 OK
**Meaning:** The request succeeded.  
**Use for:** GET, PUT, PATCH requests when the operation succeeded.

```python
# FastAPI — default for all routes
@router.get("/users/{user_id}")
async def get_user(user_id: int):
    return {"id": user_id, "name": "Alice"}  # 200 OK
```

### 201 Created
**Meaning:** A new resource was successfully created.  
**Use for:** POST requests that create a resource.

```python
from fastapi import status

@router.post("/users", status_code=status.HTTP_201_CREATED)
async def create_user(data: UserCreate):
    user = await user_service.create(data)
    return user  # 201 Created
```

### 202 Accepted
**Meaning:** The request was accepted but processing hasn't completed yet.  
**Use for:** Long-running async operations (background jobs).

```python
@router.post("/reports/generate", status_code=status.HTTP_202_ACCEPTED)
async def generate_report(background_tasks: BackgroundTasks):
    task_id = generate_task_id()
    background_tasks.add_task(generate_report_task, task_id)
    return {"task_id": task_id, "status": "processing"}
```

### 204 No Content
**Meaning:** Success, but no response body.  
**Use for:** DELETE requests, or PUT when you don't return the updated resource.

```python
@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: int):
    await user_service.delete(user_id)
    # Return nothing — FastAPI sends 204 with empty body
```

---

## 3xx — Redirection

### 301 Moved Permanently
**Meaning:** The resource has permanently moved to a new URL.  
**Use for:** API versioning changes, domain migrations.  
**Effect:** Clients and search engines update their bookmarks.

### 302 Found (Temporary Redirect)
**Meaning:** The resource temporarily lives at a different URL.  
**Use for:** Redirecting after form submission (POST-Redirect-GET pattern).  
**Effect:** Clients follow the redirect but keep using the old URL for future requests.

### 304 Not Modified
**Meaning:** The resource hasn't changed since the client's cached version.  
**Use for:** Conditional GET requests with `If-None-Match` or `If-Modified-Since` headers.  
**Effect:** Client uses its cached copy. No body sent — saves bandwidth.

---

## 4xx — Client Errors

> These are the client's fault. The request was wrong.

### 400 Bad Request
**Meaning:** The request is malformed or contains invalid data that doesn't match any specific error.  
**Use for:** General validation failures, malformed JSON, missing required fields.

```python
raise HTTPException(
    status_code=status.HTTP_400_BAD_REQUEST,
    detail="Date range is invalid: start_date must be before end_date"
)
```

### 401 Unauthorized
**Meaning:** Authentication is required and has failed or not been provided.  
**Note:** The name is misleading — this is an **authentication** error, not authorization.  
**Use for:** Missing/invalid/expired JWT token.

```python
raise HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Token has expired",
    headers={"WWW-Authenticate": "Bearer"},
)
```

**Client reaction:** Show the login page. Refresh the token.

### 403 Forbidden
**Meaning:** The client is authenticated, but not authorized to perform this action.  
**Use for:** RBAC failures — user is logged in but doesn't have the required permission.

```python
raise HTTPException(
    status_code=status.HTTP_403_FORBIDDEN,
    detail="You do not have permission to delete users"
)
```

**401 vs 403:**
- 401 = "I don't know who you are — please log in"
- 403 = "I know who you are, but you can't do this"

### 404 Not Found
**Meaning:** The requested resource doesn't exist.  
**Use for:** When a user/post/product with the given ID doesn't exist in the database.

```python
user = await user_repo.find_by_id(user_id)
if user is None:
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"User {user_id} not found"
    )
```

**Security tip:** Sometimes use 403 instead of 404 to avoid revealing that a resource exists (e.g., don't tell an attacker "user 123 exists but you can't access it").

### 405 Method Not Allowed
**Meaning:** The HTTP method is not supported for this endpoint.  
**Example:** Sending a DELETE request to an endpoint that only allows GET/POST.  
FastAPI returns this automatically.

### 408 Request Timeout
**Meaning:** The server didn't receive a complete request within its timeout period.

### 409 Conflict
**Meaning:** The request conflicts with the current state of the resource.  
**Use for:** Duplicate email on registration, editing a resource that was modified by another user (optimistic locking), trying to approve a leave request that was already approved.

```python
existing = await user_repo.find_by_email(data.email)
if existing:
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="A user with this email already exists"
    )
```

### 410 Gone
**Meaning:** The resource existed but has been permanently deleted. Like 404 but explicit that it's intentionally gone.

### 422 Unprocessable Entity
**Meaning:** The request is syntactically correct (valid JSON) but semantically invalid (fails validation rules).  
**When you'll see it:** FastAPI returns this automatically when Pydantic validation fails.

```json
{
  "detail": [
    {
      "type": "missing",
      "loc": ["body", "email"],
      "msg": "Field required",
      "input": {"name": "Alice"}
    }
  ]
}
```

**Don't confuse with 400:** 400 is for truly malformed requests (invalid JSON). 422 is for valid JSON that fails business validation rules.

### 429 Too Many Requests
**Meaning:** The client has sent too many requests in a given time window.  
**Use for:** Rate limiting.

```python
# FastAPI with slowapi
@router.post("/auth/login")
@limiter.limit("5/minute")
async def login(request: Request, data: LoginRequest):
    ...
```

Response headers to include:
```
X-RateLimit-Limit: 5
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1640000060
Retry-After: 60
```

---

## 5xx — Server Errors

> These are the server's fault. Something went wrong on your end.

### 500 Internal Server Error
**Meaning:** An unexpected error occurred on the server.  
**When you'll see it:** Unhandled exceptions, bugs in your code, database errors you didn't catch.

```python
# FastAPI global exception handler
@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred"}
    )
```

**Never** expose exception details to the client in production — log them, but send a generic message.

### 502 Bad Gateway
**Meaning:** Your server (acting as a proxy/gateway) received an invalid response from an upstream server.  
**When you'll see it:** Nginx can't reach your FastAPI app (wrong port, app crashed, app not started).

**Debugging:** Check if your FastAPI app is running. Check Nginx error logs.

### 503 Service Unavailable
**Meaning:** The server is temporarily unavailable — usually overloaded or down for maintenance.  
**Use for:** Returning this during planned maintenance. Load balancers return this if no healthy backends.

Response headers to include:
```
Retry-After: 120
```

### 504 Gateway Timeout
**Meaning:** Your server (as proxy/gateway) didn't receive a response from the upstream server in time.  
**When you'll see it:** Nginx timeout waiting for FastAPI. A database query took too long.

---

## Quick Decision Guide

```
Did the request succeed?
├── Yes → 2xx
│   ├── Created something new → 201
│   ├── Long-running async operation → 202
│   ├── No response body → 204
│   └── Got the data → 200
└── No → error
    ├── Client's fault?
    │   ├── Not authenticated → 401
    │   ├── Authenticated but no permission → 403
    │   ├── Resource doesn't exist → 404
    │   ├── Duplicate/conflict → 409
    │   ├── Validation failed → 422
    │   ├── Too many requests → 429
    │   └── Other bad request → 400
    └── Server's fault?
        ├── Unhandled exception → 500
        ├── Upstream service down → 502 / 504
        └── Maintenance / overload → 503
```

---

## Most Common in a FastAPI App

| Scenario | Status Code |
|---|---|
| GET user by ID — found | 200 |
| GET user by ID — not found | 404 |
| POST create user — success | 201 |
| POST create user — email already exists | 409 |
| POST create user — invalid email format | 422 (Pydantic auto) |
| POST login — success | 200 |
| POST login — wrong password | 401 |
| GET protected endpoint — no token | 401 |
| GET protected endpoint — insufficient role | 403 |
| DELETE user — success | 204 |
| Any endpoint — unhandled exception | 500 |
| Rate limit exceeded | 429 |
