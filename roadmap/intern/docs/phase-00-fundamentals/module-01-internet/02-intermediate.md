# 🟡 Intermediate — HTTP Deep Dive

> **Module 01 | Phase 0: Software Engineering Fundamentals**

---

## Table of Contents

1. [HTTP Request Anatomy](#1-http-request-anatomy)
2. [HTTP Response Anatomy](#2-http-response-anatomy)
3. [HTTP Methods In Detail](#3-http-methods-in-detail)
4. [HTTP Status Code Reference](#4-http-status-code-reference)
5. [Important HTTP Headers](#5-important-http-headers)
6. [Authentication Headers](#6-authentication-headers)
7. [Content Types](#7-content-types)
8. [Sessions vs JWT](#8-sessions-vs-jwt)
9. [REST vs SOAP](#9-rest-vs-soap)
10. [Try It Yourself — Exercises](#try-it-yourself--exercises)

---

## 1. HTTP Request Anatomy

### What is an HTTP Request?

Every time your browser loads a page, or your code calls an API, it sends an **HTTP request**. Understanding the exact structure of a request is essential for debugging, building APIs, and working with any web technology.

An HTTP request has four parts:

```
┌──────────────────────────────────────────────────┐
│  1. Request Line (Method + URL + HTTP Version)   │
├──────────────────────────────────────────────────┤
│  2. Headers (metadata about the request)          │
├──────────────────────────────────────────────────┤
│  3. Blank Line (separates headers from body)      │
├──────────────────────────────────────────────────┤
│  4. Body (data being sent — optional)             │
└──────────────────────────────────────────────────┘
```

### Raw HTTP Request — GET Example

A GET request retrieving a user profile:

```http
GET /api/users/42 HTTP/1.1
Host: api.example.com
Accept: application/json
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0
Accept-Language: en-US,en;q=0.9
Connection: keep-alive
```

Breaking this down line by line:

| Line | Part | Explanation |
|------|------|-------------|
| `GET /api/users/42 HTTP/1.1` | Request line | Method=GET, Path=/api/users/42, Version=HTTP/1.1 |
| `Host: api.example.com` | Header | Which server to reach (required in HTTP/1.1) |
| `Accept: application/json` | Header | "Please respond with JSON" |
| `Authorization: Bearer ...` | Header | "Here is my auth token" |
| `User-Agent: Mozilla/5.0...` | Header | "I am Chrome on Windows" |
| `Accept-Language: en-US` | Header | "I prefer English" |
| `Connection: keep-alive` | Header | "Keep this TCP connection open for reuse" |
| *(blank line)* | Separator | Marks end of headers |
| *(nothing)* | Body | GET requests have no body |

### Raw HTTP Request — POST Example

A POST request creating a new user:

```http
POST /api/users HTTP/1.1
Host: api.example.com
Content-Type: application/json
Content-Length: 87
Accept: application/json
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

{
  "name": "Alice Johnson",
  "email": "alice@example.com",
  "role": "admin"
}
```

Notice:
- `Content-Type: application/json` — tells the server the body is JSON
- `Content-Length: 87` — tells the server how many bytes the body is
- The blank line separates headers from the body
- The body is the JSON data being sent

### URL Anatomy

A URL has multiple parts worth understanding:

```
https://api.example.com:8080/v1/users/42?sort=name&limit=10#section-2
  │          │             │    │           │                  │
  │          │             │    │           │                  └─ Fragment/Anchor
  │          │             │    │           └─ Query Parameters
  │          │             │    └─ Path
  │          │             └─ Port (optional if default)
  │          └─ Host (domain)
  └─ Scheme/Protocol
```

| Part | Example | Description |
|------|---------|-------------|
| Scheme | `https://` | Protocol to use |
| Host | `api.example.com` | Server to connect to |
| Port | `:8080` | Port number (omit if default: 80/443) |
| Path | `/v1/users/42` | Resource location on the server |
| Query string | `?sort=name&limit=10` | Key-value pairs for filtering/options |
| Fragment | `#section-2` | Client-side only — jumps to page section, never sent to server |

---

## 2. HTTP Response Anatomy

### Structure of a Response

```
┌────────────────────────────────────────────────────┐
│  1. Status Line (HTTP Version + Status Code + Text) │
├────────────────────────────────────────────────────┤
│  2. Response Headers (metadata)                     │
├────────────────────────────────────────────────────┤
│  3. Blank Line                                      │
├────────────────────────────────────────────────────┤
│  4. Response Body (the actual content)              │
└────────────────────────────────────────────────────┘
```

### Raw HTTP Response — Success Example

```http
HTTP/1.1 200 OK
Content-Type: application/json
Content-Length: 156
Date: Sun, 20 Jul 2026 10:30:00 GMT
Server: nginx/1.25.0
Cache-Control: no-cache, no-store, must-revalidate
X-Request-ID: f47ac10b-58cc-4372-a567-0e02b2c3d479
Strict-Transport-Security: max-age=31536000; includeSubDomains

{
  "id": 42,
  "name": "Alice Johnson",
  "email": "alice@example.com",
  "role": "admin",
  "created_at": "2026-01-15T08:30:00Z"
}
```

### Raw HTTP Response — Error Example

```http
HTTP/1.1 404 Not Found
Content-Type: application/json
Content-Length: 62
Date: Sun, 20 Jul 2026 10:30:00 GMT

{
  "error": "User not found",
  "code": "USER_NOT_FOUND",
  "user_id": 999
}
```

### Key Response Headers

| Header | Example Value | Meaning |
|--------|--------------|---------|
| `Content-Type` | `application/json` | Format of the response body |
| `Content-Length` | `156` | Number of bytes in the body |
| `Date` | `Sun, 20 Jul 2026 10:30:00 GMT` | When the response was generated |
| `Server` | `nginx/1.25.0` | What software the server is running |
| `Cache-Control` | `max-age=3600` | How long the response can be cached |
| `Location` | `https://api.example.com/users/42` | Redirect target (used with 3xx responses) |
| `X-Request-ID` | `f47ac10b-...` | Unique ID for this request (for debugging) |
| `Strict-Transport-Security` | `max-age=31536000` | Force HTTPS for future requests |

---

## 3. HTTP Methods In Detail

HTTP defines several **methods** (also called verbs) that describe the intended action. Choosing the right method matters — it affects caching, security, and API design.

### Quick Reference

| Method | Purpose | Has Body? | Safe? | Idempotent? |
|--------|---------|-----------|-------|-------------|
| GET | Retrieve a resource | No | Yes | Yes |
| POST | Create a new resource | Yes | No | No |
| PUT | Replace a resource entirely | Yes | No | Yes |
| PATCH | Partially update a resource | Yes | No | Sometimes |
| DELETE | Remove a resource | Sometimes | No | Yes |
| OPTIONS | Ask what methods are allowed | No | Yes | Yes |
| HEAD | Like GET but returns no body | No | Yes | Yes |

> **Safe** = Does not modify server state (read-only)
> **Idempotent** = Calling the same request multiple times produces the same result

---

### GET — Retrieve Data

Use GET to **read** a resource. GET requests should never modify anything.

```http
GET /api/products HTTP/1.1
Host: api.example.com
Accept: application/json

```

```http
HTTP/1.1 200 OK
Content-Type: application/json

[
  {"id": 1, "name": "Laptop", "price": 999.99},
  {"id": 2, "name": "Mouse", "price": 29.99}
]
```

**With query parameters:**
```http
GET /api/products?category=electronics&sort=price&limit=20 HTTP/1.1
Host: api.example.com
```

---

### POST — Create a New Resource

Use POST to **create** something new. The server decides the new resource's ID/location.

```http
POST /api/products HTTP/1.1
Host: api.example.com
Content-Type: application/json
Authorization: Bearer eyJhbGci...

{
  "name": "Wireless Keyboard",
  "price": 79.99,
  "category": "electronics"
}
```

```http
HTTP/1.1 201 Created
Content-Type: application/json
Location: /api/products/43

{
  "id": 43,
  "name": "Wireless Keyboard",
  "price": 79.99,
  "category": "electronics",
  "created_at": "2026-07-20T10:30:00Z"
}
```

Note the **201 Created** status (not 200) and the `Location` header pointing to the new resource.

---

### PUT — Replace a Resource Completely

Use PUT to **completely replace** an existing resource. You must send the entire representation — any fields you omit will be removed.

```http
PUT /api/products/43 HTTP/1.1
Host: api.example.com
Content-Type: application/json
Authorization: Bearer eyJhbGci...

{
  "name": "Wireless Keyboard Pro",
  "price": 89.99,
  "category": "electronics",
  "in_stock": true
}
```

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "id": 43,
  "name": "Wireless Keyboard Pro",
  "price": 89.99,
  "category": "electronics",
  "in_stock": true
}
```

**Key difference from PATCH:** If the product had a `description` field and you do a PUT without it, the description is deleted. PATCH would leave it alone.

---

### PATCH — Partially Update a Resource

Use PATCH to **update specific fields** of a resource without replacing the whole thing.

```http
PATCH /api/products/43 HTTP/1.1
Host: api.example.com
Content-Type: application/json
Authorization: Bearer eyJhbGci...

{
  "price": 94.99
}
```

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "id": 43,
  "name": "Wireless Keyboard Pro",
  "price": 94.99,
  "category": "electronics",
  "in_stock": true
}
```

Only the `price` changed. Everything else is untouched.

---

### DELETE — Remove a Resource

Use DELETE to **remove** a resource.

```http
DELETE /api/products/43 HTTP/1.1
Host: api.example.com
Authorization: Bearer eyJhbGci...
```

```http
HTTP/1.1 204 No Content
```

A **204 No Content** response means: "Success, but there's nothing to return." The product is gone.

Alternatively, some APIs return 200 with a confirmation message:

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "message": "Product 43 deleted successfully"
}
```

---

### OPTIONS — Pre-flight Check

The browser automatically sends OPTIONS requests before certain cross-origin requests (CORS preflight). You generally do not send these manually.

```http
OPTIONS /api/products HTTP/1.1
Host: api.example.com
Origin: https://frontend.example.com
Access-Control-Request-Method: POST
Access-Control-Request-Headers: Content-Type, Authorization
```

```http
HTTP/1.1 200 OK
Access-Control-Allow-Origin: https://frontend.example.com
Access-Control-Allow-Methods: GET, POST, PUT, PATCH, DELETE, OPTIONS
Access-Control-Allow-Headers: Content-Type, Authorization
Access-Control-Max-Age: 86400
```

---

### HEAD — Headers Only

HEAD is identical to GET but the server returns **only the headers, no body**. Useful for checking if a resource exists or getting metadata without downloading the content.

```http
HEAD /api/products/43 HTTP/1.1
Host: api.example.com
```

```http
HTTP/1.1 200 OK
Content-Type: application/json
Content-Length: 156
Last-Modified: Sun, 20 Jul 2026 08:00:00 GMT
```

Use cases: check if a file exists before downloading, check `Last-Modified` for caching decisions.

---

## 4. HTTP Status Code Reference

Status codes tell you what happened with your request. They are grouped by their first digit:

| Range | Category | Meaning |
|-------|----------|---------|
| 2xx | Success | The request worked |
| 3xx | Redirection | You need to go somewhere else |
| 4xx | Client Error | You did something wrong |
| 5xx | Server Error | The server failed |

### 2xx — Success

| Code | Name | When to Use |
|------|------|-------------|
| **200** | OK | Standard success. Use for GET, PUT, PATCH that return content. |
| **201** | Created | A new resource was successfully created (POST). Include `Location` header. |
| **204** | No Content | Success, but nothing to return. Use for DELETE, or POST/PUT with no body to return. |

### 3xx — Redirection

| Code | Name | When to Use |
|------|------|-------------|
| **301** | Moved Permanently | Resource has permanently moved to a new URL. Browsers and search engines update their links. |
| **302** | Found (Temporary Redirect) | Resource is temporarily at a different URL. Browsers do not update saved links. |
| **304** | Not Modified | Used with caching. "You already have the latest version — use your cached copy." |

**301 example — HTTP to HTTPS redirect:**
```http
GET http://example.com/page HTTP/1.1
Host: example.com
```

```http
HTTP/1.1 301 Moved Permanently
Location: https://example.com/page
```

### 4xx — Client Errors

These mean **you made a mistake** in your request.

| Code | Name | Meaning |
|------|------|---------|
| **400** | Bad Request | Your request was malformed. Missing required fields, invalid JSON, wrong data types. |
| **401** | Unauthorized | You need to authenticate first. No token provided, or token is invalid/expired. |
| **403** | Forbidden | You are authenticated, but you do not have permission to do this. |
| **404** | Not Found | The resource does not exist at that URL. |
| **405** | Method Not Allowed | You used the wrong HTTP method (e.g., POST to a read-only endpoint). |
| **409** | Conflict | The request conflicts with current state (e.g., creating a user with an email that already exists). |
| **422** | Unprocessable Entity | The request was well-formed but failed validation (wrong field values, business rule violation). |
| **429** | Too Many Requests | You have exceeded the rate limit. Check `Retry-After` header. |

**Difference between 401 and 403:**

```
401 Unauthorized: "I don't know who you are. Please log in."
403 Forbidden:    "I know who you are. You're not allowed to do this."
```

**Difference between 400 and 422:**

```
400 Bad Request:         "Your JSON is malformed — the server cannot even parse it."
422 Unprocessable Entity: "Your JSON is valid, but the data fails business rules (e.g., age=-5)."
```

### 5xx — Server Errors

These mean **the server failed**, even though your request was fine.

| Code | Name | Meaning |
|------|------|---------|
| **500** | Internal Server Error | Something went wrong on the server. Generic catch-all for unhandled exceptions. |
| **502** | Bad Gateway | The server was acting as a proxy and got an invalid response from the upstream server. |
| **503** | Service Unavailable | Server is temporarily overloaded or down for maintenance. |
| **504** | Gateway Timeout | The proxy server waited too long for the upstream server to respond. |

**Example 422 response body (FastAPI standard):**
```json
{
  "detail": [
    {
      "loc": ["body", "email"],
      "msg": "value is not a valid email address",
      "type": "value_error.email"
    },
    {
      "loc": ["body", "age"],
      "msg": "ensure this value is greater than 0",
      "type": "value_error.number.not_gt"
    }
  ]
}
```

---

## 5. Important HTTP Headers

Headers are key-value pairs that carry metadata. Let's go through the most important ones you'll encounter daily.

### Authorization

Carries the credentials to authenticate a request. See Section 6 for detailed examples.

```http
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
Authorization: Basic dXNlcm5hbWU6cGFzc3dvcmQ=
Authorization: ApiKey sk-1234567890abcdef
```

### Accept

Tells the server what response format the client prefers.

```http
Accept: application/json
Accept: text/html
Accept: application/json, text/plain;q=0.9, */*;q=0.8
```

The `q` value (quality factor) is a preference weight between 0 and 1. `q=0.9` means "I prefer this but will accept it at 90% priority".

### Content-Type

Describes the format of the **request body** being sent. Also used in responses to describe the body format.

```http
Content-Type: application/json
Content-Type: multipart/form-data; boundary=----WebKitFormBoundary7MA4YWxkTrZu0gW
Content-Type: application/x-www-form-urlencoded
Content-Type: text/plain; charset=utf-8
```

### Origin

Set automatically by the browser for cross-origin requests. Tells the server where the request originated.

```http
Origin: https://frontend.myapp.com
```

### Cache-Control (Request)

Directs caching behavior for this request.

```http
Cache-Control: no-cache          # Ask for fresh copy even if cached
Cache-Control: no-store          # Don't cache this
Cache-Control: max-age=3600      # Use cached version if less than 1 hour old
```

### Cache-Control (Response)

Tells the browser how long to cache the response.

```http
Cache-Control: max-age=86400           # Cache for 24 hours
Cache-Control: no-cache, no-store      # Don't cache (sensitive data)
Cache-Control: public, max-age=31536000 # Cache for 1 year (static assets with hash in filename)
Cache-Control: private, max-age=3600   # Only user's browser can cache (not CDNs)
```

### User-Agent

Identifies the client software making the request.

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0
User-Agent: python-requests/2.31.0
User-Agent: MyApp/1.0.0 (Internal Service)
```

### Content-Length

Number of bytes in the request or response body.

```http
Content-Length: 87
```

### X-Request-ID / X-Correlation-ID

Custom headers (prefixed with `X-`) used to trace a request through a system. Essential for distributed tracing and debugging.

```http
X-Request-ID: f47ac10b-58cc-4372-a567-0e02b2c3d479
X-Correlation-ID: order-service-abc123
```

---

## 6. Authentication Headers

There are three main ways to pass authentication credentials in HTTP requests.

### Bearer Token

The most common pattern today. Used with JWTs and OAuth 2.0.

```http
GET /api/me HTTP/1.1
Host: api.example.com
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI0MiIsIm5hbWUiOiJBbGljZSIsImlhdCI6MTYyNTAwMDAwMH0.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c
```

In Python with the `requests` library:
```python
import requests

token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."

response = requests.get(
    "https://api.example.com/me",
    headers={"Authorization": f"Bearer {token}"}
)
print(response.json())
```

### API Key

Simple key-based authentication. Can be sent in a header, query parameter, or body.

**In a header (most common):**
```http
GET /api/data HTTP/1.1
Host: api.example.com
X-API-Key: sk_live_1234567890abcdef
```

**As a query parameter (less secure — appears in logs):**
```http
GET /api/data?api_key=sk_live_1234567890abcdef HTTP/1.1
Host: api.example.com
```

In Python:
```python
import requests

response = requests.get(
    "https://api.example.com/data",
    headers={"X-API-Key": "sk_live_1234567890abcdef"}
)
```

**For Azure OpenAI specifically:**
```python
import requests

headers = {
    "api-key": "your-azure-openai-key",
    "Content-Type": "application/json"
}

response = requests.post(
    "https://your-resource.openai.azure.com/openai/deployments/gpt-4/chat/completions?api-version=2024-02-15-preview",
    headers=headers,
    json={
        "messages": [{"role": "user", "content": "Hello!"}]
    }
)
```

### Basic Auth

Encodes `username:password` in Base64 and puts it in the Authorization header. Used with older APIs.

```http
GET /api/resource HTTP/1.1
Host: api.example.com
Authorization: Basic dXNlcm5hbWU6cGFzc3dvcmQ=
```

The value `dXNlcm5hbWU6cGFzc3dvcmQ=` is `username:password` encoded in Base64.

> **Warning:** Base64 is NOT encryption — it is trivially reversible. Basic Auth must only ever be used over HTTPS, never over HTTP.

In Python:
```python
import requests
from requests.auth import HTTPBasicAuth

response = requests.get(
    "https://api.example.com/resource",
    auth=HTTPBasicAuth("username", "password")
)

# Equivalent shorthand:
response = requests.get(
    "https://api.example.com/resource",
    auth=("username", "password")
)
```

---

## 7. Content Types

The `Content-Type` header tells the receiver how to interpret the body of a request or response.

### application/json

The standard for REST APIs. The body is a UTF-8 encoded JSON string.

```http
POST /api/users HTTP/1.1
Content-Type: application/json

{"name": "Alice", "email": "alice@example.com"}
```

### application/x-www-form-urlencoded

The traditional HTML form submission format. Key-value pairs encoded in the URL format.

```http
POST /login HTTP/1.1
Content-Type: application/x-www-form-urlencoded

username=alice&password=secret123&remember_me=true
```

### multipart/form-data

Used when uploading files. Each field is separated by a boundary string.

```http
POST /api/upload HTTP/1.1
Content-Type: multipart/form-data; boundary=----WebKitFormBoundary7MA4

------WebKitFormBoundary7MA4
Content-Disposition: form-data; name="title"

My Photo
------WebKitFormBoundary7MA4
Content-Disposition: form-data; name="file"; filename="photo.jpg"
Content-Type: image/jpeg

[binary JPEG data here]
------WebKitFormBoundary7MA4--
```

In Python with `requests`:
```python
import requests

# Uploading a file with multipart/form-data
with open("photo.jpg", "rb") as f:
    response = requests.post(
        "https://api.example.com/upload",
        files={"file": ("photo.jpg", f, "image/jpeg")},
        data={"title": "My Photo"}
    )
```

### application/xml

Used in SOAP web services and some legacy REST APIs.

```http
POST /soap/service HTTP/1.1
Content-Type: application/xml

<?xml version="1.0" encoding="UTF-8"?>
<CreateUserRequest>
  <Name>Alice Johnson</Name>
  <Email>alice@example.com</Email>
</CreateUserRequest>
```

### Content-Type Reference Table

| Content-Type | Used For |
|-------------|---------|
| `application/json` | REST API bodies |
| `application/x-www-form-urlencoded` | HTML form submissions, OAuth token requests |
| `multipart/form-data` | File uploads |
| `text/html` | Web page HTML |
| `text/plain` | Plain text |
| `application/xml` | SOAP, legacy APIs |
| `application/pdf` | PDF file downloads |
| `image/jpeg`, `image/png` | Image responses |
| `application/octet-stream` | Binary file download (generic) |

---

## 8. Sessions vs JWT

When a user logs in, the server needs to remember them across subsequent requests (because HTTP is stateless). There are two major approaches.

### Server-Side Sessions

```
User logs in → Server creates session record in database → Server sends back session ID as cookie

Subsequent requests:
Browser → "Cookie: session_id=abc123" → Server
Server looks up session_id "abc123" in database
Database returns: {user_id: 42, name: "Alice", role: "admin"}
Server responds
```

```
┌────────┐       ┌────────────┐       ┌─────────────────┐
│ Client │──────►│   Server   │──────►│  Session Store  │
│        │       │            │       │  (Redis/DB)     │
│        │◄──────│            │◄──────│                 │
└────────┘       └────────────┘       └─────────────────┘
```

**Advantages:**
- Sessions can be instantly revoked (delete from database)
- Session data stays on server (not exposed to client)

**Disadvantages:**
- Every request requires a database lookup
- Harder to scale horizontally (multiple servers need shared session store)

### JWT — JSON Web Tokens

```
User logs in → Server creates and signs a JWT → Server sends JWT to client

JWT contains (encoded + signed):
{
  "sub": "42",
  "name": "Alice",
  "role": "admin",
  "iat": 1720000000,
  "exp": 1720086400
}

Subsequent requests:
Browser → "Authorization: Bearer <JWT>" → Server
Server verifies JWT signature (no database lookup needed)
Server decodes user info directly from JWT
Server responds
```

**JWT Structure:**

```
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI0MiIsIm5hbWUiOiJBbGljZSIsImlhdCI6MTYyNTAwMDAwMH0.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c

│──────────────────────────────────│.│──────────────────────────────────│.│──────────────────────────────────│
              Header                              Payload                            Signature
         (algorithm + type)               (claims / user data)              (HMAC of header + payload)

Header:   {"alg": "HS256", "typ": "JWT"}
Payload:  {"sub": "42", "name": "Alice", "iat": 1625000000}
Signature: HMACSHA256(base64(header) + "." + base64(payload), secret)
```

**Advantages:**
- Stateless — no database lookup needed per request
- Works well across multiple services (microservices)

**Disadvantages:**
- Cannot be easily revoked before expiry (need a blocklist, defeating the stateless benefit)
- Token data is encoded (not encrypted) — anyone can read the payload. Do NOT put sensitive data in JWT payloads.
- Larger than a session cookie ID

### Comparison Table

| Feature | Server-Side Sessions | JWT |
|---------|---------------------|-----|
| **Storage** | Server (database/Redis) | Client (cookie or localStorage) |
| **Revocation** | Easy — delete from DB | Hard — need blocklist |
| **Scalability** | Requires shared session store | Stateless — easy to scale |
| **Size** | Small cookie (just an ID) | Larger token |
| **Data location** | Server | Encoded in token |
| **Best for** | Monolithic apps, when revocation is critical | Microservices, APIs, mobile apps |

---

## 9. REST vs SOAP

### REST (Representational State Transfer)

REST is an **architectural style** — a set of principles for designing APIs, not a protocol.

**Key principles:**
1. Use URLs to identify resources (nouns, not verbs)
2. Use HTTP methods to express actions (GET=read, POST=create, PUT/PATCH=update, DELETE=delete)
3. Stateless — each request contains all info needed
4. Return appropriate status codes
5. Use JSON (typically) for data exchange

**REST URL design:**

```
✅ Good REST design (resource-based):
GET    /users          → List all users
POST   /users          → Create a user
GET    /users/42       → Get user 42
PUT    /users/42       → Replace user 42
PATCH  /users/42       → Update user 42 partially
DELETE /users/42       → Delete user 42
GET    /users/42/posts → Get posts by user 42

❌ Bad (action-based, not REST):
POST /getUser
POST /createUser
POST /deleteUser/42
GET  /getAllUsersAndTheirPosts
```

### SOAP (Simple Object Access Protocol)

SOAP is a **protocol** — strict rules about message format (XML), error handling, and more. Everything goes through POST, and the action is described in the XML body.

```xml
POST /soap/service HTTP/1.1
Host: api.example.com
Content-Type: text/xml; charset=utf-8
SOAPAction: "http://tempuri.org/GetUser"

<?xml version="1.0" encoding="utf-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"
               xmlns:tns="http://tempuri.org/">
  <soap:Header>
    <tns:AuthHeader>
      <tns:Token>myauthtoken123</tns:Token>
    </tns:AuthHeader>
  </soap:Header>
  <soap:Body>
    <tns:GetUser>
      <tns:UserId>42</tns:UserId>
    </tns:GetUser>
  </soap:Body>
</soap:Envelope>
```

### Comparison

| Feature | REST | SOAP |
|---------|------|------|
| **Protocol** | Architectural style (guidelines) | Protocol (strict specification) |
| **Message format** | Typically JSON (flexible) | Always XML |
| **Transport** | HTTP (primarily) | HTTP, SMTP, TCP, others |
| **Ease of use** | Simple, easy to learn | Complex, verbose |
| **Standard error handling** | HTTP status codes | SOAP fault messages in XML |
| **WSDL/Contract** | Optional (OpenAPI/Swagger) | Required (WSDL) |
| **Performance** | Lighter (JSON is compact) | Heavier (XML is verbose) |
| **Use today** | Modern APIs, web services | Enterprise systems, banking, legacy |
| **Tooling** | Broad (Postman, curl, etc.) | Specialized SOAP clients |

---

## Try It Yourself — Exercises

### Exercise 1: Use curl to Make HTTP Requests

`curl` is a command-line tool for making HTTP requests. Practice the following:

```bash
# GET request
curl -X GET https://jsonplaceholder.typicode.com/users/1

# GET with headers
curl -X GET https://jsonplaceholder.typicode.com/users/1 \
  -H "Accept: application/json"

# POST request with JSON body
curl -X POST https://jsonplaceholder.typicode.com/posts \
  -H "Content-Type: application/json" \
  -d '{"title": "My Post", "body": "Post content here", "userId": 1}'

# See response headers
curl -I https://jsonplaceholder.typicode.com/users

# Verbose output (shows full request and response including headers)
curl -v https://jsonplaceholder.typicode.com/users/1
```

---

### Exercise 2: Python requests Library

```python
import requests

# GET request
response = requests.get("https://jsonplaceholder.typicode.com/users/1")
print(f"Status: {response.status_code}")
print(f"Content-Type: {response.headers['Content-Type']}")
print(f"Body: {response.json()}")

# POST request
response = requests.post(
    "https://jsonplaceholder.typicode.com/posts",
    json={"title": "Test", "body": "Hello world", "userId": 1}
)
print(f"Status: {response.status_code}")  # Should be 201
print(f"New post ID: {response.json()['id']}")

# PUT request
response = requests.put(
    "https://jsonplaceholder.typicode.com/posts/1",
    json={"title": "Updated", "body": "New content", "userId": 1}
)

# PATCH request
response = requests.patch(
    "https://jsonplaceholder.typicode.com/posts/1",
    json={"title": "Just updating the title"}
)

# DELETE request
response = requests.delete("https://jsonplaceholder.typicode.com/posts/1")
print(f"Delete status: {response.status_code}")  # Should be 200
```

---

### Exercise 3: Identify HTTP Methods and Status Codes

For each of the following scenarios, decide what HTTP method to use and what status code to return:

1. A user queries their account balance — method: ?, status: ?
2. A user creates a new blog post — method: ?, status: ?
3. A user updates their email address (only the email field) — method: ?, status: ?
4. A user deletes a comment — method: ?, status: ?
5. A request arrives with an expired JWT token — status: ?
6. A user tries to access admin settings but is not an admin — status: ?
7. A user tries to register with an email that already exists — status: ?
8. The server crashes due to a database connection error — status: ?

---

### Exercise 4: Build a Simple HTTP Request Logger in Python

```python
import requests

def make_request_and_log(method, url, **kwargs):
    """Make an HTTP request and print a detailed log."""
    response = requests.request(method, url, **kwargs)
    
    print("=" * 60)
    print(f"REQUEST: {method} {url}")
    if kwargs.get("headers"):
        for k, v in kwargs["headers"].items():
            print(f"  Header: {k}: {v}")
    if kwargs.get("json"):
        print(f"  Body: {kwargs['json']}")
    print()
    print(f"RESPONSE: {response.status_code} {response.reason}")
    for k, v in response.headers.items():
        print(f"  {k}: {v}")
    print()
    try:
        print(f"  Body: {response.json()}")
    except Exception:
        print(f"  Body (text): {response.text[:200]}")
    print("=" * 60)
    
    return response

# Test it
make_request_and_log("GET", "https://jsonplaceholder.typicode.com/posts/1")
make_request_and_log(
    "POST",
    "https://jsonplaceholder.typicode.com/posts",
    json={"title": "Hello", "body": "World", "userId": 1}
)
```

---

## Summary

| Concept | Key Takeaway |
|---------|-------------|
| HTTP Request | 4 parts: request line, headers, blank line, body |
| HTTP Response | 4 parts: status line, headers, blank line, body |
| GET | Read — no body, safe, idempotent |
| POST | Create — has body, not safe, not idempotent |
| PUT | Replace entirely — has body, idempotent |
| PATCH | Partial update — has body |
| DELETE | Remove — 204 No Content on success |
| 2xx | Success; 201=Created, 204=No Content |
| 4xx | Client error; 401=Unauth, 403=Forbidden, 404=Not Found, 422=Validation |
| 5xx | Server error; 500=Internal, 502=Bad Gateway, 503=Unavailable |
| Bearer Token | `Authorization: Bearer <token>` |
| Basic Auth | `Authorization: Basic <base64(user:pass)>` |
| Sessions | Server stores state, sends cookie with session ID |
| JWT | Client holds token with embedded (signed) claims |
| REST | Resource-based URLs + HTTP verbs + JSON |
| SOAP | Protocol-based + XML + always POST |

**Next:** [03-advanced.md — SSL/TLS, TCP/UDP, and Web Security](./03-advanced.md) →
