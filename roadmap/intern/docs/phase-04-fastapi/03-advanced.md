# 🔴 Advanced — FastAPI Production Patterns

**Estimated time:** 5–6 hours  
**Prerequisites:** 01-easy.md, 02-intermediate.md  
**Goal:** Master production-grade FastAPI: application lifecycle, exception handling, advanced Pydantic, scoped dependencies, settings management, OpenAPI customization, and deployment.

---

## Table of Contents

1. [Application Lifecycle — Lifespan Events](#1-application-lifecycle--lifespan-events)
2. [Exception Handling](#2-exception-handling)
3. [Advanced Pydantic](#3-advanced-pydantic)
4. [Advanced Dependency Injection](#4-advanced-dependency-injection)
5. [Settings and Configuration](#5-settings-and-configuration)
6. [OpenAPI Customisation](#6-openapi-customisation)
7. [Performance: Async vs Sync, Caching, and Deployment](#7-performance-async-vs-sync-caching-and-deployment)
8. [Common Mistakes & Fixes](#8-common-mistakes--fixes)
9. [Quiz](#9-quiz)

---

## 1. Application Lifecycle — Lifespan Events

Lifespan events let you run code **once at startup** and **once at shutdown** — the right place for initialising and cleaning up expensive resources.

### The Old Way (Deprecated — do not use)

```python
# WRONG — deprecated in FastAPI 0.95+
@app.on_event("startup")
async def startup():
    ...

@app.on_event("shutdown")
async def shutdown():
    ...
```

### The New Way — Lifespan Context Manager

```python
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Code BEFORE 'yield' runs at startup.
    Code AFTER 'yield' runs at shutdown.
    
    This is guaranteed to run — even if the startup fails midway,
    the finally block in the yield ensures cleanup runs.
    """
    # ---- STARTUP ----
    print("Starting up...")
    
    # 1. Connect to the database
    # db_pool = await create_db_pool(settings.database_url)
    # app.state.db_pool = db_pool  # store on app.state for access in routes
    
    # 2. Connect to Redis cache
    # redis = await aioredis.create_redis_pool(settings.redis_url)
    # app.state.redis = redis
    
    # 3. Load ML models or heavy resources
    # app.state.model = load_model("model.pkl")
    
    # 4. Start background workers
    # app.state.scheduler = start_scheduler()
    
    print("Application started — ready to serve requests")
    
    yield  # Application runs here — serving requests
    
    # ---- SHUTDOWN ----
    print("Shutting down...")
    
    # 1. Close database connections
    # await db_pool.close()
    
    # 2. Close Redis
    # redis.close()
    # await redis.wait_closed()
    
    # 3. Stop schedulers
    # app.state.scheduler.shutdown()
    
    print("Shutdown complete")


app = FastAPI(
    title="Production API",
    version="1.0.0",
    lifespan=lifespan,  # pass the lifespan function
)
```

### Accessing Lifespan State in Routes

```python
from fastapi import FastAPI, Request


@app.get("/search")
async def search(q: str, request: Request) -> dict:
    """Use the Redis client initialised in lifespan."""
    # Access the redis client set during startup
    redis = request.app.state.redis
    
    # Check cache first
    cached = await redis.get(f"search:{q}")
    if cached:
        return {"source": "cache", "results": cached}
    
    # Fetch from database
    results = await fetch_from_db(q)
    
    # Cache the results
    await redis.setex(f"search:{q}", 300, results)  # 5 minute TTL
    
    return {"source": "db", "results": results}
```

---

## 2. Exception Handling

### HTTPException vs Custom Exceptions

```python
from fastapi import HTTPException

# HTTPException — for expected API errors
# Use when the error is about the HTTP layer (not found, unauthorized, etc.)
raise HTTPException(
    status_code=404,
    detail="User not found",
    headers={"X-Error-Code": "USER_NOT_FOUND"},  # optional custom headers
)

# Custom Exception — for domain-level errors
# Define your own exception classes for business rule violations
class UserNotFoundError(Exception):
    def __init__(self, user_id: int) -> None:
        self.user_id = user_id
        super().__init__(f"User {user_id} not found")


class InsufficientStockError(Exception):
    def __init__(self, product_id: int, requested: int, available: int) -> None:
        self.product_id = product_id
        self.requested = requested
        self.available = available
        super().__init__(f"Product {product_id}: requested {requested}, only {available} available")
```

### Global Exception Handlers

```python
import logging
import traceback
import uuid

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError

logger = logging.getLogger(__name__)
app = FastAPI()


# ---- Handle Pydantic validation errors (FastAPI's default 422 response)
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """
    Override FastAPI's default validation error format.
    Transforms Pydantic's verbose error into a cleaner structure.
    """
    errors = []
    for error in exc.errors():
        field_path = " → ".join(str(loc) for loc in error["loc"] if loc != "body")
        errors.append({
            "field": field_path,
            "type": error["type"],
            "message": error["msg"],
        })
    
    logger.warning("Validation error on %s %s: %s", request.method, request.url.path, errors)
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "type": "https://errors.example.com/validation-error",
            "title": "Validation Error",
            "status": 422,
            "detail": "The request body contains invalid data.",
            "errors": errors,
        },
    )


# ---- Handle our custom UserNotFoundError
@app.exception_handler(UserNotFoundError)
async def user_not_found_handler(
    request: Request,
    exc: UserNotFoundError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={
            "type": "https://errors.example.com/user-not-found",
            "title": "User Not Found",
            "status": 404,
            "detail": f"No user with ID {exc.user_id} exists.",
            "instance": str(request.url),
        },
    )


# ---- Handle InsufficientStockError
@app.exception_handler(InsufficientStockError)
async def insufficient_stock_handler(
    request: Request,
    exc: InsufficientStockError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={
            "type": "https://errors.example.com/insufficient-stock",
            "title": "Insufficient Stock",
            "status": 409,
            "detail": str(exc),
            "product_id": exc.product_id,
            "requested": exc.requested,
            "available": exc.available,
        },
    )


# ---- Catch-all for unhandled exceptions
@app.exception_handler(Exception)
async def unhandled_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """
    Catch any exception not handled above.
    NEVER expose internal details to the client.
    Log everything server-side.
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    
    logger.error(
        "Unhandled exception on %s %s (request_id=%s): %s\n%s",
        request.method,
        request.url.path,
        request_id,
        exc,
        traceback.format_exc(),
    )
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "type": "https://errors.example.com/internal-error",
            "title": "Internal Server Error",
            "status": 500,
            "detail": "An unexpected error occurred. Please try again or contact support.",
            "request_id": request_id,  # client can include this in support requests
        },
    )
```

---

## 3. Advanced Pydantic

### Discriminated Unions

When a field can be one of several different types (polymorphism):

```python
from typing import Annotated, Literal
from pydantic import BaseModel, Field


class EmailNotification(BaseModel):
    type: Literal["email"]       # discriminator field
    recipient: str
    subject: str
    body: str


class SMSNotification(BaseModel):
    type: Literal["sms"]
    phone_number: str
    message: str


class PushNotification(BaseModel):
    type: Literal["push"]
    device_token: str
    title: str
    body: str


# Discriminated union — Pydantic uses "type" field to pick the right model
NotificationType = Annotated[
    EmailNotification | SMSNotification | PushNotification,
    Field(discriminator="type"),
]


class SendNotificationRequest(BaseModel):
    notification: NotificationType
    priority: int = 1


# Usage
request = SendNotificationRequest.model_validate({
    "notification": {
        "type": "email",
        "recipient": "alice@example.com",
        "subject": "Hello",
        "body": "This is a test email"
    }
})
print(type(request.notification))  # <class 'EmailNotification'>
```

### Generic Models

Create reusable wrapper models with type parameters:

```python
from typing import Generic, TypeVar
from pydantic import BaseModel

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    """A generic paginated list response — works with any data type."""
    data: list[T]
    total: int
    skip: int
    limit: int
    has_next: bool
    has_prev: bool

    @property
    def page(self) -> int:
        return (self.skip // self.limit) + 1 if self.limit > 0 else 1


class UserResponse(BaseModel):
    id: int
    name: str
    email: str


class ProductResponse(BaseModel):
    id: int
    name: str
    price: float


# Type-safe paginated responses
@app.get("/users", response_model=PaginatedResponse[UserResponse])
async def list_users() -> PaginatedResponse[UserResponse]:
    return PaginatedResponse(
        data=[UserResponse(id=1, name="Alice", email="alice@example.com")],
        total=1,
        skip=0,
        limit=20,
        has_next=False,
        has_prev=False,
    )


@app.get("/products", response_model=PaginatedResponse[ProductResponse])
async def list_products() -> PaginatedResponse[ProductResponse]:
    return PaginatedResponse(
        data=[ProductResponse(id=1, name="Laptop", price=999.99)],
        total=1,
        skip=0,
        limit=20,
        has_next=False,
        has_prev=False,
    )
```

### Computed Fields

Fields that are calculated from other fields:

```python
from pydantic import BaseModel, computed_field


class Order(BaseModel):
    subtotal: float
    tax_rate: float = 0.08
    shipping: float = 9.99

    @computed_field
    @property
    def tax_amount(self) -> float:
        return round(self.subtotal * self.tax_rate, 2)

    @computed_field
    @property
    def total(self) -> float:
        return round(self.subtotal + self.tax_amount + self.shipping, 2)


order = Order(subtotal=100.0)
print(order.total)       # 119.99 (100 + 8 + 9.99)
print(order.tax_amount)  # 8.0
print(order.model_dump()) # includes computed_fields
```

### BeforeValidator and AfterValidator

```python
from typing import Annotated
from pydantic import BaseModel, BeforeValidator, AfterValidator


def strip_and_lower(value: str) -> str:
    """Run BEFORE Pydantic validates the type."""
    if isinstance(value, str):
        return value.strip().lower()
    return value


def must_be_non_empty(value: str) -> str:
    """Run AFTER Pydantic validates the type."""
    if not value:
        raise ValueError("Field cannot be empty")
    return value


NormalizedEmail = Annotated[
    str,
    BeforeValidator(strip_and_lower),
    AfterValidator(must_be_non_empty),
]


class UserCreate(BaseModel):
    email: NormalizedEmail


user = UserCreate(email="  ALICE@EXAMPLE.COM  ")
print(user.email)  # "alice@example.com" — stripped and lowercased
```

### RootModel — Validate Arbitrary Data Structures

```python
from pydantic import RootModel


class TagList(RootModel[list[str]]):
    """A model that wraps a plain list."""
    pass


class MetaDict(RootModel[dict[str, str]]):
    """A model that wraps a plain dict with string values."""
    pass


# Usage
tags = TagList.model_validate(["python", "fastapi", "pydantic"])
print(tags.root)  # ['python', 'fastapi', 'pydantic']

meta = MetaDict.model_validate({"env": "production", "region": "us-east-1"})
print(meta.root)  # {'env': 'production', 'region': 'us-east-1'}
```

---

## 4. Advanced Dependency Injection

### yield Dependencies for Cleanup

The `yield` pattern ensures cleanup code always runs, even if the route raises an exception:

```python
from typing import Generator
from fastapi import Depends


class DatabaseSession:
    """Simulated async database session."""
    
    def __init__(self, url: str) -> None:
        self.url = url
        self.is_open = True
        print(f"DB session opened for {url}")
    
    def close(self) -> None:
        self.is_open = False
        print("DB session closed")


async def get_db_session() -> Generator[DatabaseSession, None, None]:
    """
    yield dependency pattern:
    - Code before yield: setup (runs per request)
    - yield: the value injected into the route
    - Code after yield: cleanup (ALWAYS runs, even on exception)
    """
    session = DatabaseSession("postgresql://localhost/mydb")
    try:
        yield session          # route handler gets this value
    except Exception:
        session.rollback()     # rollback on error
        raise                  # re-raise so FastAPI's exception handlers see it
    finally:
        session.close()        # ALWAYS closes, guaranteed


@app.get("/users")
async def list_users(db: DatabaseSession = Depends(get_db_session)) -> list:
    # db is a live session here
    return []  # db.query(User).all()
    # When this function returns, the finally block in get_db_session runs
```

### OAuth2 Security Scheme

```python
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm

app = FastAPI()

# This tells FastAPI/Swagger where to get the token
# The URL is where clients POST to get a token
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    """
    Decode and validate the JWT token.
    oauth2_scheme extracts the Bearer token from the Authorization header.
    """
    # In real app: decode with python-jose or PyJWT
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    # Stub — replace with real JWT decode
    if token == "invalid":
        raise credentials_exception
    
    return {"id": 1, "name": "Alice", "role": "admin"}


@app.post("/auth/token")
async def login(form_data: OAuth2PasswordRequestForm = Depends()) -> dict:
    """
    OAuth2 password flow login endpoint.
    Swagger UI shows a "Authorize" button that POSTs here.
    """
    # In real app: verify username/password against database
    if form_data.username != "alice" or form_data.password != "secret":
        raise HTTPException(
            status_code=400,
            detail="Incorrect username or password",
        )
    
    # In real app: create and return a JWT
    return {"access_token": "fake-jwt-token", "token_type": "bearer"}


@app.get("/users/me")
async def get_me(current_user: dict = Depends(get_current_user)) -> dict:
    """Protected endpoint — requires valid Bearer token."""
    return current_user
```

### Scoped Dependencies — Request-Level Caching

FastAPI caches dependency results within a single request. The same dependency called by multiple downstream functions returns the same instance:

```python
from fastapi import Depends, FastAPI

app = FastAPI()
call_count = 0


async def get_db() -> dict:
    """This is only called ONCE per request, even if multiple dependencies use it."""
    global call_count
    call_count += 1
    print(f"get_db called (total: {call_count})")
    return {"connection": "db_conn_001"}


async def get_user_repo(db: dict = Depends(get_db)) -> dict:
    return {"db": db}


async def get_order_repo(db: dict = Depends(get_db)) -> dict:
    return {"db": db}


@app.get("/dashboard")
async def dashboard(
    user_repo: dict = Depends(get_user_repo),
    order_repo: dict = Depends(get_order_repo),
) -> dict:
    """
    get_db is injected into both repos, but called ONCE.
    Both repos share the same db connection instance.
    """
    print(f"user_repo db: {id(user_repo['db'])}")
    print(f"order_repo db: {id(order_repo['db'])}")
    # These print the same memory address — same object
    return {"status": "ok"}
```

---

## 5. Settings and Configuration

### pydantic-settings BaseSettings

Load configuration from environment variables automatically:

```bash
pip install pydantic-settings
```

```python
# app/config/settings.py

from functools import lru_cache
from typing import Literal

from pydantic import Field, PostgresDsn, RedisDsn, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    All application settings.
    
    Values are loaded in this priority order (highest first):
    1. Environment variables
    2. .env file
    3. Field defaults
    
    Environment variable names are UPPERCASE versions of field names.
    E.g., field 'database_url' is set via env var DATABASE_URL.
    """
    
    model_config = SettingsConfigDict(
        env_file=".env",              # Load from .env file
        env_file_encoding="utf-8",
        case_sensitive=False,          # DATABASE_URL and database_url both work
        extra="ignore",                # Ignore env vars not in this model
    )
    
    # ---- Application
    app_name: str = "My API"
    app_version: str = "1.0.0"
    debug: bool = False
    environment: Literal["development", "staging", "production"] = "development"
    
    # ---- Server
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 1
    
    # ---- Database
    database_url: PostgresDsn = Field(
        default=...,  # required — no default
        description="PostgreSQL connection string",
    )
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_timeout: int = 30
    
    # ---- Redis
    redis_url: RedisDsn = Field(
        default="redis://localhost:6379/0",
        description="Redis connection string",
    )
    
    # ---- Security
    secret_key: str = Field(
        default=...,  # required — must be set
        min_length=32,
        description="Secret key for JWT signing — generate with: openssl rand -hex 32",
    )
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 30
    
    # ---- CORS
    allowed_origins: list[str] = ["http://localhost:3000"]
    
    # ---- Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    
    @field_validator("secret_key")
    @classmethod
    def secret_key_must_be_strong(cls, value: str) -> str:
        if len(value) < 32:
            raise ValueError("secret_key must be at least 32 characters for security")
        return value
    
    @field_validator("database_url", mode="before")
    @classmethod
    def assemble_db_connection(cls, value: str) -> str:
        # Replace 'postgres://' with 'postgresql+asyncpg://' for SQLAlchemy async
        return value.replace("postgres://", "postgresql+asyncpg://", 1)


@lru_cache
def get_settings() -> Settings:
    """
    Cache the settings instance.
    
    @lru_cache means this is called ONCE — not once per request.
    The cached instance is returned on subsequent calls.
    
    In tests, override with: get_settings.cache_clear()
    """
    return Settings()
```

### The .env File

```bash
# .env — NEVER commit this to git!
# Add .env to your .gitignore

APP_NAME="E-commerce API"
APP_VERSION="1.0.0"
DEBUG=false
ENVIRONMENT=development

DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/mydb
REDIS_URL=redis://localhost:6379/0

# Generate with: python -c "import secrets; print(secrets.token_hex(32))"
SECRET_KEY=your-super-secret-key-at-least-32-chars-long-here

LOG_LEVEL=INFO
ALLOWED_ORIGINS=["http://localhost:3000","http://localhost:5173"]
```

```bash
# .env.example — safe to commit (no real values)
APP_NAME="My API"
ENVIRONMENT=development

DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/dbname
REDIS_URL=redis://localhost:6379/0

SECRET_KEY=change-this-to-a-random-32-char-string

LOG_LEVEL=INFO
ALLOWED_ORIGINS=["http://localhost:3000"]
```

### Using Settings in the App

```python
from fastapi import Depends, FastAPI
from app.config.settings import Settings, get_settings


def get_app() -> FastAPI:
    settings = get_settings()
    
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/docs" if not settings.environment == "production" else None,
        redoc_url="/redoc" if not settings.environment == "production" else None,
    )
    return app


app = get_app()


@app.get("/config")
async def show_config(settings: Settings = Depends(get_settings)) -> dict:
    """Show safe configuration values (never show secrets!)."""
    return {
        "app_name": settings.app_name,
        "environment": settings.environment,
        "debug": settings.debug,
        # NEVER include secret_key, database_url, etc.
    }
```

---

## 6. OpenAPI Customisation

### Adding Metadata to Endpoints

```python
from fastapi import FastAPI
from pydantic import BaseModel


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    
    model_config = {
        "json_schema_extra": {
            "examples": [{
                "id": 1,
                "name": "Alice Johnson",
                "email": "alice@example.com"
            }]
        }
    }


app = FastAPI()


@app.get(
    "/users/{user_id}",
    response_model=UserResponse,
    summary="Get user by ID",
    description="""
Retrieve a single user by their unique identifier.

## Authentication Required
Include a valid Bearer token in the Authorization header.

## Error Responses
- **404** — User not found
- **401** — Not authenticated
- **403** — Insufficient permissions
    """,
    response_description="The requested user object",
    tags=["Users"],
    operation_id="get_user_by_id",  # used in generated client SDKs
    responses={
        404: {
            "description": "User not found",
            "content": {
                "application/json": {
                    "example": {
                        "type": "https://errors.example.com/user-not-found",
                        "title": "User Not Found",
                        "status": 404,
                        "detail": "No user with ID 42 exists."
                    }
                }
            }
        }
    },
)
async def get_user(user_id: int) -> UserResponse:
    return UserResponse(id=user_id, name="Alice", email="alice@example.com")
```

### Hiding Endpoints from Docs

```python
@app.get(
    "/internal/metrics",
    include_in_schema=False,  # Not shown in /docs or /openapi.json
)
async def internal_metrics() -> dict:
    """Internal endpoint — not shown in public docs."""
    return {"requests_total": 1000}
```

### Customising the OpenAPI Doc

```python
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi


app = FastAPI()


def custom_openapi() -> dict:
    """Customise the OpenAPI schema."""
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title="E-commerce API",
        version="2.0.0",
        description="Complete API for the example e-commerce platform",
        terms_of_service="https://example.com/terms",
        contact={
            "name": "API Support",
            "url": "https://example.com/support",
            "email": "api@example.com",
        },
        license_info={
            "name": "MIT",
            "url": "https://opensource.org/licenses/MIT",
        },
        routes=app.routes,
    )
    
    # Add security scheme
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "Enter your JWT token. Obtain it from POST /auth/token",
        }
    }
    
    # Apply security globally to all endpoints
    openapi_schema["security"] = [{"BearerAuth": []}]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi
```

---

## 7. Performance: Async vs Sync, Caching, and Deployment

### Async vs Sync Route Handlers

```python
import asyncio
import time

from fastapi import FastAPI

app = FastAPI()


# ---- Async — the right choice for I/O-bound work
@app.get("/async-example")
async def async_route() -> dict:
    """
    Use async when:
    - Querying a database (with asyncpg, databases, SQLAlchemy async)
    - Making HTTP calls to other services (httpx, aiohttp)
    - Reading/writing files (aiofiles)
    - Any I/O operation that has an async variant
    
    async routes run on the event loop and can be interleaved with other requests.
    """
    await asyncio.sleep(1)  # non-blocking — other requests handled during sleep
    return {"type": "async", "time": 1}


# ---- Sync — FastAPI runs these in a thread pool automatically
@app.get("/sync-example")
def sync_route() -> dict:
    """
    Use sync when:
    - Using a sync library that has no async variant (e.g. old database drivers)
    - CPU-bound work (though better to offload to ProcessPoolExecutor)
    - Simple computation with no I/O
    
    FastAPI moves sync route handlers to a thread pool automatically.
    They do NOT block the event loop.
    """
    time.sleep(1)  # this DOES block the thread, but not the event loop
    return {"type": "sync", "time": 1}


# ---- WRONG — this WILL block the event loop
@app.get("/blocking-wrong")
async def blocking_wrong() -> dict:
    """
    DO NOT call blocking (sync) I/O inside async routes.
    time.sleep blocks the thread and therefore the event loop.
    All other requests are frozen during this sleep.
    """
    time.sleep(1)  # WRONG! blocks the event loop
    return {"type": "async+blocking", "time": 1}


# ---- RIGHT — run blocking code in executor
@app.get("/blocking-right")
async def blocking_right() -> dict:
    """Correct way to run blocking code from an async route."""
    loop = asyncio.get_event_loop()
    
    def slow_sync_work() -> str:
        time.sleep(1)  # blocks a thread, not the event loop
        return "done"
    
    result = await loop.run_in_executor(None, slow_sync_work)
    return {"result": result}
```

### Response Caching

```python
from fastapi import FastAPI, Request, Response

app = FastAPI()


@app.get("/products/{product_id}")
async def get_product(product_id: int, response: Response) -> dict:
    """Add caching headers to static or slowly-changing data."""
    
    product = {"id": product_id, "name": "Laptop", "price": 999.99}
    
    import hashlib, json
    etag = hashlib.md5(json.dumps(product, sort_keys=True).encode()).hexdigest()
    
    # 5 minute cache, public (CDN can cache), with ETag for conditional requests
    response.headers["Cache-Control"] = "public, max-age=300"
    response.headers["ETag"] = f'"{etag}"'
    
    return product


@app.get("/users/me")
async def get_me(response: Response) -> dict:
    """User-specific data — private cache only."""
    response.headers["Cache-Control"] = "private, no-cache"
    return {"id": 1, "name": "Alice"}
```

### Production Deployment: uvicorn + gunicorn

```bash
# Install gunicorn
pip install "gunicorn[gthread]"

# Production startup command
# -w: number of worker processes (rule of thumb: 2 * CPU cores + 1)
# -k: worker class — use uvicorn's for ASGI
# --bind: address to listen on
# --timeout: worker timeout in seconds
# --graceful-timeout: wait this long for workers to finish before killing
# --access-logfile: log requests to a file
# --error-logfile: log errors to a file

gunicorn app.main:app \
  -w 4 \
  -k uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --timeout 120 \
  --graceful-timeout 30 \
  --access-logfile - \
  --error-logfile - \
  --log-level info
```

For development only:
```bash
# Hot reload, single process, more verbose
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 --log-level debug
```

### Optimising the Connection Pool

```python
# app/core/database.py
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.config.settings import get_settings

settings = get_settings()

engine = create_async_engine(
    str(settings.database_url),
    pool_size=settings.db_pool_size,            # min connections in pool
    max_overflow=settings.db_max_overflow,       # additional connections above pool_size
    pool_timeout=settings.db_pool_timeout,       # seconds to wait for a connection
    pool_pre_ping=True,                          # test connections before use (detect stale)
    pool_recycle=3600,                           # recycle connections every 1 hour
    echo=settings.debug,                         # log SQL queries in debug mode
)

AsyncSessionLocal = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,  # don't expire objects after commit
)
```

---

## 8. Common Mistakes & Fixes

### Mistake 1: Using deprecated `on_event` hooks

```python
# WRONG — deprecated
@app.on_event("startup")
async def startup(): ...

# FIX — use lifespan
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # startup
    yield
    # shutdown

app = FastAPI(lifespan=lifespan)
```

### Mistake 2: Exposing docs in production

```python
# WRONG — your internal API is fully documented to attackers
app = FastAPI()  # /docs and /redoc always enabled

# FIX — disable docs in production
from app.config.settings import get_settings

settings = get_settings()

app = FastAPI(
    docs_url="/docs" if settings.environment != "production" else None,
    redoc_url="/redoc" if settings.environment != "production" else None,
    openapi_url="/openapi.json" if settings.environment != "production" else None,
)
```

### Mistake 3: Loading settings on every request

```python
# WRONG — reads .env file on every request
@app.get("/data")
async def get_data() -> dict:
    settings = Settings()  # creates a new Settings object every call!
    return {"db": settings.database_url}

# FIX — use @lru_cache
from functools import lru_cache

@lru_cache
def get_settings() -> Settings:
    return Settings()  # called ONCE, cached forever

@app.get("/data")
async def get_data(settings: Settings = Depends(get_settings)) -> dict:
    return {"db": str(settings.database_url)}
```

### Mistake 4: Not handling cleanup on exception

```python
# WRONG — if an exception occurs, the session is not closed
async def get_db():
    session = Session()
    yield session
    session.close()  # only runs if no exception!

# FIX — use try/finally
async def get_db():
    session = Session()
    try:
        yield session
    finally:
        session.close()  # ALWAYS runs
```

---

## 9. Quiz

**Question 1:** What is the purpose of code after the `yield` in a lifespan context manager? What guarantees does it provide?

**Question 2:** You have an endpoint `GET /products` that is called 1000 times per second. The database query takes 100ms. Should the handler be `async def` or `def`? What should the database driver support?

**Question 3:** A route handler raises a `UserNotFoundError`. You have registered a handler for it with `@app.exception_handler(UserNotFoundError)`. What happens to the `@app.exception_handler(Exception)` catch-all?

**Question 4:** What does `@lru_cache` on `get_settings()` do? Why is this important?

**Question 5:** What is the difference between `pool_size` and `max_overflow` in SQLAlchemy's connection pool?

**Question 6:** A developer adds a new field `internal_cost: float` to `ProductResponse`. The Pydantic model is used as the `response_model` for `GET /products`. Will this field be visible to API clients? Why?

---

**Answers:**

1. Code after `yield` is the cleanup/teardown code. It is guaranteed to run because it's in the `finally` block (implicitly, via the context manager protocol). Even if the application raises an exception during startup or if the server is killed with SIGTERM, Python ensures the `finally` cleanup code runs.

2. `async def` — the database queries are I/O-bound, so async allows the event loop to handle other requests while waiting for the DB. The database driver must support async (e.g. asyncpg for PostgreSQL, motor for MongoDB).

3. The `UserNotFoundError` handler is more specific, so it runs. The `Exception` catch-all does NOT run (Python exception handler matching is first-match, most-specific wins in FastAPI's handler lookup).

4. `@lru_cache` makes `get_settings()` return the same `Settings` instance on every call (after the first). Without it, every call would re-read the `.env` file and re-parse all environment variables — wasteful and slow. With caching, it's fast and idempotent.

5. `pool_size` is the number of permanent connections the pool maintains (e.g. 10 connections always open). `max_overflow` is additional connections allowed above the pool size when demand is high (e.g. 20 more). At peak you can have `pool_size + max_overflow` = 30 connections. Overflow connections are closed when demand drops.

6. Yes — the field will be visible to clients if it is defined in `ProductResponse`. `response_model` filters OUT fields present in the return value but NOT in the response model. It does not filter out fields IN the model. If `internal_cost` should be hidden, don't include it in `ProductResponse`.

---

**You've completed Phase 4!** Move on to Phase 5 for database integration with SQLAlchemy and async PostgreSQL.
