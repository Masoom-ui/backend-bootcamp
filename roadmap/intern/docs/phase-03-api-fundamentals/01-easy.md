# 🟢 Easy — What is a REST API?

**Estimated time:** 2–3 hours  
**Goal:** Understand what APIs are, how HTTP works, and design your first REST API from scratch.

---

## Table of Contents

1. [What is an API?](#1-what-is-an-api)
2. [What is REST?](#2-what-is-rest)
3. [Resources and URIs](#3-resources-and-uris)
4. [HTTP Methods and CRUD](#4-http-methods-and-crud)
5. [Request and Response Anatomy](#5-request-and-response-anatomy)
6. [JSON — The Language of APIs](#6-json--the-language-of-apis)
7. [HTTP Status Codes](#7-http-status-codes)
8. [Designing Your First API](#8-designing-your-first-api)
9. [Testing APIs: Postman, curl, Browser](#9-testing-apis-postman-curl-browser)
10. [Common Mistakes & Fixes](#10-common-mistakes--fixes)
11. [Quiz](#11-quiz)

---

## 1. What is an API?

**API** stands for **Application Programming Interface**. That sounds complex, but you already use APIs every day without knowing it.

### The Restaurant Analogy

Imagine you are at a restaurant:

- **You** are the client (your app, your browser, your mobile app)
- **The kitchen** is the server (the database, the business logic)
- **The waiter** is the API

You don't walk into the kitchen and cook your own food. You tell the waiter what you want, the waiter goes to the kitchen, and comes back with your food. The waiter is the interface between you and the kitchen.

An API is the same thing. It is a defined way for one piece of software to ask another piece of software to do something — without needing to know how the other piece works internally.

### Real-world examples

| Scenario | Who is the client | Who is the server | What the API does |
|----------|------------------|-------------------|-------------------|
| Google Maps showing your location | Your mobile app | Google's servers | Returns GPS coordinates, map tiles |
| Stripe payment button | Your website | Stripe's servers | Processes credit card charge |
| Login with Google | Your app | Google's OAuth servers | Returns identity token |
| Weather widget | Your dashboard | OpenWeatherMap | Returns current temperature |
| Twitter feed | Twitter mobile app | Twitter's API servers | Returns tweets in a timeline |

### Why not just share a database?

Exposing a raw database to the internet would be catastrophic:

- Anyone could read, modify, or delete any data
- You cannot apply business rules (e.g. "a user can only edit their own posts")
- Changing the database schema would break all clients
- No rate limiting, no authentication, no logging

An API is a **controlled contract** — it exposes only what you want, with the rules you define.

---

## 2. What is REST?

REST stands for **Representational State Transfer**. It was defined in 2000 by Roy Fielding in his PhD dissertation. REST is not a protocol or a standard — it is an **architectural style**, a set of constraints that, when followed, produce a certain kind of system.

### The 6 REST Constraints

#### Constraint 1: Client-Server

The client and server are **separate** and communicate only through a well-defined interface.

- The client does not know how the server stores data
- The server does not know what kind of client is calling it
- They can evolve independently

**In practice:** Your React frontend and your FastAPI backend are completely separate processes. The frontend only knows the API contract, not the database schema.

#### Constraint 2: Stateless

Every request from the client to the server **must contain all information needed** to understand the request. The server does not store session state between requests.

- Each request is independent
- The server does not remember previous requests
- Authentication must be sent with every request (usually in a header)

**In practice:** You send a JWT token with every API request. The server verifies the token each time. The server never says "oh, this is the same user who logged in 5 minutes ago."

**Benefits:** Servers can scale horizontally — any server in a cluster can handle any request because no session state is stored on the server.

#### Constraint 3: Cacheable

Responses should indicate whether they **can be cached** by the client or intermediate proxies. Caching reduces server load and improves performance.

**In practice:** A `GET /products` response might include `Cache-Control: max-age=300` telling the client "this response is valid for 5 minutes, don't ask again."

#### Constraint 4: Uniform Interface

The API should have a **consistent interface** regardless of what resource you are accessing. This is what makes REST "RESTful."

The four sub-constraints of uniform interface:
1. **Identification of resources** — each resource has a unique URI
2. **Manipulation through representations** — clients interact with resources via JSON/XML representations
3. **Self-descriptive messages** — each message includes enough information to process it (Content-Type header)
4. **HATEOAS** — responses contain links to related actions (we cover this in intermediate)

#### Constraint 5: Layered System

The client does not know whether it is connected **directly to the server** or through intermediaries like load balancers, caches, or gateways.

**In practice:** Your API might go through Cloudflare CDN → Load Balancer → FastAPI server. The client just calls `https://api.example.com/users`.

#### Constraint 6: Code on Demand (Optional)

Servers can optionally send **executable code** to clients (like JavaScript). This is the only optional constraint.

**In practice:** Rarely used in REST APIs. A server might return JavaScript snippets to execute client-side validations.

---

## 3. Resources and URIs

In REST, everything is a **resource**. A resource is any piece of information that can be named.

Examples of resources:
- A user: `/users/42`
- A list of users: `/users`
- A product: `/products/laptop-pro-2024`
- An order: `/orders/ORD-2024-001`

### URI Design Rules

**Rule 1: Use nouns, not verbs**

The HTTP method is already the verb. The URI should identify the resource (a noun).

```
# WRONG — verb in the URI
GET /getUsers
POST /createUser
DELETE /deleteUser/42
GET /fetchProductById?id=5

# CORRECT — noun-based URIs
GET /users
POST /users
DELETE /users/42
GET /products/5
```

**Rule 2: Use plural nouns for collections**

```
# WRONG
GET /user
GET /product

# CORRECT
GET /users
GET /products
```

**Rule 3: Use lowercase and hyphens, not underscores or camelCase**

```
# WRONG
GET /UserProfiles
GET /user_profiles
GET /userProfiles

# CORRECT
GET /user-profiles
```

**Rule 4: Hierarchy with slashes**

Use path segments to show relationships:

```
GET /users/42/orders          # All orders for user 42
GET /users/42/orders/101      # Specific order 101 for user 42
GET /products/5/reviews       # All reviews for product 5
```

**Rule 5: Use query parameters for filtering, not path segments**

```
# WRONG — filtering as path
GET /users/active
GET /users/admin-role

# CORRECT — filtering as query parameters
GET /users?active=true
GET /users?role=admin
```

---

## 4. HTTP Methods and CRUD

Every database operation maps to a CRUD concept, and every CRUD concept maps to an HTTP method.

| HTTP Method | CRUD | Description |
|-------------|------|-------------|
| GET | Read | Retrieve a resource or list |
| POST | Create | Create a new resource |
| PUT | Update/Replace | Replace an entire resource |
| PATCH | Partial Update | Modify specific fields |
| DELETE | Delete | Remove a resource |

### GET — Read

Retrieve data. Never modify anything.

```http
GET /users          → returns a list of all users
GET /users/42       → returns the single user with ID 42
```

Properties:
- **Safe** — has no side effects, does not change server state
- **Idempotent** — calling it 100 times has the same result as calling it once

### POST — Create

Submit data to create a new resource.

```http
POST /users         → creates a new user (request body contains user data)
```

Properties:
- **Not safe** — changes server state (creates a record)
- **Not idempotent** — calling it 3 times creates 3 users

### PUT — Replace

Replace an entire existing resource. You must send the complete resource.

```http
PUT /users/42       → completely replaces user 42 with the data in the request body
```

Properties:
- **Not safe** — changes server state
- **Idempotent** — calling it 3 times with the same body results in the same resource state

### PATCH — Partial Update

Update only specific fields of a resource. You send only the fields you want to change.

```http
PATCH /users/42     → updates only the fields provided in the request body
```

```json
// PUT requires the entire user object
PUT /users/42
{
  "name": "Alice Updated",
  "email": "alice@example.com",
  "role": "admin",
  "active": true
}

// PATCH only needs what you're changing
PATCH /users/42
{
  "name": "Alice Updated"
}
```

### DELETE — Remove

Delete a resource.

```http
DELETE /users/42    → deletes user 42
```

Properties:
- **Not safe** — changes server state
- **Idempotent** — deleting the same resource 3 times: first call deletes it, subsequent calls get 404 (same final state)

---

## 5. Request and Response Anatomy

### HTTP Request Structure

Every HTTP request has:

1. **Request Line** — method + URI + HTTP version
2. **Headers** — key-value metadata
3. **Blank line** — separates headers from body
4. **Body** — optional data (for POST, PUT, PATCH)

```http
POST /api/v1/users HTTP/1.1
Host: api.example.com
Content-Type: application/json
Authorization: Bearer eyJhbGciOiJIUzI1NiJ9...
Accept: application/json
Content-Length: 67

{
  "name": "Alice Johnson",
  "email": "alice@example.com",
  "role": "viewer"
}
```

Breaking it down:
- `POST` — the HTTP method (verb)
- `/api/v1/users` — the URI (what resource to act on)
- `HTTP/1.1` — the protocol version
- `Host` — the server to send to
- `Content-Type: application/json` — tells the server the body is JSON
- `Authorization` — the caller's identity proof
- `Accept: application/json` — tells the server what format the client wants back
- The JSON body — the data to create

### HTTP Response Structure

Every HTTP response has:

1. **Status Line** — HTTP version + status code + reason phrase
2. **Headers** — key-value metadata
3. **Blank line**
4. **Body** — the response data

```http
HTTP/1.1 201 Created
Content-Type: application/json
Location: /api/v1/users/42
X-Request-ID: req_abc123

{
  "id": 42,
  "name": "Alice Johnson",
  "email": "alice@example.com",
  "role": "viewer",
  "created_at": "2024-01-15T10:30:00Z"
}
```

Breaking it down:
- `201 Created` — success, a resource was created
- `Content-Type: application/json` — the body is JSON
- `Location: /api/v1/users/42` — where the new resource lives
- `X-Request-ID` — a tracing ID for debugging

---

## 6. JSON — The Language of APIs

JSON (JavaScript Object Notation) is the universal data format for REST APIs. It is simple, human-readable, and supported by every programming language.

### JSON Data Types

```json
{
  "string_field": "hello world",
  "number_int": 42,
  "number_float": 3.14,
  "boolean_true": true,
  "boolean_false": false,
  "null_field": null,
  "array_field": [1, 2, 3, "four"],
  "nested_object": {
    "key": "value",
    "another": 99
  }
}
```

### JSON in a Realistic API Response

```json
{
  "data": {
    "id": 42,
    "name": "Alice Johnson",
    "email": "alice@example.com",
    "role": "admin",
    "active": true,
    "created_at": "2024-01-15T10:30:00Z",
    "updated_at": "2024-06-20T14:22:00Z",
    "profile": {
      "bio": "Senior engineer at Acme Corp",
      "avatar_url": "https://cdn.example.com/avatars/42.png"
    },
    "permissions": ["read:users", "write:products", "delete:orders"]
  },
  "meta": {
    "request_id": "req_abc123",
    "timestamp": "2024-06-20T14:22:15Z"
  }
}
```

### JSON Naming Conventions

Always use `snake_case` for JSON keys in REST APIs (Python convention):

```json
// CORRECT — snake_case
{
  "first_name": "Alice",
  "created_at": "2024-01-01",
  "is_active": true
}

// AVOID — camelCase (common in JavaScript but inconsistent with Python backends)
{
  "firstName": "Alice",
  "createdAt": "2024-01-01",
  "isActive": true
}
```

---

## 7. HTTP Status Codes

Status codes are grouped into five classes:

| Range | Class | Meaning |
|-------|-------|---------|
| 1xx | Informational | Request received, processing continues |
| 2xx | Success | Request was received, understood, and accepted |
| 3xx | Redirection | Further action needed |
| 4xx | Client Error | The request has an error |
| 5xx | Server Error | The server failed to fulfill a valid request |

### The Most Important Status Codes

#### 200 OK
The most common success response.

```
GET /users/42 → 200 OK
Body: { "id": 42, "name": "Alice" }
```

#### 201 Created
Used when a POST creates a new resource.

```
POST /users → 201 Created
Body: { "id": 43, "name": "Bob" }
Header: Location: /users/43
```

#### 204 No Content
Success, but nothing to return. Common for DELETE.

```
DELETE /users/42 → 204 No Content
Body: (empty)
```

#### 400 Bad Request
The request is malformed. The client sent invalid data.

```
POST /users
Body: { "email": "not-an-email" }
→ 400 Bad Request
Body: { "error": "Invalid email format" }
```

#### 401 Unauthorized
The client is not authenticated. They need to log in.

```
GET /users/42 (no Authorization header)
→ 401 Unauthorized
Body: { "error": "Authentication required" }
```

#### 403 Forbidden
The client IS authenticated but does NOT have permission.

```
DELETE /users/1 (authenticated as a regular user, not admin)
→ 403 Forbidden
Body: { "error": "You do not have permission to delete users" }
```

The difference between 401 and 403:
- **401**: "Who are you? Please identify yourself."
- **403**: "I know who you are, but you can't do that."

#### 404 Not Found
The resource does not exist.

```
GET /users/99999
→ 404 Not Found
Body: { "error": "User not found" }
```

#### 422 Unprocessable Entity
The request is well-formed but fails validation (common in FastAPI).

```
POST /users
Body: { "name": "", "age": -5 }
→ 422 Unprocessable Entity
Body: { "detail": [{ "field": "name", "error": "cannot be empty" }] }
```

#### 500 Internal Server Error
Something went wrong on the server. The client did nothing wrong.

```
GET /users
→ 500 Internal Server Error
Body: { "error": "Internal server error" }
(The actual error should be logged on the server, not exposed to clients)
```

### Status Code Decision Flow

```
Did the request reach the server?
  No → (network error, no HTTP response at all)
  Yes → Look at the code:
    2xx? → Success
    4xx? → Client made a mistake
      401? → Not logged in
      403? → Logged in but no permission
      404? → Resource doesn't exist
      422? → Data validation failed
    5xx? → Server has a bug or outage
```

---

## 8. Designing Your First API

Let's design a `/users` resource with all 5 CRUD endpoints.

### Resource: User

A user has these fields:
- `id` — auto-generated integer
- `name` — string
- `email` — string, unique
- `role` — string: "admin" or "viewer"
- `active` — boolean
- `created_at` — ISO 8601 datetime

### Endpoint 1: List Users

```http
GET /users

Response 200 OK:
{
  "data": [
    { "id": 1, "name": "Alice", "email": "alice@example.com", "role": "admin", "active": true },
    { "id": 2, "name": "Bob",   "email": "bob@example.com",   "role": "viewer", "active": true }
  ],
  "total": 2
}
```

### Endpoint 2: Get a Single User

```http
GET /users/1

Response 200 OK:
{
  "id": 1,
  "name": "Alice",
  "email": "alice@example.com",
  "role": "admin",
  "active": true,
  "created_at": "2024-01-01T00:00:00Z"
}

Response 404 Not Found (user doesn't exist):
{
  "error": "User with ID 1 not found"
}
```

### Endpoint 3: Create a User

```http
POST /users
Content-Type: application/json

Request Body:
{
  "name": "Charlie",
  "email": "charlie@example.com",
  "role": "viewer"
}

Response 201 Created:
{
  "id": 3,
  "name": "Charlie",
  "email": "charlie@example.com",
  "role": "viewer",
  "active": true,
  "created_at": "2024-06-20T10:00:00Z"
}

Response 409 Conflict (email already exists):
{
  "error": "User with email charlie@example.com already exists"
}
```

### Endpoint 4: Update a User (PATCH)

```http
PATCH /users/3
Content-Type: application/json

Request Body (only the fields to change):
{
  "name": "Charlie Updated"
}

Response 200 OK:
{
  "id": 3,
  "name": "Charlie Updated",
  "email": "charlie@example.com",
  "role": "viewer",
  "active": true,
  "created_at": "2024-06-20T10:00:00Z"
}
```

### Endpoint 5: Delete a User

```http
DELETE /users/3

Response 204 No Content
(empty body — success, resource deleted)

Response 404 Not Found (if user doesn't exist):
{
  "error": "User with ID 3 not found"
}
```

### Complete API Summary Table

| Method | URI | Description | Success Code | Body Required |
|--------|-----|-------------|-------------|---------------|
| GET | /users | List all users | 200 | No |
| GET | /users/{id} | Get one user | 200 | No |
| POST | /users | Create a user | 201 | Yes |
| PUT | /users/{id} | Replace a user | 200 | Yes (full object) |
| PATCH | /users/{id} | Partial update | 200 | Yes (changed fields) |
| DELETE | /users/{id} | Delete a user | 204 | No |

---

## 9. Testing APIs: Postman, curl, Browser

### Option 1: Browser

For GET requests, you can just visit the URL:

```
https://api.github.com/users/torvalds
```

Open that in your browser and see JSON data about the Linux creator.

**Limitations:** Only works for GET requests. You can't send request bodies.

### Option 2: curl

`curl` is a command-line tool available on every OS. It is the professional way to test APIs.

```bash
# GET request
curl https://api.github.com/users/torvalds

# GET with formatted output (requires jq)
curl https://api.github.com/users/torvalds | jq .

# POST request with JSON body
curl -X POST https://httpbin.org/post \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer mytoken" \
  -d '{"name": "Alice", "email": "alice@example.com"}'

# PATCH request
curl -X PATCH https://httpbin.org/patch \
  -H "Content-Type: application/json" \
  -d '{"name": "Alice Updated"}'

# DELETE request
curl -X DELETE https://httpbin.org/delete/42 \
  -H "Authorization: Bearer mytoken"

# See response headers
curl -i https://api.github.com/users/torvalds

# Silent mode (no progress bar)
curl -s https://api.github.com/users/torvalds | jq .login
```

`curl` flags reference:
- `-X` — specify HTTP method
- `-H` — add a header
- `-d` — request body data
- `-i` — include response headers in output
- `-s` — silent (no progress bar)
- `-o file.json` — save output to file
- `-v` — verbose (shows full request and response)

### Option 3: Postman

Postman is a GUI application for testing APIs. It is excellent for:
- Saving collections of requests
- Setting up environments (dev vs staging vs prod)
- Writing test scripts
- Sharing API collections with your team

Download at: https://www.postman.com/downloads/

Basic Postman workflow:
1. Create a new request
2. Select the HTTP method (GET, POST, etc.)
3. Enter the URL
4. Add headers in the Headers tab
5. Add a JSON body in the Body tab → select "raw" → select "JSON"
6. Click Send
7. See the response in the bottom panel

### Option 4: FastAPI Automatic Docs (Swagger UI)

When you build APIs with FastAPI, it automatically generates interactive documentation at `/docs`. This is the most convenient way to test your own API during development — no external tools needed.

---

## 10. Common Mistakes & Fixes

### Mistake 1: Using verbs in URIs

```
# WRONG
POST /createUser
GET /getUser/42
DELETE /removeUser/42

# FIX: Use nouns — the method IS the verb
POST /users
GET /users/42
DELETE /users/42
```

### Mistake 2: Returning 200 for everything

```python
# WRONG — returning 200 even for errors
@app.post("/users")
def create_user():
    return {"status": "error", "message": "email exists"}  # 200 with error!

# FIX — use correct status codes
@app.post("/users", status_code=201)
def create_user():
    ...
    raise HTTPException(status_code=409, detail="Email already exists")
```

### Mistake 3: Not sending Content-Type header

```bash
# WRONG — server doesn't know the body is JSON
curl -X POST /users -d '{"name": "Alice"}'

# FIX — always set Content-Type
curl -X POST /users \
  -H "Content-Type: application/json" \
  -d '{"name": "Alice"}'
```

### Mistake 4: Using PUT when you mean PATCH

```json
// You only want to change the name
// WRONG — using PUT with partial data CLEARS unspecified fields
PUT /users/42
{"name": "Alice Updated"}
// This replaces the entire user with just {name}, losing email, role, etc.

// FIX — use PATCH for partial updates
PATCH /users/42
{"name": "Alice Updated"}
```

### Mistake 5: Confusing 401 and 403

```
401 = "Who are you?" → Please log in
403 = "I know who you are, but no." → You don't have permission
```

### Mistake 6: Exposing internal error details to clients

```python
# WRONG — leaks database info
return {"error": f"psycopg2.errors.UniqueViolation: duplicate key value violates unique constraint 'users_email_key'"}

# FIX — return a generic error to the client, log the detail server-side
return {"error": "A user with this email already exists"}
```

---

## 11. Quiz

Test your understanding before moving to the intermediate level.

**Question 1:** An API endpoint creates a new product. Which HTTP method and status code should it use?

**Question 2:** What is the difference between `PUT /products/5` and `PATCH /products/5`?

**Question 3:** A client sends a request to `DELETE /orders/99`. The order with ID 99 was already deleted 10 minutes ago. What status code should the server return?

**Question 4:** True or False: A REST API server should store user session information between requests to avoid making clients re-authenticate.

**Question 5:** Rewrite these bad URIs to be RESTful:
- `POST /api/addNewProduct`
- `GET /api/getUserById?id=5`
- `DELETE /api/removeOrder`

**Question 6:** A user is logged in (authenticated) but tries to access another user's private data. What status code should the API return?

**Question 7:** What does the `Location` response header contain after a successful `POST /users`?

**Question 8:** Explain the difference between a 400 and a 422 status code. When would each be used?

---

**Answers:**

1. `POST /products` → `201 Created`
2. `PUT` replaces the entire resource (you must send all fields). `PATCH` updates only the fields you provide.
3. `404 Not Found` — the resource doesn't exist (it doesn't matter that it was deleted earlier).
4. **False** — REST is stateless. The server never stores session state.
5. Fixed: `POST /products`, `GET /users/5`, `DELETE /orders/{id}` (need an ID in the path)
6. `403 Forbidden`
7. The URI of the newly created resource, e.g. `/users/43`
8. `400 Bad Request` — the request syntax is wrong (missing required field, wrong type). `422 Unprocessable Entity` — the syntax is valid JSON but the data fails validation rules (email format wrong, age out of range).

---

**Next:** [02-intermediate.md](./02-intermediate.md) — API Design Best Practices
