# Documentation, OpenAPI & Semantic Versioning

## Table of Contents
- [Why Documentation Is Not Optional](#why-documentation-is-not-optional)
- [OpenAPI and Swagger in FastAPI](#openapi-and-swagger-in-fastapi)
- [Semantic Versioning](#semantic-versioning)
- [README Best Practices](#readme-best-practices)
- [Code Documentation Standards](#code-documentation-standards)

---

## Why Documentation Is Not Optional

Documentation is often described as a "nice to have" that teams write after the real work is done. This is backwards. Documentation **is** part of the work.

**Who breaks when documentation is missing:**

- **Frontend engineers** — cannot build a UI without knowing what the API returns
- **Mobile developers** — cannot integrate without response schemas
- **QA engineers** — cannot write meaningful tests without knowing intended behaviour
- **DevOps/SRE** — cannot deploy safely without knowing configuration options
- **Your future self** — six months later, you will not remember what that undocumented parameter does

**The real cost:** A single undocumented API endpoint can cause hours of back-and-forth in Slack, a support ticket that escalates to you, or a bug where the frontend assumed the wrong response shape.

FastAPI makes good API documentation nearly free. There is no excuse for shipping undocumented endpoints.

---

## OpenAPI and Swagger in FastAPI

FastAPI automatically generates an OpenAPI specification from your route definitions. By default, it is available at:
- `/docs` — Swagger UI (interactive)
- `/redoc` — ReDoc (readable)
- `/openapi.json` — Raw OpenAPI JSON

Your job is to make this auto-generated documentation actually useful.

---

### Adding Descriptions to Routes

Without documentation:
```python
@router.post("/users")
async def create_user(data: UserCreate, db: AsyncSession = Depends(get_db)):
    return await user_service.create(db, data)
```

With documentation:
```python
@router.post(
    "/users",
    status_code=201,
    response_model=UserResponse,
    summary="Create a new user account",
    description="""
Create a new user account with email and password.

**Email must be unique.** If the email already exists, returns 409 Conflict.

After creation, a verification email is sent to the provided address.
The account is functional immediately but some features require verification.
    """,
    response_description="The created user object. Password is never returned.",
    responses={
        201: {"description": "User created successfully"},
        409: {"description": "Email address already registered"},
        422: {"description": "Validation error in request body"},
    },
)
async def create_user(
    data: UserCreate,
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Create a new user. Sends a welcome email via Celery."""
    return await user_service.create(db, data)
```

---

### Adding Examples to Schemas

Without examples, Swagger shows placeholder types. With examples, it shows realistic sample data.

```python
from pydantic import BaseModel, Field, EmailStr

class UserCreate(BaseModel):
    email: EmailStr = Field(
        ...,
        description="User's email address. Must be unique across the system.",
        examples=["alice@example.com"],
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=72,
        description="Password (8–72 characters). Stored as bcrypt hash.",
        examples=["MySecureP@ssw0rd"],
    )
    name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="User's display name.",
        examples=["Alice Smith"],
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "email": "alice@example.com",
                    "password": "MySecureP@ssw0rd",
                    "name": "Alice Smith",
                }
            ]
        }
    }


class UserResponse(BaseModel):
    id: int = Field(..., description="Unique user identifier.", examples=[123])
    email: EmailStr = Field(..., description="User's email address.")
    name: str = Field(..., description="User's display name.")
    is_verified: bool = Field(..., description="True if email has been verified.")
    created_at: datetime = Field(..., description="Account creation timestamp (UTC).")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "id": 123,
                    "email": "alice@example.com",
                    "name": "Alice Smith",
                    "is_verified": True,
                    "created_at": "2024-01-15T10:30:00Z",
                }
            ]
        }
    }
```

---

### Using Tags for Grouping

Tags group related endpoints in Swagger UI. Without tags, every endpoint is a flat list.

```python
# Define tags with descriptions at the app level
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

app = FastAPI()

# Custom OpenAPI metadata
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    schema = get_openapi(
        title="MyApp API",
        version="2.1.0",
        description="REST API for MyApp. All endpoints require authentication unless marked public.",
        terms_of_service="https://myapp.com/terms",
        contact={"name": "API Support", "email": "api@myapp.com"},
        license_info={"name": "MIT"},
        routes=app.routes,
        tags=[
            {
                "name": "auth",
                "description": "Authentication and token management.",
            },
            {
                "name": "users",
                "description": "User account management. Most endpoints require authentication.",
            },
            {
                "name": "orders",
                "description": "Order lifecycle: create, track, cancel.",
            },
            {
                "name": "admin",
                "description": "Admin-only endpoints. Requires admin role.",
            },
        ],
    )
    app.openapi_schema = schema
    return schema

app.openapi = custom_openapi
```

Use tags on each router:
```python
router = APIRouter(prefix="/users", tags=["users"])

@router.get(
    "/{user_id}",
    tags=["users"],
    summary="Get user by ID",
)
async def get_user(user_id: int) -> UserResponse:
    ...
```

---

### `operation_id` Naming

FastAPI auto-generates `operationId` values. These are used by code generation tools (OpenAPI generators for TypeScript clients, etc.). Auto-generated IDs look like `get_user_users__user_id__get`.

Set explicit, clean operation IDs:

```python
@router.get(
    "/{user_id}",
    operation_id="get_user",
    summary="Get user by ID",
)
async def get_user(...):
    ...

@router.post(
    "/",
    operation_id="create_user",
    summary="Create a new user",
)
async def create_user(...):
    ...

@router.delete(
    "/{user_id}",
    operation_id="delete_user",
    summary="Delete a user",
)
async def delete_user(...):
    ...
```

Generated TypeScript client will have `api.getUser(userId)` instead of `api.getUserUsersUserIdGet(userId)`.

---

### Response Documentation

Always document all possible response codes:

```python
@router.post(
    "/auth/login",
    response_model=TokenResponse,
    responses={
        200: {
            "description": "Login successful",
            "content": {
                "application/json": {
                    "example": {
                        "access_token": "eyJhbGciOiJIUzI1NiIs...",
                        "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
                        "token_type": "Bearer",
                        "expires_in": 1800,
                    }
                }
            },
        },
        401: {
            "description": "Invalid email or password",
            "content": {
                "application/json": {
                    "example": {"error": {"code": "UNAUTHORIZED", "message": "Invalid credentials"}}
                }
            },
        },
        429: {
            "description": "Too many login attempts",
            "headers": {
                "Retry-After": {
                    "description": "Seconds until rate limit resets",
                    "schema": {"type": "integer"},
                }
            },
        },
    },
)
async def login(credentials: LoginCredentials) -> TokenResponse:
    ...
```

---

### Hiding Internal Endpoints

Some endpoints should not appear in public docs (health checks, internal admin, etc.):

```python
@router.get(
    "/internal/health",
    include_in_schema=False,  # Hidden from Swagger UI
)
async def internal_health():
    return {"status": "ok"}
```

---

## Semantic Versioning

### MAJOR.MINOR.PATCH

Semantic Versioning (SemVer) is the standard for communicating the nature of changes in software releases.

Given version `2.1.4`:
- `2` = MAJOR version
- `1` = MINOR version
- `4` = PATCH version

---

### When to Bump Each Number

**PATCH** — Bug fixes that do not change the API contract.

```
2.1.3 → 2.1.4
```

Examples:
- Fix a null pointer error in `get_user`
- Fix incorrect date format in a response
- Fix a performance regression
- Fix incorrect HTTP status code (200 → 404 for missing resource)

Important: even though a status code fix is technically a behavioral change, it is a **bug fix**, so PATCH is correct.

---

**MINOR** — New backwards-compatible features.

```
2.1.4 → 2.2.0  (PATCH resets to 0)
```

Examples:
- Add a new endpoint `GET /users/{id}/posts`
- Add a new optional query parameter to an existing endpoint
- Add a new optional field to a response body
- Deprecate an endpoint (but keep it working)

"Backwards-compatible" means existing clients continue to work without changes.

---

**MAJOR** — Breaking changes.

```
2.2.0 → 3.0.0  (MINOR and PATCH reset to 0)
```

Examples:
- Remove an endpoint
- Rename or remove a required request field
- Change the type of a response field (e.g., `id` from `int` to `UUID`)
- Change authentication mechanism
- Change URL structure

When you bump MAJOR, existing clients break unless they update. Always communicate this with a migration guide.

---

### Pre-Release Versions

Before releasing a major version, use pre-release identifiers:

```
3.0.0-alpha.1   → Very early, unstable, for internal testing
3.0.0-beta.1    → Feature-complete but may have bugs
3.0.0-rc.1      → Release candidate, should be stable
3.0.0           → Final release
```

In `pyproject.toml`:
```toml
[tool.poetry]
version = "3.0.0-rc.1"
```

---

### API Versioning vs Library Versioning

Confusingly, there are two things you version:
1. Your **Python package** version (SemVer in `pyproject.toml`)
2. Your **API** version (URI versioning: `/api/v1/`, `/api/v2/`)

They are related but not the same. Your package can be version `4.3.1` while your API is on `/api/v2/`.

**Rule:** API version increments happen much less frequently than package versions. Only bump the API version when you make a **breaking change to the public API contract**.

---

## README Best Practices

A great README answers five questions a new developer has:
1. What does this project do?
2. How do I run it locally?
3. What environment variables does it need?
4. What are the API endpoints?
5. How do I contribute?

### README Template

```markdown
# MyApp API

> [One-line description of what this service does]
> FastAPI-based REST API for managing user accounts, orders, and payments.

## Table of Contents
- [Requirements](#requirements)
- [Quick Start](#quick-start)
- [Environment Variables](#environment-variables)
- [API Endpoints](#api-endpoints)
- [Running Tests](#running-tests)
- [Project Structure](#project-structure)
- [Contributing](#contributing)

## Requirements
- Python 3.10+
- PostgreSQL 14+
- Redis 7+
- Docker + Docker Compose (for local development)

## Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/org/myapp-api
cd myapp-api

# 2. Copy environment file
cp .env.example .env
# Edit .env with your values

# 3. Start dependencies
docker-compose up -d db redis

# 4. Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 5. Install dependencies
pip install -r requirements.txt

# 6. Run migrations
alembic upgrade head

# 7. Start the server
uvicorn app.main:app --reload
```

API available at: http://localhost:8000
Swagger docs: http://localhost:8000/docs

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `DATABASE_URL` | Yes | — | PostgreSQL connection URL |
| `REDIS_URL` | Yes | `redis://localhost:6379` | Redis connection URL |
| `SECRET_KEY` | Yes | — | JWT signing key (min 32 chars) |
| `ENVIRONMENT` | No | `production` | `development` / `staging` / `production` |
| `DEBUG` | No | `false` | Enable debug mode |
| `SENDGRID_API_KEY` | No | — | Required for email features |
| `AWS_ACCESS_KEY_ID` | No | — | Required for file upload features |
| `AWS_SECRET_ACCESS_KEY` | No | — | Required for file upload features |
| `S3_BUCKET` | No | — | S3 bucket for file uploads |

## API Endpoints

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/api/v1/auth/register` | Public | Create new account |
| POST | `/api/v1/auth/login` | Public | Login, get tokens |
| POST | `/api/v1/auth/refresh` | Refresh token | Get new access token |
| GET | `/api/v1/users/me` | Bearer token | Get current user |
| PATCH | `/api/v1/users/me` | Bearer token | Update current user |
| POST | `/api/v1/users/me/avatar` | Bearer token | Upload profile photo |
| GET | `/api/v1/orders` | Bearer token | List user's orders |
| POST | `/api/v1/orders` | Bearer token | Create new order |

Full documentation: http://localhost:8000/docs

## Running Tests

```bash
# Unit tests
pytest tests/unit -v

# Integration tests (requires running DB and Redis)
pytest tests/integration -v

# All tests with coverage
pytest --cov=app --cov-report=html
open htmlcov/index.html
```

## Project Structure

```
app/
├── api/             # Route handlers (thin layer — no business logic)
├── core/            # Config, security, database connections
├── models/          # SQLAlchemy ORM models
├── schemas/         # Pydantic request/response schemas
├── services/        # Business logic
├── repositories/    # Data access layer
├── worker/          # Celery tasks and configuration
└── main.py          # FastAPI app factory
```

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feat/my-feature`
3. Commit using Conventional Commits: `git commit -m "feat: add my feature"`
4. Push and open a Pull Request
5. Ensure all CI checks pass before requesting review

See [CONTRIBUTING.md](CONTRIBUTING.md) for full guidelines.
```

---

## Code Documentation Standards

### Docstrings: When to Write Them

Write docstrings for:
- Public API functions and methods
- Non-obvious implementations
- Functions with complex parameter types

Do NOT write docstrings for:
- Private helpers that are obvious from the name
- Simple CRUD functions that are self-explanatory
- Test functions (use descriptive names instead)

### Google-Style Docstrings (Recommended for FastAPI Projects)

```python
async def create_order(
    user_id: int,
    cart: Cart,
    db: AsyncSession,
) -> Order:
    """
    Create an order from a user's cart.

    Validates item availability, calculates final price with discounts,
    creates the order record, and triggers the fulfillment workflow.

    Args:
        user_id: ID of the user placing the order.
        cart:    Cart object containing line items and coupon codes.
        db:      Database session for the transaction.

    Returns:
        The created Order object with ID and status populated.

    Raises:
        ItemOutOfStockError: If any item in the cart has insufficient stock.
        InvalidCouponError: If an applied coupon code is expired or invalid.
        PaymentRequiredError: If the user has no valid payment method.
    """
    ...
```

### Inline Comments: Only for Non-Obvious Code

```python
# BAD — comment explains what the code does (should be obvious)
# Add user to list
users.append(new_user)

# GOOD — comment explains WHY (the code says what, the comment says why)
# Bcrypt limits input to 72 bytes; truncate to prevent silent truncation
password_bytes = password.encode()[:72]

# GOOD — comment explains a business rule
# We issue a 7-day refresh token even for "remember me" disabled,
# because mobile clients cannot re-authenticate silently. JWT expiry
# is the primary session boundary.
refresh_expiry = timedelta(days=7)
```

---

## Summary

| Area | Key takeaway |
|---|---|
| OpenAPI | Use `summary`, `description`, `responses`, and `response_model` on every endpoint |
| Schema examples | Add `json_schema_extra` examples so Swagger shows realistic data |
| Tags | Group endpoints logically — makes large APIs navigable |
| `operation_id` | Set explicit IDs for clean generated client code |
| SemVer | Bump PATCH for fixes, MINOR for features, MAJOR for breaking changes |
| README | Must answer: what, how to run, env vars, endpoints, how to contribute |
| Docstrings | Write for public API; skip for obvious internals |
| Inline comments | Explain WHY, not WHAT |

---

*Next: [Production Readiness Checklist](./03-production-checklist.md)*
