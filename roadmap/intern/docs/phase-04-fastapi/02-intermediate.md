# 🟡 Intermediate — FastAPI Core Features

**Estimated time:** 4–5 hours  
**Prerequisites:** 01-easy.md  
**Goal:** Master FastAPI's professional building blocks: project structure, advanced Pydantic, APIRouter, Dependency Injection, and Middleware.

---

## Table of Contents

1. [Recommended Project Structure](#1-recommended-project-structure)
2. [Pydantic Deep Dive](#2-pydantic-deep-dive)
3. [APIRouter — Splitting Routes](#3-apirouter--splitting-routes)
4. [Dependency Injection](#4-dependency-injection)
5. [Request and Response Objects](#5-request-and-response-objects)
6. [Background Tasks](#6-background-tasks)
7. [Middleware](#7-middleware)
8. [Common Mistakes & Fixes](#8-common-mistakes--fixes)
9. [Quiz](#9-quiz)

---

## 1. Recommended Project Structure

For any non-trivial FastAPI app, use this structure. It follows the separation of concerns principle and makes the codebase navigable as it grows.

```
my-api/
├── app/
│   ├── __init__.py
│   ├── main.py                 ← FastAPI app, lifespan, middleware, routers
│   ├── routers/                ← One file per resource (users, products, orders)
│   │   ├── __init__.py
│   │   ├── users.py
│   │   ├── products.py
│   │   └── orders.py
│   ├── services/               ← Business logic (no DB access, no HTTP concerns)
│   │   ├── __init__.py
│   │   ├── user_service.py
│   │   └── email_service.py
│   ├── repository/             ← Database access layer (all SQL lives here)
│   │   ├── __init__.py
│   │   └── user_repository.py
│   ├── models/                 ← SQLAlchemy/ORM database table definitions
│   │   ├── __init__.py
│   │   └── user.py
│   ├── schemas/                ← Pydantic request/response schemas
│   │   ├── __init__.py
│   │   └── user.py
│   ├── middleware/             ← Custom ASGI middleware
│   │   ├── __init__.py
│   │   └── logging.py
│   ├── dependencies/           ← Reusable FastAPI Depends() functions
│   │   ├── __init__.py
│   │   └── common.py
│   ├── config/                 ← App configuration (pydantic-settings)
│   │   ├── __init__.py
│   │   └── settings.py
│   ├── utils/                  ← Pure utility functions (no framework dependencies)
│   │   ├── __init__.py
│   │   └── security.py
│   └── core/                   ← Core infrastructure (DB connection, logging setup)
│       ├── __init__.py
│       ├── database.py
│       └── logging.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py             ← pytest fixtures
│   ├── test_users.py
│   └── test_products.py
├── migrations/                 ← Alembic database migrations
│   └── ...
├── .env                        ← Environment variables (never commit to git!)
├── .env.example                ← Example env file (safe to commit)
├── requirements.txt
└── README.md
```

### What Goes Where

| Folder | Purpose | Example content |
|--------|---------|-----------------|
| `routers/` | HTTP layer: routes, request parsing, response formation | `@router.get("/users")` |
| `services/` | Business logic: rules, orchestration, no I/O | `def calculate_discount(user, cart)` |
| `repository/` | Data access: all database queries | `def get_user_by_email(db, email)` |
| `models/` | Database table definitions | `class User(Base)` SQLAlchemy model |
| `schemas/` | API contracts: Pydantic models | `class UserCreate(BaseModel)` |
| `dependencies/` | Reusable `Depends()` providers | `def get_current_user(token)` |
| `config/` | Settings loaded from env vars | `class Settings(BaseSettings)` |
| `middleware/` | Cross-cutting concerns | Logging, timing, request ID injection |
| `utils/` | Pure functions with no side effects | `def hash_password(plain: str)` |
| `core/` | Infrastructure setup | SQLAlchemy engine, connection pool |

---

## 2. Pydantic Deep Dive

Pydantic v2 is the backbone of FastAPI's data handling. Knowing it deeply makes you a better FastAPI developer.

### BaseModel Basics

```python
from pydantic import BaseModel

class Product(BaseModel):
    id: int
    name: str
    price: float
    in_stock: bool = True
    tags: list[str] = []
    metadata: dict[str, str] = {}
```

Pydantic does automatic type coercion:
```python
product = Product(id="5", price="19.99", name="Laptop", in_stock="true")
# id: 5 (str → int)
# price: 19.99 (str → float)
# in_stock: True (str → bool)
```

### Field() — Fine-Grained Control

```python
from pydantic import BaseModel, Field

class UserCreate(BaseModel):
    name: str = Field(
        ...,                        # '...' means required (no default)
        min_length=1,
        max_length=100,
        description="Full name of the user",
        examples=["Alice Johnson"],
    )
    email: str = Field(
        ...,
        pattern=r"^[\w\.-]+@[\w\.-]+\.\w+$",
        description="User's email address",
    )
    age: int = Field(
        ...,
        ge=0,      # greater than or equal to 0
        le=150,    # less than or equal to 150
        description="User age in years",
    )
    score: float = Field(
        default=0.0,
        ge=0.0,
        le=100.0,
        description="User score (0-100)",
    )
    username: str = Field(
        ...,
        min_length=3,
        max_length=30,
        pattern=r"^[a-z0-9_]+$",   # lowercase alphanumeric and underscore only
        description="Username (alphanumeric and underscore)",
    )
```

### Nested Models

```python
from pydantic import BaseModel

class Address(BaseModel):
    street: str
    city: str
    state: str
    zip_code: str
    country: str = "US"


class ContactInfo(BaseModel):
    phone: str | None = None
    address: Address


class User(BaseModel):
    id: int
    name: str
    contact: ContactInfo     # nested model
    previous_addresses: list[Address] = []  # list of nested models
```

```python
# Instantiation
user = User(
    id=1,
    name="Alice",
    contact={
        "phone": "+1-555-1234",
        "address": {
            "street": "123 Main St",
            "city": "San Francisco",
            "state": "CA",
            "zip_code": "94102",
        }
    }
)

print(user.contact.address.city)  # San Francisco
```

### @field_validator — Field-Level Validation

```python
from pydantic import BaseModel, field_validator


class UserCreate(BaseModel):
    name: str
    email: str
    username: str
    age: int

    @field_validator("name")
    @classmethod
    def name_must_not_be_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Name cannot be blank")
        # Return the cleaned value
        return value.strip().title()  # "alice johnson" → "Alice Johnson"

    @field_validator("email")
    @classmethod
    def email_must_be_lowercase(cls, value: str) -> str:
        return value.lower()

    @field_validator("username")
    @classmethod
    def username_alphanumeric(cls, value: str) -> str:
        if not value.isalnum():
            raise ValueError("Username must contain only letters and numbers")
        return value.lower()

    @field_validator("age")
    @classmethod
    def age_is_adult(cls, value: int) -> int:
        if value < 18:
            raise ValueError("Must be 18 or older to register")
        return value
```

### @model_validator — Cross-Field Validation

```python
from pydantic import BaseModel, model_validator


class PasswordChange(BaseModel):
    new_password: str
    confirm_password: str

    @model_validator(mode="after")
    def passwords_must_match(self) -> "PasswordChange":
        if self.new_password != self.confirm_password:
            raise ValueError("new_password and confirm_password must match")
        if len(self.new_password) < 8:
            raise ValueError("Password must be at least 8 characters")
        return self


class DateRange(BaseModel):
    start_date: str
    end_date: str

    @model_validator(mode="after")
    def end_must_be_after_start(self) -> "DateRange":
        if self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self
```

### Aliases — Mapping JSON Keys to Python Names

Useful for accepting camelCase from JavaScript clients while using snake_case in Python.

```python
from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    # The JSON field is "firstName" but Python uses "first_name"
    first_name: str = Field(alias="firstName")
    last_name: str = Field(alias="lastName")
    email_address: str = Field(alias="emailAddress")


# Validation from JSON (with aliases)
user = UserCreate.model_validate({
    "firstName": "Alice",
    "lastName": "Johnson",
    "emailAddress": "alice@example.com"
})

print(user.first_name)  # Alice (Python attribute)

# FastAPI handles alias automatically in docs and request parsing
```

### model_config — ORM Mode and More

```python
from pydantic import BaseModel


class UserResponse(BaseModel):
    id: int
    name: str
    email: str

    model_config = {
        # Allow creating Pydantic models from ORM objects (SQLAlchemy)
        # user_orm = db.query(User).first()
        # UserResponse.model_validate(user_orm)  ← works with from_attributes=True
        "from_attributes": True,
        
        # Strip whitespace from all string fields
        "str_strip_whitespace": True,
        
        # JSON schema extra info
        "json_schema_extra": {
            "example": {
                "id": 1,
                "name": "Alice Johnson",
                "email": "alice@example.com"
            }
        },
    }
```

### Serialization

```python
from pydantic import BaseModel

class User(BaseModel):
    id: int
    name: str
    email: str
    password: str  # internal field


user = User(id=1, name="Alice", email="alice@example.com", password="secret")

# to dict
user.model_dump()
# {'id': 1, 'name': 'Alice', 'email': 'alice@example.com', 'password': 'secret'}

# to dict, excluding specific fields
user.model_dump(exclude={"password"})
# {'id': 1, 'name': 'Alice', 'email': 'alice@example.com'}

# to dict, only specific fields
user.model_dump(include={"id", "name"})
# {'id': 1, 'name': 'Alice'}

# to JSON string
user.model_dump_json()
# '{"id":1,"name":"Alice","email":"alice@example.com","password":"secret"}'

# from dict
User.model_validate({"id": 1, "name": "Alice", "email": "alice@example.com", "password": "x"})

# from ORM object (with from_attributes=True in model_config)
User.model_validate(orm_user_object)
```

---

## 3. APIRouter — Splitting Routes

When your app has 50+ endpoints, putting them all in `main.py` becomes unmanageable. `APIRouter` lets you split routes into separate files.

### main.py (thin — just wires things together)

```python
from fastapi import FastAPI
from app.routers import users, products, orders

app = FastAPI(title="E-commerce API", version="1.0.0")

# Include all routers
app.include_router(
    users.router,
    prefix="/api/v1/users",
    tags=["Users"],
)
app.include_router(
    products.router,
    prefix="/api/v1/products",
    tags=["Products"],
)
app.include_router(
    orders.router,
    prefix="/api/v1/orders",
    tags=["Orders"],
)


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}
```

### app/routers/users.py

```python
from fastapi import APIRouter, Depends, HTTPException, Query, status
from app.schemas.user import UserCreate, UserResponse, UserListResponse
from app.dependencies.common import get_pagination

router = APIRouter()  # No prefix here — prefix is set in main.py


@router.get("/", response_model=UserListResponse)
async def list_users(
    pagination: dict = Depends(get_pagination),
    role: str | None = Query(default=None),
) -> UserListResponse:
    """List all users with pagination."""
    # In a real app: users = await user_service.list_users(**pagination, role=role)
    return UserListResponse(data=[], total=0, **pagination)


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: int) -> UserResponse:
    """Get a single user by ID."""
    # In real app: user = await user_service.get_user(user_id)
    raise HTTPException(status_code=404, detail="User not found")


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(user_in: UserCreate) -> UserResponse:
    """Create a new user."""
    # In real app: user = await user_service.create_user(user_in)
    raise HTTPException(status_code=500, detail="Not implemented")


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: int) -> None:
    """Delete a user."""
    # In real app: await user_service.delete_user(user_id)
    pass
```

The final endpoints are:
```
GET  /api/v1/users/
GET  /api/v1/users/{user_id}
POST /api/v1/users/
DELETE /api/v1/users/{user_id}
```

### Router Dependencies

Apply a dependency to all routes in a router at once:

```python
from fastapi import APIRouter, Depends
from app.dependencies.common import require_authenticated_user

# All routes in this router require authentication
router = APIRouter(
    dependencies=[Depends(require_authenticated_user)],
)

# This endpoint automatically requires auth — no need to add Depends() to each one
@router.get("/admin/users")
async def admin_list_users() -> list:
    ...

# This one too
@router.delete("/admin/users/{user_id}")
async def admin_delete_user(user_id: int) -> None:
    ...
```

---

## 4. Dependency Injection

FastAPI's Dependency Injection (DI) system is one of its most powerful features. It eliminates repetitive code and makes testing easy.

### The Problem Without DI

```python
# WITHOUT DI — repetitive, untestable
@app.get("/users")
async def list_users(
    skip: int = 0,
    limit: int = 20,
    token: str = Header(...),  # extract from header
) -> list:
    # Validate token — same code in every endpoint
    user = jwt.decode(token, SECRET_KEY)
    if not user:
        raise HTTPException(401, "Invalid token")
    
    # Validate pagination — same code in every endpoint
    if limit > 100:
        limit = 100
    
    return db.query(User).offset(skip).limit(limit).all()
```

### The Solution With DI

```python
# Define reusable dependencies once
from fastapi import Depends, Header, HTTPException

def get_current_user(authorization: str = Header(...)) -> dict:
    """Extract and validate JWT from Authorization header."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization format")
    
    token = authorization.removeprefix("Bearer ")
    # In a real app: decode and validate the JWT
    return {"id": 1, "name": "Alice", "role": "admin"}  # decoded user data


def get_pagination(skip: int = 0, limit: int = 20) -> dict[str, int]:
    """Standard pagination parameters."""
    if limit > 100:
        limit = 100
    return {"skip": skip, "limit": limit}


# USE the dependencies — much cleaner
@app.get("/users")
async def list_users(
    pagination: dict = Depends(get_pagination),
    current_user: dict = Depends(get_current_user),
) -> list:
    # Pagination is validated, user is authenticated — no code duplication
    return []


@app.get("/orders")
async def list_orders(
    pagination: dict = Depends(get_pagination),
    current_user: dict = Depends(get_current_user),
) -> list:
    # Same dependencies, zero duplication
    return []
```

### Database Session Dependency (Pattern Preview)

This is the canonical pattern for database sessions — covered fully in Phase 6.

```python
from typing import Generator
from fastapi import Depends

# Simulated database session
class FakeDBSession:
    def __init__(self) -> None:
        self.closed = False
    
    def close(self) -> None:
        self.closed = True
    
    def query(self, model):
        return []  # stub


def get_db() -> Generator[FakeDBSession, None, None]:
    """
    Provides a database session for the duration of the request.
    Uses 'yield' to ensure the session is closed even if an exception occurs.
    """
    db = FakeDBSession()
    try:
        yield db          # FastAPI injects this into the route function
    finally:
        db.close()        # Always runs — even if the route raised an exception


@app.get("/users")
async def list_users(db: FakeDBSession = Depends(get_db)) -> list:
    # db is a fresh session for this request, closed automatically after
    return db.query("User")
```

### Chaining Dependencies

Dependencies can themselves have dependencies:

```python
from fastapi import Depends, HTTPException

def get_token(authorization: str = Header(...)) -> str:
    """Extract the raw token from the Authorization header."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Expected Bearer token")
    return authorization.removeprefix("Bearer ")


def get_current_user(token: str = Depends(get_token)) -> dict:
    """Decode the token to get the current user. Depends on get_token."""
    # Decode JWT here
    return {"id": 1, "name": "Alice", "role": "admin"}


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    """Require the current user to be an admin. Depends on get_current_user."""
    if user.get("role") != "admin":
        raise HTTPException(403, "Admin access required")
    return user


# The chain: request → get_token → get_current_user → require_admin → route
@app.delete("/users/{user_id}")
async def delete_user(
    user_id: int,
    admin: dict = Depends(require_admin),  # runs the full chain
) -> None:
    pass
```

### Class-Based Dependencies

When a dependency needs configuration:

```python
class PaginationParams:
    """Configurable pagination with max_limit enforcement."""
    
    def __init__(self, max_limit: int = 100) -> None:
        self.max_limit = max_limit
    
    def __call__(self, skip: int = 0, limit: int = 20) -> dict[str, int]:
        limit = min(limit, self.max_limit)
        return {"skip": max(0, skip), "limit": limit}


# Create instances with different configs
standard_pagination = PaginationParams(max_limit=100)
admin_pagination = PaginationParams(max_limit=1000)  # admins get bigger pages


@app.get("/products")
async def list_products(
    pagination: dict = Depends(standard_pagination),
) -> list:
    return []


@app.get("/admin/products")
async def admin_list_products(
    pagination: dict = Depends(admin_pagination),
) -> list:
    return []
```

### Overriding Dependencies in Tests

This is the killer feature of DI — you can swap out real implementations for test doubles without changing any application code:

```python
# In your test file
from fastapi.testclient import TestClient
from app.main import app
from app.dependencies.common import get_current_user

client = TestClient(app)


def mock_current_user() -> dict:
    """A fake user for tests — no token validation needed."""
    return {"id": 999, "name": "Test User", "role": "admin"}


def test_delete_user_as_admin():
    # Override the dependency just for this test
    app.dependency_overrides[get_current_user] = mock_current_user
    
    response = client.delete("/api/v1/users/1")
    assert response.status_code == 204
    
    # Clean up after the test
    app.dependency_overrides.clear()
```

---

## 5. Request and Response Objects

### The Request Object

Access raw request data:

```python
from fastapi import FastAPI, Request

app = FastAPI()


@app.get("/debug")
async def debug_request(request: Request) -> dict:
    return {
        "method": request.method,
        "url": str(request.url),
        "path": request.url.path,
        "query_string": request.url.query,
        "headers": dict(request.headers),
        "client_ip": request.client.host if request.client else None,
        "path_params": request.path_params,
        "query_params": dict(request.query_params),
    }


@app.post("/raw-body")
async def read_raw_body(request: Request) -> dict:
    """Read the raw request body — useful for webhook signature verification."""
    body: bytes = await request.body()
    return {"body_bytes": len(body), "body": body.decode("utf-8")}


@app.get("/cookies")
async def read_cookies(request: Request) -> dict:
    """Read request cookies."""
    return {
        "cookies": dict(request.cookies),
        "session": request.cookies.get("session"),
    }
```

### The Response Object

Customise the response:

```python
from fastapi import FastAPI, Response
from fastapi.responses import JSONResponse, StreamingResponse, FileResponse

app = FastAPI()


@app.get("/users/{user_id}")
async def get_user(user_id: int, response: Response) -> dict:
    """Set custom headers and cookies on the response."""
    
    # Set a custom header
    response.headers["X-User-ID"] = str(user_id)
    response.headers["X-Cache"] = "MISS"
    
    # Set a cookie
    response.set_cookie(
        key="last_viewed",
        value=str(user_id),
        max_age=3600,      # 1 hour
        httponly=True,     # not accessible via JavaScript
        secure=True,       # HTTPS only
        samesite="lax",    # CSRF protection
    )
    
    return {"id": user_id, "name": "Alice"}


@app.get("/export/csv")
async def export_csv() -> Response:
    """Return a CSV file download."""
    csv_content = "id,name,email\n1,Alice,alice@example.com\n2,Bob,bob@example.com"
    
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=users.csv",
        },
    )


@app.get("/stream")
async def stream_data() -> StreamingResponse:
    """Stream a large response without buffering it all in memory."""
    
    async def generate():
        for i in range(1000):
            yield f"data: event {i}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
    )
```

---

## 6. Background Tasks

Run tasks after the response is sent (non-blocking):

```python
from fastapi import FastAPI, BackgroundTasks
from pydantic import BaseModel, EmailStr

app = FastAPI()


def send_welcome_email(email: str, name: str) -> None:
    """
    This runs AFTER the response is sent to the client.
    The client gets an immediate 201, and the email goes out in the background.
    
    In production, use a proper task queue (Celery, ARQ) for reliability.
    Background tasks are in-process — if the server crashes, the task is lost.
    """
    print(f"Sending welcome email to {email}...")
    # import smtplib; smtplib.SMTP(...)... 
    print(f"Welcome email sent to {name} at {email}")


def log_user_creation(user_id: int, user_name: str) -> None:
    """Log to an analytics service after registration."""
    print(f"Analytics: user {user_id} ({user_name}) registered")


class UserCreate(BaseModel):
    name: str
    email: EmailStr


@app.post("/users", status_code=201)
async def create_user(
    user_in: UserCreate,
    background_tasks: BackgroundTasks,
) -> dict:
    # Create the user in DB (synchronous part)
    new_user = {"id": 1, "name": user_in.name, "email": user_in.email}
    
    # Schedule background tasks — these run AFTER the response is sent
    background_tasks.add_task(send_welcome_email, user_in.email, user_in.name)
    background_tasks.add_task(log_user_creation, new_user["id"], user_in.name)
    
    # This response is returned immediately — client doesn't wait for email
    return new_user
```

---

## 7. Middleware

Middleware runs before and/or after every request. It is the right place for cross-cutting concerns: logging, timing, request IDs, security headers.

### Custom Middleware — Execution Time Header

```python
import time
import uuid
from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

app = FastAPI()


class TimingMiddleware(BaseHTTPMiddleware):
    """Add X-Process-Time header to every response."""
    
    async def dispatch(self, request: Request, call_next) -> Response:
        start_time = time.perf_counter()
        
        response = await call_next(request)
        
        process_time_ms = (time.perf_counter() - start_time) * 1000
        response.headers["X-Process-Time"] = f"{process_time_ms:.2f}ms"
        
        return response


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Attach a unique request ID to every request and response."""
    
    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        
        # Make request ID available to route handlers via request.state
        request.state.request_id = request_id
        
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        
        return response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log every request and its outcome."""
    
    async def dispatch(self, request: Request, call_next) -> Response:
        start_time = time.perf_counter()
        
        # Log the incoming request
        print(
            f"→ {request.method} {request.url.path}"
            f" from {request.client.host if request.client else 'unknown'}"
        )
        
        try:
            response = await call_next(request)
        except Exception as exc:
            # Log unhandled exceptions (they will be caught by global exception handler)
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            print(f"✗ {request.method} {request.url.path} → ERROR in {elapsed_ms:.0f}ms: {exc}")
            raise
        
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        print(
            f"← {request.method} {request.url.path}"
            f" → {response.status_code} in {elapsed_ms:.0f}ms"
        )
        
        return response


# Register middleware — ORDER MATTERS: first added = outermost (runs first on request, last on response)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(RequestIDMiddleware)
app.add_middleware(TimingMiddleware)
```

### CORS Middleware

CORS (Cross-Origin Resource Sharing) is required when your API is called from a browser on a different domain.

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# CORS configuration — adjust based on your frontend's origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",           # React dev server
        "http://localhost:5173",           # Vite dev server
        "https://app.yourdomain.com",      # Production frontend
    ],
    allow_credentials=True,               # Allow cookies and Authorization headers
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],                  # Allow all headers
    expose_headers=["X-Request-ID", "X-Process-Time"],  # Browser can read these
    max_age=600,                          # Cache preflight for 10 minutes
)

# WARNING: NEVER use allow_origins=["*"] with allow_credentials=True
# That is a security vulnerability — browsers will reject it anyway
```

---

## 8. Common Mistakes & Fixes

### Mistake 1: Bloated main.py

```python
# WRONG — 500 lines in main.py mixing everything
@app.get("/users/{id}")
async def get_user(id: int, db=Depends(get_db), token=Header(...)):
    if not token: raise HTTPException(401)
    user = db.query(User).filter(User.id == id).first()
    if not user: raise HTTPException(404)
    return user

@app.get("/products/{id}")
async def get_product(id: int, db=Depends(get_db), token=Header(...)):
    ...  # 400 more lines like this

# FIX — use APIRouter to split into files
# users.py, products.py, orders.py each have their own router
```

### Mistake 2: Returning ORM Objects Directly

```python
# WRONG — SQLAlchemy objects are not JSON serializable
@app.get("/users/{id}")
async def get_user(id: int, db=Depends(get_db)):
    return db.query(User).filter(User.id == id).first()  # TypeError!

# FIX — use response_model with from_attributes=True
@app.get("/users/{id}", response_model=UserResponse)
async def get_user(id: int, db=Depends(get_db)):
    return db.query(User).filter(User.id == id).first()  # Pydantic serializes it
```

### Mistake 3: Not Using `exclude_unset` in PATCH

```python
# WRONG — a PATCH that sends {"title": "New"} also sets description=None, active=None
@app.patch("/todos/{id}")
async def update_todo(id: int, todo_in: TodoUpdate):
    updates = todo_in.model_dump()  # includes ALL fields with None for unset ones
    todos_db[id].update(updates)   # overwrites unset fields with None!

# FIX — only apply fields the client explicitly sent
@app.patch("/todos/{id}")
async def update_todo(id: int, todo_in: TodoUpdate):
    updates = todo_in.model_dump(exclude_unset=True)  # only fields in the request
    todos_db[id].update(updates)  # leaves unset fields untouched
```

### Mistake 4: Incorrect CORS Configuration

```python
# WRONG — security hole
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True)
# This is rejected by browsers AND allows any site to make credentialed requests

# FIX — explicit origins, no wildcard with credentials
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://app.example.com"],
    allow_credentials=True,
)
```

---

## 9. Quiz

**Question 1:** Your app has 3 resources: users, products, orders — each with 5 CRUD endpoints. Where should these endpoint definitions live?

**Question 2:** What is the difference between `model_dump()` and `model_dump(exclude_unset=True)`? Why does the PATCH handler need the second form?

**Question 3:** How do you apply a dependency (like authentication) to ALL routes in a router without adding `Depends()` to each individual endpoint?

**Question 4:** What is the execution order of middleware? If you add `A`, then `B`, then `C`, in what order do they run on an incoming request?

**Question 5:** Name two advantages of Dependency Injection over regular helper functions.

**Question 6:** A route handler needs to know the request ID set by middleware. How does middleware pass data to a route handler?

---

**Answers:**

1. Each resource gets its own file in `app/routers/`: `users.py`, `products.py`, `orders.py`, each with an `APIRouter`. `main.py` only imports and includes these routers.

2. `model_dump()` returns all fields including those not set by the client (using their defaults, e.g. `None`). `model_dump(exclude_unset=True)` returns only the fields actually present in the request body. PATCH needs the second form so it doesn't overwrite unchanged fields with `None`.

3. Pass `dependencies=[Depends(require_authentication)]` to the `APIRouter()` constructor.

4. First added = outermost. Request flows C → B → A → route handler → A → B → C (response). The last-added middleware wraps everything else.

5. (Any two of): Eliminates code duplication; makes testing easy (swap with mocks via `dependency_overrides`); dependencies are independently testable; FastAPI shows them in OpenAPI docs; they can have their own dependencies (chaining).

6. Via `request.state`. Middleware sets `request.state.request_id = request_id`. Route handler receives `request: Request` and reads `request.state.request_id`.

---

**Next:** [03-advanced.md](./03-advanced.md) — Production patterns: lifespan events, exception handlers, settings, performance.
