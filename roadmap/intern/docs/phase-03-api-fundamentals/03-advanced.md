# 🔴 Advanced — API Design Patterns

**Estimated time:** 4–5 hours  
**Prerequisites:** 01-easy.md, 02-intermediate.md  
**Goal:** Design production-grade APIs for complex domains, implement standardised error formats, caching, rate limiting, and understand when REST is the wrong choice.

---

## Table of Contents

1. [Complete E-commerce API Design](#1-complete-e-commerce-api-design)
2. [RFC 7807: Problem Details Standard](#2-rfc-7807-problem-details-standard)
3. [Rate Limiting Headers](#3-rate-limiting-headers)
4. [Caching Strategies](#4-caching-strategies)
5. [OpenAPI and Swagger Overview](#5-openapi-and-swagger-overview)
6. [REST vs GraphQL vs gRPC](#6-rest-vs-graphql-vs-grpc)
7. [Webhook Design Patterns](#7-webhook-design-patterns)
8. [API Security Checklist](#8-api-security-checklist)
9. [Common Mistakes & Fixes](#9-common-mistakes--fixes)
10. [Quiz](#10-quiz)

---

## 1. Complete E-commerce API Design

A real-world e-commerce system requires coordinated resources. Let's design the complete API.

### Resources Overview

| Resource | Base URI | Description |
|----------|----------|-------------|
| Users | `/api/v1/users` | Customer accounts |
| Products | `/api/v1/products` | Product catalogue |
| Orders | `/api/v1/orders` | Customer orders |
| Cart | `/api/v1/cart` | Shopping cart (one per user) |
| Reviews | `/api/v1/products/{id}/reviews` | Product reviews |
| Addresses | `/api/v1/users/{id}/addresses` | Shipping addresses |

---

### Users API

#### List Users (Admin Only)

```bash
curl -X GET "https://api.shop.example.com/api/v1/users?role=customer&active=true&limit=20&offset=0" \
  -H "Authorization: Bearer <admin_token>"
```

```
GET /api/v1/users?role=customer&active=true&limit=20&offset=0

Response 200 OK:
{
  "data": [
    {
      "id": 1,
      "name": "Alice Johnson",
      "email": "alice@example.com",
      "role": "customer",
      "active": true,
      "created_at": "2024-01-10T08:00:00Z"
    }
  ],
  "pagination": { "total": 1250, "limit": 20, "offset": 0, "has_next": true }
}
```

#### Get Current User Profile

```bash
curl -X GET "https://api.shop.example.com/api/v1/users/me" \
  -H "Authorization: Bearer <user_token>"
```

```
GET /api/v1/users/me

Response 200 OK:
{
  "id": 42,
  "name": "Alice Johnson",
  "email": "alice@example.com",
  "role": "customer",
  "email_verified": true,
  "created_at": "2024-01-10T08:00:00Z"
}
```

#### Get User's Addresses

```bash
curl -X GET "https://api.shop.example.com/api/v1/users/42/addresses" \
  -H "Authorization: Bearer <user_token>"
```

```
GET /api/v1/users/42/addresses

Response 200 OK:
{
  "data": [
    {
      "id": 1,
      "label": "Home",
      "street": "123 Main St",
      "city": "San Francisco",
      "state": "CA",
      "zip": "94102",
      "country": "US",
      "is_default": true
    }
  ]
}
```

#### Add a Shipping Address

```bash
curl -X POST "https://api.shop.example.com/api/v1/users/42/addresses" \
  -H "Authorization: Bearer <user_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "label": "Work",
    "street": "456 Market St",
    "city": "San Francisco",
    "state": "CA",
    "zip": "94105",
    "country": "US"
  }'
```

```
Response 201 Created:
{
  "id": 2,
  "label": "Work",
  "street": "456 Market St",
  "city": "San Francisco",
  "state": "CA",
  "zip": "94105",
  "country": "US",
  "is_default": false
}
```

---

### Products API

#### List Products with Filtering

```bash
curl -X GET "https://api.shop.example.com/api/v1/products?category=electronics&price_min=100&price_max=1000&in_stock=true&sort=price&order=asc&limit=20&offset=0"
```

```
GET /api/v1/products?category=electronics&price_min=100&price_max=1000&in_stock=true&sort=price&order=asc&limit=20&offset=0

Response 200 OK:
{
  "data": [
    {
      "id": 1,
      "name": "Wireless Headphones X200",
      "slug": "wireless-headphones-x200",
      "description": "Premium noise-cancelling headphones",
      "price": 199.99,
      "compare_at_price": 249.99,
      "category": "electronics",
      "brand": "SoundMax",
      "in_stock": true,
      "stock_quantity": 150,
      "images": [
        "https://cdn.shop.com/products/1/main.jpg",
        "https://cdn.shop.com/products/1/side.jpg"
      ],
      "rating": 4.7,
      "review_count": 284
    }
  ],
  "pagination": { "total": 47, "limit": 20, "offset": 0 }
}
```

#### Get Single Product with Reviews

```bash
curl -X GET "https://api.shop.example.com/api/v1/products/1"
```

```
GET /api/v1/products/1

Response 200 OK:
{
  "id": 1,
  "name": "Wireless Headphones X200",
  "slug": "wireless-headphones-x200",
  "description": "...",
  "price": 199.99,
  "category": "electronics",
  "attributes": {
    "color": "black",
    "weight_grams": 250,
    "battery_hours": 30,
    "connectivity": "Bluetooth 5.0"
  },
  "variants": [
    { "id": 10, "color": "black", "price": 199.99, "stock": 150 },
    { "id": 11, "color": "white", "price": 199.99, "stock": 43 }
  ]
}
```

#### Create Product (Admin/Vendor)

```bash
curl -X POST "https://api.shop.example.com/api/v1/products" \
  -H "Authorization: Bearer <admin_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Wireless Headphones X200",
    "description": "Premium noise-cancelling headphones",
    "price": 199.99,
    "category_id": 5,
    "brand": "SoundMax",
    "stock_quantity": 200,
    "sku": "WH-X200-BLK"
  }'
```

```
Response 201 Created:
{
  "id": 1,
  "name": "Wireless Headphones X200",
  "slug": "wireless-headphones-x200",
  "price": 199.99,
  "created_at": "2024-06-20T10:00:00Z"
}
```

#### Product Reviews (Nested Resource)

```bash
# List reviews for a product
curl -X GET "https://api.shop.example.com/api/v1/products/1/reviews?sort=helpful&limit=10"

# Add a review
curl -X POST "https://api.shop.example.com/api/v1/products/1/reviews" \
  -H "Authorization: Bearer <user_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "rating": 5,
    "title": "Amazing headphones!",
    "body": "The noise cancellation is incredible. Worth every penny.",
    "verified_purchase": true
  }'
```

```
GET /api/v1/products/1/reviews Response 200 OK:
{
  "data": [
    {
      "id": 10,
      "user": { "id": 42, "name": "Alice J." },
      "rating": 5,
      "title": "Amazing headphones!",
      "body": "The noise cancellation is incredible.",
      "helpful_votes": 47,
      "verified_purchase": true,
      "created_at": "2024-05-01T14:00:00Z"
    }
  ],
  "summary": { "average_rating": 4.7, "total_reviews": 284 }
}
```

---

### Orders API

#### Create an Order

```bash
curl -X POST "https://api.shop.example.com/api/v1/orders" \
  -H "Authorization: Bearer <user_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "items": [
      { "product_id": 1, "variant_id": 10, "quantity": 2 },
      { "product_id": 5, "variant_id": null, "quantity": 1 }
    ],
    "shipping_address_id": 1,
    "payment_method_id": "pm_1234",
    "coupon_code": "SAVE10"
  }'
```

```
Response 201 Created:
{
  "id": "ORD-2024-001",
  "status": "pending",
  "items": [
    {
      "product_id": 1,
      "name": "Wireless Headphones X200",
      "quantity": 2,
      "unit_price": 199.99,
      "total": 399.98
    }
  ],
  "subtotal": 429.97,
  "discount": 42.99,
  "shipping": 9.99,
  "tax": 33.84,
  "total": 430.81,
  "estimated_delivery": "2024-06-25",
  "created_at": "2024-06-20T10:00:00Z"
}
```

#### Get Order Status

```bash
curl -X GET "https://api.shop.example.com/api/v1/orders/ORD-2024-001" \
  -H "Authorization: Bearer <user_token>"
```

#### Order State Transitions

```bash
# Cancel an order (state transition action)
curl -X POST "https://api.shop.example.com/api/v1/orders/ORD-2024-001/cancel" \
  -H "Authorization: Bearer <user_token>" \
  -H "Content-Type: application/json" \
  -d '{ "reason": "Changed my mind" }'

# Mark as shipped (Admin/warehouse)
curl -X POST "https://api.shop.example.com/api/v1/orders/ORD-2024-001/ship" \
  -H "Authorization: Bearer <admin_token>" \
  -H "Content-Type: application/json" \
  -d '{ "tracking_number": "1Z999AA1234567890", "carrier": "UPS" }'
```

Note: Actions that change state (like cancelling or shipping) are modelled as sub-resources with POST, not PATCH on the status field. This provides:
- A clear audit trail (when was the action taken, by whom)
- Ability to add action-specific fields (reason, tracking number)
- Clear error handling (cannot cancel a shipped order)

#### List User's Orders

```bash
curl -X GET "https://api.shop.example.com/api/v1/users/me/orders?status=shipped&limit=10&offset=0" \
  -H "Authorization: Bearer <user_token>"
```

---

### Cart API

The cart is a singleton resource per user — there is only one cart per user, not a collection.

```bash
# Get my cart
curl -X GET "https://api.shop.example.com/api/v1/cart" \
  -H "Authorization: Bearer <user_token>"

# Add item to cart
curl -X POST "https://api.shop.example.com/api/v1/cart/items" \
  -H "Authorization: Bearer <user_token>" \
  -H "Content-Type: application/json" \
  -d '{ "product_id": 1, "variant_id": 10, "quantity": 1 }'

# Update quantity of a cart item
curl -X PATCH "https://api.shop.example.com/api/v1/cart/items/10" \
  -H "Authorization: Bearer <user_token>" \
  -H "Content-Type: application/json" \
  -d '{ "quantity": 3 }'

# Remove item from cart
curl -X DELETE "https://api.shop.example.com/api/v1/cart/items/10" \
  -H "Authorization: Bearer <user_token>"

# Clear the cart
curl -X DELETE "https://api.shop.example.com/api/v1/cart" \
  -H "Authorization: Bearer <user_token>"

# Checkout (converts cart to order)
curl -X POST "https://api.shop.example.com/api/v1/cart/checkout" \
  -H "Authorization: Bearer <user_token>" \
  -H "Content-Type: application/json" \
  -d '{ "shipping_address_id": 1, "payment_method_id": "pm_1234" }'
```

---

## 2. RFC 7807: Problem Details Standard

A standardised error response format. Before RFC 7807, every API invented its own error format:

```json
// Company A
{ "error": "User not found" }

// Company B
{ "message": "Not Found", "code": 404 }

// Company C
{ "errors": [{ "field": "email", "message": "Invalid" }] }
```

RFC 7807 defines a standard `application/problem+json` content type:

```json
{
  "type": "https://errors.example.com/user-not-found",
  "title": "User Not Found",
  "status": 404,
  "detail": "No user found with ID 42 in the system.",
  "instance": "/api/v1/users/42",
  "request_id": "req_abc123"
}
```

Fields:
- `type` — URI identifying the error type (links to documentation)
- `title` — Human-readable summary (constant for this error type)
- `status` — HTTP status code (must match the HTTP response status)
- `detail` — Human-readable explanation for this specific occurrence
- `instance` — URI of the specific request that caused the error

### Validation Error (Extended RFC 7807)

```json
{
  "type": "https://errors.example.com/validation-error",
  "title": "Validation Error",
  "status": 422,
  "detail": "The request body contains invalid data.",
  "instance": "/api/v1/users",
  "errors": [
    {
      "field": "email",
      "code": "invalid_format",
      "message": "Email must be a valid email address."
    },
    {
      "field": "age",
      "code": "out_of_range",
      "message": "Age must be between 0 and 150."
    }
  ]
}
```

### FastAPI Implementation

```python
from fastapi import Request
from fastapi.responses import JSONResponse

class ProblemDetail(Exception):
    def __init__(
        self,
        type_uri: str,
        title: str,
        status: int,
        detail: str,
        instance: str | None = None,
        extra: dict | None = None,
    ):
        self.type_uri = type_uri
        self.title = title
        self.status = status
        self.detail = detail
        self.instance = instance
        self.extra = extra or {}

@app.exception_handler(ProblemDetail)
async def problem_detail_handler(request: Request, exc: ProblemDetail) -> JSONResponse:
    body = {
        "type": exc.type_uri,
        "title": exc.title,
        "status": exc.status,
        "detail": exc.detail,
        "instance": exc.instance or str(request.url.path),
        **exc.extra,
    }
    return JSONResponse(
        status_code=exc.status,
        content=body,
        media_type="application/problem+json",
    )
```

---

## 3. Rate Limiting Headers

Rate limiting protects your API from abuse. Every rate-limited API should communicate limits in response headers.

### Standard Headers

```http
HTTP/1.1 200 OK
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 847
X-RateLimit-Reset: 1719878400
X-RateLimit-Window: 3600
```

| Header | Meaning |
|--------|---------|
| `X-RateLimit-Limit` | Maximum requests per window |
| `X-RateLimit-Remaining` | Requests left in the current window |
| `X-RateLimit-Reset` | Unix timestamp when the window resets |
| `X-RateLimit-Window` | Window duration in seconds |

### When Rate Limit is Exceeded

```http
HTTP/1.1 429 Too Many Requests
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1719878400
Retry-After: 153

{
  "type": "https://errors.example.com/rate-limit-exceeded",
  "title": "Too Many Requests",
  "status": 429,
  "detail": "You have exceeded 1000 requests per hour. Try again in 153 seconds.",
  "retry_after": 153
}
```

### Common Rate Limiting Strategies

| Strategy | Description | Use Case |
|----------|-------------|----------|
| **Fixed Window** | N requests per time window | Simple, common |
| **Sliding Window** | N requests in the last N seconds | More accurate |
| **Token Bucket** | Replenish N tokens/second, use 1 per request | Allows bursting |
| **Leaky Bucket** | Process at a fixed rate | Smooth traffic |

---

## 4. Caching Strategies

Caching reduces load and improves response times. Three main mechanisms:

### Cache-Control Directives

```http
# Don't cache at all (sensitive data)
Cache-Control: no-store

# Must revalidate with server before using cache
Cache-Control: no-cache

# Cache for 5 minutes in all caches
Cache-Control: public, max-age=300

# Cache for 1 hour, only in browser (not CDN)
Cache-Control: private, max-age=3600

# Serve stale for 60s while fetching fresh; treat stale as error if unreachable
Cache-Control: max-age=300, stale-while-revalidate=60, stale-if-error=86400
```

### ETag — Entity Tag

The server sends a hash of the response. The client sends it back on subsequent requests. If the content hasn't changed, the server returns `304 Not Modified` with no body — saves bandwidth.

```
Step 1: Client makes initial request
GET /products/1

Response:
200 OK
ETag: "d4f8a2b1c3e5"
Cache-Control: max-age=60
Body: { "id": 1, "name": "Headphones", "price": 199.99 }

Step 2: 5 minutes later, cache expires. Client revalidates.
GET /products/1
If-None-Match: "d4f8a2b1c3e5"

Response (product unchanged):
304 Not Modified
ETag: "d4f8a2b1c3e5"
Body: (empty — client uses its cached copy)

Response (product was updated):
200 OK
ETag: "f9e7d6c5b4a3"
Body: { "id": 1, "name": "Headphones", "price": 179.99 }
```

### Last-Modified — Conditional Requests

Alternative to ETag, using timestamps:

```
GET /products/1
Response:
200 OK
Last-Modified: Wed, 19 Jun 2024 08:00:00 GMT

# Subsequent request
GET /products/1
If-Modified-Since: Wed, 19 Jun 2024 08:00:00 GMT

# If unchanged
304 Not Modified

# If changed since that date
200 OK
Last-Modified: Thu, 20 Jun 2024 14:30:00 GMT
Body: { updated product data }
```

### FastAPI Implementation

```python
from fastapi import Response
import hashlib, json

@app.get("/products/{product_id}")
async def get_product(product_id: int, response: Response) -> dict:
    product = get_product_from_db(product_id)
    
    # Generate ETag from product data
    content = json.dumps(product, sort_keys=True)
    etag = hashlib.md5(content.encode()).hexdigest()
    
    response.headers["ETag"] = f'"{etag}"'
    response.headers["Cache-Control"] = "public, max-age=300"
    
    return product
```

---

## 5. OpenAPI and Swagger Overview

**OpenAPI** (formerly Swagger) is a specification for describing REST APIs in a machine-readable format (JSON or YAML). It defines endpoints, parameters, request/response schemas, authentication, and more.

### Why OpenAPI Matters

1. **Automatic documentation** — Swagger UI, ReDoc generated automatically
2. **Client generation** — Generate client SDKs in 50+ languages from the spec
3. **Contract testing** — Validate requests/responses against the spec
4. **Team communication** — Frontend and backend agree on the API contract before coding

### What an OpenAPI Spec Looks Like

```yaml
openapi: "3.1.0"
info:
  title: "E-commerce API"
  version: "1.0.0"
  description: "REST API for the example shop"

servers:
  - url: "https://api.shop.example.com/api/v1"
    description: "Production"
  - url: "http://localhost:8000/api/v1"
    description: "Development"

paths:
  /users:
    get:
      summary: "List users"
      tags: ["Users"]
      parameters:
        - name: limit
          in: query
          schema: { type: integer, default: 20, maximum: 100 }
        - name: offset
          in: query
          schema: { type: integer, default: 0 }
      responses:
        "200":
          description: "Success"
          content:
            application/json:
              schema:
                type: object
                properties:
                  data:
                    type: array
                    items:
                      $ref: "#/components/schemas/User"
    post:
      summary: "Create user"
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: "#/components/schemas/UserCreate"
      responses:
        "201":
          description: "User created"

components:
  schemas:
    User:
      type: object
      properties:
        id: { type: integer }
        name: { type: string }
        email: { type: string, format: email }
    UserCreate:
      type: object
      required: [name, email]
      properties:
        name: { type: string, minLength: 1 }
        email: { type: string, format: email }
```

**FastAPI generates this automatically** from your Python code and Pydantic models. You get Swagger UI at `/docs` and ReDoc at `/redoc` for free.

---

## 6. REST vs GraphQL vs gRPC

### REST

**Strengths:**
- Universal — every HTTP client works
- Easy to understand and debug (readable URLs, standard methods)
- Great caching support
- Excellent tooling (Postman, curl, Swagger)
- Good for public APIs

**Weaknesses:**
- Over-fetching — getting more data than you need
- Under-fetching — needing multiple requests to get related data
- No strong typing contract without OpenAPI

**Best for:** Public APIs, CRUD-heavy apps, mobile backends, most web services

### GraphQL

GraphQL is a query language and runtime for APIs. Clients specify exactly what data they need.

```graphql
# Client specifies exact fields — no over-fetching
query {
  user(id: 42) {
    name
    email
    orders(last: 5) {
      id
      total
      status
      items {
        product {
          name
          price
        }
        quantity
      }
    }
  }
}
```

```json
Response:
{
  "data": {
    "user": {
      "name": "Alice",
      "email": "alice@example.com",
      "orders": [
        {
          "id": "ORD-001",
          "total": 299.00,
          "status": "shipped",
          "items": [
            { "product": { "name": "Headphones", "price": 199.99 }, "quantity": 1 }
          ]
        }
      ]
    }
  }
}
```

**Strengths:**
- No over-fetching or under-fetching
- Single endpoint for all operations
- Strong typed schema
- Great for complex, relationship-heavy data

**Weaknesses:**
- Complex to implement and cache
- Higher learning curve
- Overkill for simple CRUD
- Difficult to rate-limit (all requests hit one endpoint)

**Best for:** Mobile apps (bandwidth savings), complex dashboards, apps where different clients need very different data shapes

### gRPC

gRPC uses Protocol Buffers (binary format) over HTTP/2. Extremely fast.

```protobuf
// Define the service in a .proto file
service UserService {
  rpc GetUser (GetUserRequest) returns (User);
  rpc ListUsers (ListUsersRequest) returns (stream User);
  rpc CreateUser (CreateUserRequest) returns (User);
}

message User {
  int32 id = 1;
  string name = 2;
  string email = 3;
}
```

**Strengths:**
- 7-10x faster than REST (binary format, HTTP/2 multiplexing)
- Streaming (server can push data to client)
- Strong contract (proto files)
- Code generation for all languages

**Weaknesses:**
- Not human-readable (binary protocol)
- Hard to debug
- Browser support requires grpc-web proxy
- Cannot use curl or browser dev tools

**Best for:** Internal microservice-to-microservice communication, real-time streaming, performance-critical services

### Comparison Table

| | REST | GraphQL | gRPC |
|--|------|---------|------|
| Protocol | HTTP/1.1 | HTTP/1.1 | HTTP/2 |
| Format | JSON | JSON | Protobuf (binary) |
| Schema | Optional (OpenAPI) | Required (SDL) | Required (.proto) |
| Browser support | Native | Native | Via proxy |
| Performance | Good | Good | Excellent |
| Caching | Excellent | Difficult | N/A |
| Learning curve | Low | Medium | High |
| Best use case | Public APIs | Mobile/complex UI | Microservices |

---

## 7. Webhook Design Patterns

Webhooks are "reverse APIs" — instead of you polling the server for updates, the server calls your URL when something happens.

### The Problem Webhooks Solve

```
Without webhooks — polling (inefficient):
Your app → GET /orders/status every 30 seconds
→ 95% of the time: "no change" (wasted requests)
→ 5% of the time: "status changed!"

With webhooks — event-driven:
Your app registers: "Call https://yourapp.com/webhooks when an order ships"
Payment service → POST https://yourapp.com/webhooks/orders (when it ships)
```

### Webhook Registration

```bash
# Register a webhook endpoint
curl -X POST "https://api.shop.example.com/api/v1/webhooks" \
  -H "Authorization: Bearer <admin_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://yourapp.com/webhooks/shop",
    "events": ["order.shipped", "order.cancelled", "payment.failed"],
    "secret": "your-webhook-secret"
  }'

Response 201 Created:
{
  "id": "wh_abc123",
  "url": "https://yourapp.com/webhooks/shop",
  "events": ["order.shipped", "order.cancelled", "payment.failed"],
  "active": true,
  "created_at": "2024-06-20T10:00:00Z"
}
```

### Webhook Delivery Format

```http
POST https://yourapp.com/webhooks/shop
Content-Type: application/json
X-Webhook-ID: evt_xyz789
X-Webhook-Signature: sha256=abc123def456...
X-Webhook-Timestamp: 1719878400

{
  "event": "order.shipped",
  "id": "evt_xyz789",
  "timestamp": "2024-06-20T14:30:00Z",
  "data": {
    "order_id": "ORD-2024-001",
    "tracking_number": "1Z999AA1234567890",
    "carrier": "UPS",
    "estimated_delivery": "2024-06-25"
  }
}
```

### Webhook Signature Verification

Never trust a webhook without verifying the signature. Anyone can call your webhook URL.

```python
import hmac, hashlib, time

def verify_webhook_signature(
    payload: bytes,
    signature_header: str,
    timestamp_header: str,
    secret: str,
    tolerance_seconds: int = 300,
) -> bool:
    # Reject old timestamps (replay attack prevention)
    timestamp = int(timestamp_header)
    if abs(time.time() - timestamp) > tolerance_seconds:
        return False
    
    # Reconstruct the signed string
    signed_string = f"{timestamp}.{payload.decode()}"
    
    # Compute HMAC-SHA256
    expected_sig = hmac.new(
        secret.encode(),
        signed_string.encode(),
        hashlib.sha256,
    ).hexdigest()
    
    # Compare securely (constant-time comparison prevents timing attacks)
    return hmac.compare_digest(f"sha256={expected_sig}", signature_header)

# In your FastAPI endpoint
@app.post("/webhooks/shop")
async def handle_webhook(request: Request) -> dict:
    payload = await request.body()
    signature = request.headers.get("X-Webhook-Signature", "")
    timestamp = request.headers.get("X-Webhook-Timestamp", "0")
    
    if not verify_webhook_signature(payload, signature, timestamp, settings.webhook_secret):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")
    
    event = await request.json()
    # Process event...
    return {"received": True}
```

### Webhook Best Practices

```
✅ Respond with 200 immediately — do processing in background
✅ Implement signature verification
✅ Store and process events idempotently (handle duplicates)
✅ Implement a dead letter queue for failed deliveries
✅ Provide a webhook replay mechanism (dashboard to resend events)
❌ Don't do long processing in the webhook handler
❌ Don't trust the payload without verification
❌ Don't fail silently on delivery errors
```

---

## 8. API Security Checklist

### Authentication & Authorization

```
✅ All non-public endpoints require authentication
✅ Use HTTPS everywhere — never HTTP in production
✅ JWT tokens have short expiry (15 min - 1 hour)
✅ Refresh tokens are rotated on use
✅ Implement proper RBAC (role-based access control)
✅ Validate that users can only access their own data
✅ Use timing-safe comparison for secrets (hmac.compare_digest)
❌ Never return different errors for "user not found" vs "wrong password" (prevents user enumeration)
❌ Never expose internal user IDs that enable enumeration (use UUIDs or obfuscate)
```

### Input Validation

```
✅ Validate all input at the API boundary (Pydantic does this)
✅ Sanitize free-text fields before storing (prevent XSS)
✅ Use parameterized queries — never string-format SQL
✅ Validate file uploads: check MIME type, file size, scan for malware
✅ Limit request body size
❌ Never trust client-provided IDs for ownership checks
❌ Never eval() user-provided data
```

### Rate Limiting & Availability

```
✅ Rate limit all endpoints — especially auth endpoints
✅ Implement exponential backoff on failed logins
✅ Lock accounts after N failed login attempts
✅ Rate limit by IP and by authenticated user
✅ Implement request size limits
```

### Information Exposure

```
✅ Return generic error messages to clients (log details server-side)
✅ Remove server version from response headers
✅ Exclude internal paths from error messages
✅ Redact passwords, tokens from logs
❌ Never return stack traces to clients
❌ Never expose database connection strings
❌ Never log sensitive data (passwords, tokens, PII)
```

### Security Headers

```http
# Every API response should include:
Strict-Transport-Security: max-age=31536000; includeSubDomains; preload
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
Content-Security-Policy: default-src 'none'
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: camera=(), microphone=(), geolocation=()
```

---

## 9. Common Mistakes & Fixes

### Mistake 1: Returning Stack Traces in Production

```python
# WRONG — exposes internal details
@app.exception_handler(Exception)
async def global_handler(request, exc):
    import traceback
    return JSONResponse({"error": traceback.format_exc()})  # NEVER do this

# FIX — generic response, detailed logs
@app.exception_handler(Exception)
async def global_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error for request %s", request.url)
    return JSONResponse(
        status_code=500,
        content={"error": "An internal error occurred. Please try again."}
    )
```

### Mistake 2: Exposing Sequential Integer IDs

```
# WRONG — exposes user count, allows enumeration
GET /users/1
GET /users/2
GET /users/3...

# FIX — use UUID or obfuscated IDs
GET /users/550e8400-e29b-41d4-a716-446655440000
```

### Mistake 3: Not Validating Ownership

```python
# WRONG — user 42 can see user 99's orders!
@app.get("/orders/{order_id}")
async def get_order(order_id: int):
    return db.query(Order).filter(Order.id == order_id).first()

# FIX — always scope by authenticated user
@app.get("/orders/{order_id}")
async def get_order(order_id: int, current_user: User = Depends(get_current_user)):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == current_user.id  # ownership check
    ).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order
```

---

## 10. Quiz

**Question 1:** In the e-commerce API, you want to allow cancelling an order. Should you use `PATCH /orders/101 {"status": "cancelled"}` or `POST /orders/101/cancel`? Justify your answer.

**Question 2:** A webhook delivery fails (your server returns 500). What should the sending service do? How many retries, with what delay?

**Question 3:** An attacker registers a malicious webhook URL and starts receiving your events. What is missing in your webhook implementation?

**Question 4:** A client sends `GET /products/1` with `If-None-Match: "abc123"`. The product has not changed. What status code and body should you return?

**Question 5:** Your API is being scraped. Calls from one IP reach 10,000 requests per minute. What headers should appear in your 429 response?

**Question 6:** Which would you use — REST or gRPC — for: (a) a public payments API, (b) communication between your inventory service and order service, (c) a mobile app getting a newsfeed?

---

**Answers:**

1. `POST /orders/101/cancel` is better. Using state machine actions (not PATCH on status) provides: separate endpoint per valid transition, ability to add action-specific data (cancellation reason), clear audit trail, prevention of invalid transitions (cannot cancel a delivered order).

2. The service should retry with exponential backoff: after 1 min, 5 min, 30 min, 2 hours, 24 hours. After all retries exhausted, move to a dead letter queue and alert the operator. Each event should have a unique ID so the receiver can deduplicate.

3. Webhook signature verification is missing. Without it, anyone who knows your webhook URL can send fake events. Add HMAC-SHA256 signing of the payload with a shared secret.

4. `304 Not Modified` with an empty body. The client should use its cached copy.

5. At minimum: `X-RateLimit-Limit`, `X-RateLimit-Remaining: 0`, `X-RateLimit-Reset` (timestamp), `Retry-After` (seconds). Also consider IP blocking after sustained abuse.

6. (a) REST — public API needs browser compatibility, debuggability, good tooling. (b) gRPC — internal service, binary protocol, much faster, strong contract. (c) REST or GraphQL — mobile benefits from GraphQL's precise data fetching to reduce bandwidth.

---

**Next:** [Phase 4 FastAPI](../../docs/phase-04-fastapi/README.md) — Now implement everything you designed here!
