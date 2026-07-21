# 🟡 Intermediate — API Design Best Practices

**Estimated time:** 3–4 hours  
**Prerequisites:** 01-easy.md  
**Goal:** Learn the principles that distinguish a good API from a great one — idempotency, versioning, pagination, all status codes, headers, and authentication patterns.

---

## Table of Contents

1. [Idempotency and Safe Methods](#1-idempotency-and-safe-methods)
2. [API Versioning](#2-api-versioning)
3. [Pagination](#3-pagination)
4. [Filtering, Sorting, and Searching](#4-filtering-sorting-and-searching)
5. [Complete HTTP Status Code Reference](#5-complete-http-status-code-reference)
6. [HTTP Headers Deep Dive](#6-http-headers-deep-dive)
7. [Authentication Patterns](#7-authentication-patterns)
8. [Content Negotiation](#8-content-negotiation)
9. [HATEOAS Concept](#9-hateoas-concept)
10. [Common Mistakes & Fixes](#10-common-mistakes--fixes)
11. [Quiz](#11-quiz)

---

## 1. Idempotency and Safe Methods

Two critical properties of HTTP methods. Understanding them prevents bugs in distributed systems.

### Safe Methods

A method is **safe** if it does not change the state of the server.

| Method | Safe? | Why |
|--------|-------|-----|
| GET | ✅ Yes | Only reads data |
| HEAD | ✅ Yes | Only reads headers |
| OPTIONS | ✅ Yes | Only reads capabilities |
| POST | ❌ No | Creates resources |
| PUT | ❌ No | Replaces resources |
| PATCH | ❌ No | Modifies resources |
| DELETE | ❌ No | Removes resources |

**Why it matters:** Browsers, proxies, and crawlers can freely retry safe methods. If your GET endpoint accidentally writes to the database, you have violated the safe constraint, which can cause mysterious bugs.

### Idempotent Methods

A method is **idempotent** if calling it multiple times with the same input produces the same result as calling it once.

| Method | Idempotent? | Why |
|--------|------------|-----|
| GET | ✅ Yes | Always returns the same data |
| HEAD | ✅ Yes | Always returns same headers |
| PUT | ✅ Yes | Replacing with the same data = same state |
| DELETE | ✅ Yes | Deleting an already-deleted resource is still deleted |
| POST | ❌ No | Each call creates a new resource |
| PATCH | ⚠️ Usually No | Depends on implementation |

### Idempotency in Practice

#### Why DELETE is idempotent

```
Call 1: DELETE /users/42  → 204 No Content (user deleted)
Call 2: DELETE /users/42  → 404 Not Found  (already deleted)
Call 3: DELETE /users/42  → 404 Not Found  (still deleted)
```

The **state** of the server is the same after all three calls: user 42 is gone. The status code changes (204 vs 404), but the resource state does not. That is idempotency.

#### Why POST is not idempotent

```
Call 1: POST /orders {"item": "laptop"} → 201 Created, order_id=100
Call 2: POST /orders {"item": "laptop"} → 201 Created, order_id=101
Call 3: POST /orders {"item": "laptop"} → 201 Created, order_id=102
```

Each call creates a new, distinct order. This is why you should never retry POST requests on failure without an idempotency key.

#### Idempotency Keys for POST

Some systems (e.g. Stripe) support an `Idempotency-Key` header for POST requests:

```http
POST /charges
Idempotency-Key: a8f3b2c1-1234-5678-abcd-ef0123456789
Content-Type: application/json

{
  "amount": 2000,
  "currency": "usd"
}
```

If you send the same `Idempotency-Key` twice, the server returns the cached response from the first call instead of processing again. This solves the "button clicked twice" or "network retry" problem.

#### Why PATCH is usually not idempotent

```json
// This PATCH is not idempotent — it increments a counter
PATCH /users/42
{ "login_count": "+1" }  // adds 1 to the current value

// Call 1: login_count becomes 5
// Call 2: login_count becomes 6
// Call 3: login_count becomes 7
```

```json
// This PATCH IS idempotent — it sets an absolute value
PATCH /users/42
{ "name": "Alice Updated" }

// Call 1: name = "Alice Updated"
// Call 2: name = "Alice Updated" (no change)
```

Always prefer absolute values in PATCH to keep it idempotent.

---

## 2. API Versioning

APIs change over time. When they do, you must not break existing clients. Versioning is the solution.

### Why You Need Versioning

Imagine you ship `/users` and 50 clients use it. Now you need to rename `name` to `full_name`. If you just change it, all 50 clients break. Versioning lets you run the old version alongside the new one while clients migrate.

### Strategy 1: URI Path Versioning (Recommended)

The version is in the URL path. Most common and most visible.

```
/api/v1/users
/api/v2/users
```

```bash
# v1 — original
GET /api/v1/users
Response: { "name": "Alice", "email": "alice@example.com" }

# v2 — new field name
GET /api/v2/users
Response: { "full_name": "Alice Johnson", "email": "alice@example.com", "verified": true }
```

**Pros:**
- Obvious in URLs, logs, and browser history
- Easy to route at the proxy level
- Easy to share and bookmark

**Cons:**
- URIs are supposed to identify resources, not protocol versions (purists complain)
- URL duplication

### Strategy 2: Header Versioning

The version is in a custom request header.

```http
GET /users
API-Version: 2
```

**Pros:** Cleaner URIs

**Cons:** Hidden from URLs, harder to test in a browser, easy to forget

### Strategy 3: Accept Header Versioning (Content Negotiation)

```http
GET /users
Accept: application/vnd.myapi.v2+json
```

**Pros:** Follows HTTP specification closely

**Cons:** Complex, rarely used in practice

### Versioning Best Practices

```
✅ Always version your API from day 1 — /api/v1/...
✅ Increment major version only for breaking changes
✅ Keep v1 alive for 6-12 months minimum after v2 launch
✅ Communicate deprecation in headers: Deprecation: true
✅ Document what changed between versions
❌ Don't version for backwards-compatible additions
❌ Don't use v1.1, v1.2 — just v1, v2, v3
```

```http
# Deprecation header pattern
HTTP/1.1 200 OK
Deprecation: true
Sunset: Sat, 31 Dec 2024 23:59:59 GMT
Link: <https://api.example.com/api/v2/users>; rel="successor-version"
```

---

## 3. Pagination

Never return the entire database in one API response. Pagination limits how many records are returned at once.

### Why Pagination Matters

```
Table: orders
Rows: 10,000,000

GET /orders
→ Returns 10 million records
→ Response: ~5 GB of JSON
→ Server: Out of memory
→ Client: Crashes
→ Network: Times out
```

Always paginate any endpoint that returns a list.

### Strategy 1: Offset + Limit Pagination

The client specifies how many records to skip (`offset`) and how many to return (`limit`).

```
GET /users?limit=10&offset=0    → records 1-10  (page 1)
GET /users?limit=10&offset=10   → records 11-20 (page 2)
GET /users?limit=10&offset=20   → records 21-30 (page 3)
```

**Request:**
```http
GET /api/v1/users?limit=10&offset=20
Authorization: Bearer eyJ...
```

**Response:**
```json
{
  "data": [
    { "id": 21, "name": "User 21", "email": "user21@example.com" },
    { "id": 22, "name": "User 22", "email": "user22@example.com" },
    "..."
  ],
  "pagination": {
    "limit": 10,
    "offset": 20,
    "total": 847,
    "has_next": true,
    "has_prev": true,
    "next_url": "/api/v1/users?limit=10&offset=30",
    "prev_url": "/api/v1/users?limit=10&offset=10"
  }
}
```

**Pros:** Simple, easy to jump to any page, SQL directly maps with `LIMIT` and `OFFSET`

**Cons:**
- Inconsistent if data is added/deleted between requests (you might skip or repeat items)
- Performance degrades for large offsets (the database must scan `offset` rows)
- `OFFSET 1000000` on a large table is very slow

### Strategy 2: Cursor-Based Pagination

Instead of an offset, the server sends a **cursor** (an opaque pointer to a position in the dataset). The client sends this cursor in the next request.

```
GET /users?limit=10                          → first page, returns cursor "cursor_abc"
GET /users?limit=10&after=cursor_abc         → next page, returns cursor "cursor_def"
GET /users?limit=10&after=cursor_def         → next page, returns cursor "cursor_ghi"
```

**Request:**
```http
GET /api/v1/users?limit=10&after=eyJpZCI6MjB9
```

**Response:**
```json
{
  "data": [
    { "id": 21, "name": "User 21" },
    { "id": 22, "name": "User 22" }
  ],
  "pagination": {
    "limit": 10,
    "has_next": true,
    "next_cursor": "eyJpZCI6MzB9",
    "has_prev": true,
    "prev_cursor": "eyJpZCI6MjB9"
  }
}
```

The cursor is typically a base64-encoded value of the last item's sort key:

```python
import base64
import json

# Encoding a cursor
def encode_cursor(last_id: int) -> str:
    data = json.dumps({"id": last_id})
    return base64.b64encode(data.encode()).decode()

# Decoding a cursor
def decode_cursor(cursor: str) -> dict:
    data = base64.b64decode(cursor.encode()).decode()
    return json.loads(data)

cursor = encode_cursor(20)  # "eyJpZCI6IDIwfQ=="
decoded = decode_cursor(cursor)  # {"id": 20}
```

**Pros:**
- Consistent — insertions/deletions don't cause skips or duplicates
- Efficient for large datasets — uses indexed columns, no large OFFSET scans
- Standard for real-time feeds (Twitter, Instagram, Slack)

**Cons:**
- Cannot jump to arbitrary pages
- More complex to implement
- Cursor becomes invalid if the referenced row is deleted

### Choosing Between Them

| Use case | Recommendation |
|----------|---------------|
| Admin panel with page numbers | Offset + Limit |
| User feed / infinite scroll | Cursor-based |
| Small dataset (< 10,000 rows) | Either |
| Real-time data (messages, notifications) | Cursor-based |
| Large dataset with skip-to-page feature | Keyset pagination (advanced cursor variant) |

---

## 4. Filtering, Sorting, and Searching

All done through query parameters — never in the path.

### Filtering

Filter by one or more fields:

```http
GET /users?role=admin
GET /users?role=admin&active=true
GET /users?created_after=2024-01-01&created_before=2024-06-30
GET /orders?status=pending
GET /products?category=electronics&price_min=100&price_max=500
```

Multi-value filter (same key multiple times):

```http
GET /users?role=admin&role=moderator
# Returns users who are admin OR moderator
```

### Sorting

```http
GET /users?sort=created_at              # ascending by default
GET /users?sort=created_at&order=desc   # descending
GET /users?sort=name&order=asc          # alphabetical
GET /orders?sort=total&order=desc       # highest orders first
```

Multiple sort fields:

```http
GET /users?sort=role,name&order=asc,desc
# Sort by role ascending, then by name descending
```

### Searching

Full-text search via `q` or `search` parameter:

```http
GET /users?q=john
GET /products?search=laptop+pro
GET /articles?q=machine+learning&category=technology
```

### Combining Everything

```http
GET /products?
  category=electronics
  &price_min=100
  &price_max=1000
  &q=laptop
  &sort=price
  &order=asc
  &limit=20
  &offset=0
```

In a single formatted URL:
```
GET /products?category=electronics&price_min=100&price_max=1000&q=laptop&sort=price&order=asc&limit=20&offset=0
```

**Response:**
```json
{
  "data": [
    { "id": 5, "name": "Budget Laptop X1", "price": 349.99, "category": "electronics" },
    { "id": 12, "name": "Laptop Pro 14", "price": 799.00, "category": "electronics" }
  ],
  "pagination": {
    "total": 47,
    "limit": 20,
    "offset": 0,
    "has_next": true
  },
  "filters_applied": {
    "category": "electronics",
    "price_range": [100, 1000],
    "search": "laptop"
  }
}
```

---

## 5. Complete HTTP Status Code Reference

### 2xx — Success

| Code | Name | When to Use |
|------|------|-------------|
| 200 | OK | Standard success for GET, PUT, PATCH |
| 201 | Created | Resource was successfully created (POST) |
| 202 | Accepted | Request accepted but processing not yet complete (async jobs) |
| 204 | No Content | Success but no body (DELETE, some PUT) |

**202 Accepted — Asynchronous operations:**
```json
POST /reports/generate
→ 202 Accepted
{
  "job_id": "job_abc123",
  "status": "processing",
  "check_url": "/jobs/job_abc123"
}
```

### 3xx — Redirection

| Code | Name | When to Use |
|------|------|-------------|
| 301 | Moved Permanently | Resource has a new permanent URI |
| 302 | Found (Temporary Redirect) | Resource temporarily at a different URI |
| 304 | Not Modified | Conditional GET — client cache is still valid |

**301 vs 302:**
```
301: "This content is at /new-url FOREVER. Update your bookmarks."
302: "This content is at /temporary-url RIGHT NOW. Keep checking here."

Practical use: API versioning migration
301: GET /users → /api/v2/users (permanent redirect)
302: GET /short-url/abc → /very/long/url/to/resource (URL shortener)
```

### 4xx — Client Errors

| Code | Name | When to Use |
|------|------|-------------|
| 400 | Bad Request | Malformed request, missing required field |
| 401 | Unauthorized | No authentication provided |
| 403 | Forbidden | Authenticated but not allowed |
| 404 | Not Found | Resource doesn't exist |
| 405 | Method Not Allowed | HTTP method not supported for this endpoint |
| 409 | Conflict | Conflict with current state (duplicate email) |
| 410 | Gone | Resource existed but has been permanently deleted |
| 422 | Unprocessable Entity | Validation errors on the request data |
| 429 | Too Many Requests | Rate limit exceeded |

**409 Conflict examples:**
```
POST /users {"email": "alice@example.com"}
→ 409 Conflict (email already taken)

PUT /articles/5 {"version": 2}  (current version is 3 — stale update)
→ 409 Conflict (optimistic lock failure)
```

**410 Gone vs 404:**
```
404: "I have no idea what you're talking about. Never heard of it."
410: "That used to exist but it's permanently gone. Don't ask again."
```

**429 Too Many Requests:**
```http
HTTP/1.1 429 Too Many Requests
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1719878400
Retry-After: 60

{
  "error": "Rate limit exceeded. Try again in 60 seconds."
}
```

### 5xx — Server Errors

| Code | Name | When to Use |
|------|------|-------------|
| 500 | Internal Server Error | Unhandled exception, bug in code |
| 501 | Not Implemented | Feature not implemented yet |
| 502 | Bad Gateway | Upstream service returned invalid response |
| 503 | Service Unavailable | Server is down for maintenance or overloaded |
| 504 | Gateway Timeout | Upstream service timed out |

**502 vs 503 vs 504:**
```
500: "My code has a bug."
502: "I asked another service, and it gave me garbage."
503: "I'm overloaded or down for maintenance — try again later."
504: "I asked another service, and it took too long to reply."
```

---

## 6. HTTP Headers Deep Dive

Headers are key-value pairs that carry metadata about requests and responses.

### Authorization Header

The most important security header. Proves who the caller is.

```http
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI0MiIsIm5hbWUiOiJBbGljZSJ9.abc123
```

The format is: `Authorization: <type> <credentials>`

Types:
- `Bearer` — JWT or OAuth token (most common)
- `Basic` — base64-encoded username:password (never over HTTP)
- `ApiKey` — some APIs use this (non-standard)

### Content-Type Header

Tells the recipient what format the body is in.

```http
# Request is sending JSON
Content-Type: application/json

# Request is sending a file upload (multipart form data)
Content-Type: multipart/form-data; boundary=----FormBoundaryABC

# Request is sending form data
Content-Type: application/x-www-form-urlencoded

# Response is sending JSON
Content-Type: application/json; charset=utf-8

# Response is sending a PDF
Content-Type: application/pdf

# Response is sending a CSV
Content-Type: text/csv
```

### Accept Header

Tells the server what format the client wants back.

```http
# Client wants JSON
Accept: application/json

# Client wants either JSON or XML, prefers JSON
Accept: application/json, application/xml;q=0.9

# Client wants any format
Accept: */*
```

### X-Request-ID / X-Correlation-ID

Used for distributed tracing. Every request gets a unique ID that flows through all services.

```http
# Client sends or server generates
X-Request-ID: req_8f3a2b1c-4d5e-6f7g-8h9i-0j1k2l3m4n5o

# Every log entry includes this ID
# When something fails, search logs for this ID to trace the full request
```

```python
import uuid

# FastAPI middleware — add request ID to every response
@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = str(uuid.uuid4())
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response
```

### Cache-Control Header

Controls caching behavior.

```http
# Don't cache this response at all
Cache-Control: no-store

# Revalidate before using cached copy
Cache-Control: no-cache

# Cache for 5 minutes
Cache-Control: max-age=300

# Cache for 1 hour but only in the browser, not in shared proxies
Cache-Control: private, max-age=3600

# Cache for 24 hours in all caches
Cache-Control: public, max-age=86400

# Stale-while-revalidate: serve stale for 60s while fetching fresh
Cache-Control: max-age=300, stale-while-revalidate=60
```

### Other Important Headers

```http
# Response tells client where a new resource was created
Location: /api/v1/users/42

# Rate limiting
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 847
X-RateLimit-Reset: 1719878400

# Tells client the API is deprecated
Deprecation: true
Sunset: Sat, 31 Dec 2024 23:59:59 GMT

# CORS — allows browser requests from other origins
Access-Control-Allow-Origin: https://app.example.com
Access-Control-Allow-Methods: GET, POST, PUT, DELETE
Access-Control-Allow-Headers: Content-Type, Authorization

# Security headers
Strict-Transport-Security: max-age=31536000; includeSubDomains
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
```

---

## 7. Authentication Patterns

Authentication proves who you are. Authorization proves what you can do.

### Pattern 1: Bearer Token (JWT)

The most common pattern for modern APIs. The client logs in and receives a JSON Web Token (JWT), which they include in every subsequent request.

```http
# Step 1: Login
POST /auth/login
Content-Type: application/json

{
  "email": "alice@example.com",
  "password": "securepassword"
}

Response 200 OK:
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 3600
}

# Step 2: Use the token in all subsequent requests
GET /users/me
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

A JWT has three parts separated by dots:
- **Header**: `{"alg": "HS256", "typ": "JWT"}` — encoded in base64
- **Payload**: `{"sub": "42", "name": "Alice", "exp": 1719878400}` — encoded in base64
- **Signature**: HMAC of header+payload — proves the token wasn't tampered with

```
eyJhbGci... . eyJzdWIi... . SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV
  [header]     [payload]       [signature]
```

Never store sensitive data in the JWT payload — it is base64-encoded, not encrypted. Anyone can decode it.

### Pattern 2: API Key

A static secret string given to server-to-server integrations.

```http
# In a header (recommended)
GET /data
X-API-Key: sk-live-abc123def456ghi789

# In a query parameter (avoid — shows up in logs)
GET /data?api_key=sk-live-abc123def456ghi789
```

API keys are:
- Permanent until revoked
- Per-client (each integration gets its own key)
- Used for server-to-server calls, not user browsers
- Should be treated like passwords

### Pattern 3: Basic Auth

Base64 encoding of `username:password` in the `Authorization` header.

```
username = "alice"
password = "mypassword"
credentials = base64("alice:mypassword") = "YWxpY2U6bXlwYXNzd29yZA=="

Authorization: Basic YWxpY2U6bXlwYXNzd29yZA==
```

```python
import base64

credentials = base64.b64encode(b"alice:mypassword").decode("utf-8")
print(credentials)  # YWxpY2U6bXlwYXNzd29yZA==

# ONLY use over HTTPS — base64 is not encryption, just encoding
```

**Only use Basic Auth over HTTPS.** Anyone who intercepts the request can trivially decode the credentials.

### Pattern 4: OAuth2 (Authorization Code Flow)

Used for "Login with Google/GitHub/Facebook." A third-party handles authentication and grants your app a token.

```
User visits your site
↓
Your site redirects to Google: GET https://accounts.google.com/o/oauth2/auth?...
↓
User logs in on Google
↓
Google redirects back: GET /callback?code=abc123
↓
Your server exchanges code for token: POST https://oauth2.googleapis.com/token
↓
Google returns access_token
↓
Your server uses token to get user info: GET https://www.googleapis.com/oauth2/v1/userinfo
```

---

## 8. Content Negotiation

HTTP allows clients and servers to agree on the format to use for the response body.

```http
# Client says "I want JSON, but I'll accept XML if needed"
GET /users/42
Accept: application/json; q=1.0, application/xml; q=0.9

# Server responds with the best match
HTTP/1.1 200 OK
Content-Type: application/json
Vary: Accept

{"id": 42, "name": "Alice"}
```

The `q` value (quality factor) ranges from 0 to 1. Higher = more preferred.

The `Vary: Accept` response header tells caches that the response varies based on the Accept header — important for CDN caching.

**In practice:** Most REST APIs only support JSON and ignore content negotiation. But knowing it exists helps you understand why certain headers exist.

---

## 9. HATEOAS Concept

**HATEOAS** = Hypermedia As The Engine Of Application State.

It is the final and least commonly implemented REST constraint. The idea: API responses should include **links to related actions**, so clients don't need to hardcode URLs.

### Example Without HATEOAS

```json
GET /orders/101
{
  "id": 101,
  "status": "pending",
  "total": 299.00
}
```

The client needs to know in advance: "If status is pending, I can call POST /orders/101/cancel."

### Example With HATEOAS

```json
GET /orders/101
{
  "id": 101,
  "status": "pending",
  "total": 299.00,
  "_links": {
    "self": { "href": "/orders/101", "method": "GET" },
    "cancel": { "href": "/orders/101/cancel", "method": "POST" },
    "pay": { "href": "/orders/101/payment", "method": "POST" },
    "items": { "href": "/orders/101/items", "method": "GET" }
  }
}
```

The client discovers available actions from the response. If an order is already paid, the `pay` link simply won't be in the response.

**Reality check:** Full HATEOAS is rare in practice. Most APIs just document their endpoints. But including key links (like `self` and pagination `next`/`prev`) is a good practice adopted widely.

---

## 10. Common Mistakes & Fixes

### Mistake 1: Not Paginating List Endpoints

```python
# WRONG — returns entire table
@app.get("/users")
def get_users():
    return db.query(User).all()  # could be millions of rows

# FIX — always paginate
@app.get("/users")
def get_users(limit: int = 20, offset: int = 0):
    if limit > 100:
        limit = 100  # enforce max page size
    users = db.query(User).offset(offset).limit(limit).all()
    total = db.query(User).count()
    return {"data": users, "total": total, "limit": limit, "offset": offset}
```

### Mistake 2: Putting Filtering Logic in Path

```
# WRONG
GET /users/active
GET /users/admins

# FIX
GET /users?active=true
GET /users?role=admin
```

Paths identify resources; query parameters filter collections.

### Mistake 3: Ignoring Rate Limiting Headers

```python
# WRONG — return 429 with no guidance
raise HTTPException(status_code=429, detail="Too many requests")

# FIX — include retry information
from fastapi import Response

@app.get("/data")
async def get_data(response: Response):
    response.headers["X-RateLimit-Limit"] = "100"
    response.headers["X-RateLimit-Remaining"] = "0"
    response.headers["Retry-After"] = "60"
    raise HTTPException(status_code=429, detail="Rate limit exceeded. Retry in 60 seconds.")
```

### Mistake 4: Versioning Too Late

```
# Launching without versioning — disaster waiting to happen
GET /users

# FIX — always version from day 1
GET /api/v1/users
```

When you need to make a breaking change later, you will be grateful you versioned from the start.

### Mistake 5: Using GET for State-Changing Operations

```
# WRONG — GET should never change state
GET /users/42/activate
GET /orders/delete?id=101

# FIX — use correct methods
POST /users/42/activate    (action on a resource)
DELETE /orders/101
```

---

## 11. Quiz

**Question 1:** Why is idempotency important in distributed systems?

**Question 2:** You have an API that currently returns `{ "name": "Alice" }`. You want to change it to `{ "full_name": "Alice Johnson", "verified": true }`. Is this a breaking change? What should you do?

**Question 3:** A mobile app shows an infinite scroll feed of posts. Which pagination strategy should you use and why?

**Question 4:** A client sends `GET /products` and you have 5 million products in the database. What should your API return?

**Question 5:** What is the difference between `401 Unauthorized` and `403 Forbidden`? Give one real scenario for each.

**Question 6:** What does `Cache-Control: max-age=300` tell the client?

**Question 7:** A client sends `Authorization: Basic dXNlcjpwYXNz`. What does this decode to? (Hint: use Python `base64.b64decode`)

**Question 8:** If you PATCH `/orders/5` and set `status = "cancelled"` three times, is this idempotent?

---

**Answers:**

1. Networks are unreliable. When a request fails (timeout, network error), clients retry. If methods are idempotent, retrying is safe. If not (like POST), retrying creates duplicates. Idempotency keys solve this for POST.

2. Yes, it is a breaking change — renaming a field and adding a required field both break existing clients. You should create `/api/v2/` with the new format and keep `/api/v1/` working.

3. Cursor-based. An infinite scroll feed adds new posts constantly. Offset pagination would cause duplicates and skips as new posts are inserted. Cursor pagination maintains consistency.

4. Return a paginated response: `GET /products?limit=20&offset=0`. Never return millions of records at once.

5. 401: User is not logged in. Example: visiting a protected page without a token. 403: User is logged in but not allowed. Example: a regular user trying to delete another user's account.

6. "Cache this response for 5 minutes (300 seconds). Don't request it again until the cache expires."

7. `base64.b64decode("dXNlcjpwYXNz")` → `b"user:pass"` → username is `user`, password is `pass`.

8. Yes — setting status to "cancelled" three times results in the same final state: order is cancelled. The third call may return 200 (already cancelled) or 409 (cannot cancel a cancelled order), but the resource state is the same.

---

**Next:** [03-advanced.md](./03-advanced.md) — Advanced API Design Patterns
