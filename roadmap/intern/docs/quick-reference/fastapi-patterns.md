# FastAPI Patterns — Quick Reference

> The most common FastAPI patterns you'll use every day.

---

## App Setup

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: runs once when app starts
    await database.connect()
    await redis.ping()
    yield
    # Shutdown: runs once when app stops
    await database.disconnect()
    await redis.close()

app = FastAPI(
    title="My API",
    version="1.0.0",
    description="API description",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://frontend.example.com"],  # NOT ["*"] in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

## Routes

```python
from fastapi import APIRouter, status, Path, Query, Body

router = APIRouter(prefix="/users", tags=["Users"])

# GET — list with pagination + filtering
@router.get("/", response_model=UserListResponse)
async def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    search: str | None = Query(None),
    is_active: bool | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserListResponse:
    ...

# GET — single resource
@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: UUID = Path(...),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    ...

# POST — create
@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    data: UserCreate,
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    ...

# PATCH — partial update
@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    data: UserUpdate,           # all fields optional
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    ...

# DELETE — returns 204
@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    ...
```

---

## Pydantic Schemas

```python
from pydantic import BaseModel, Field, field_validator, model_validator, EmailStr
from uuid import UUID
from datetime import datetime

# For creating — required fields, strict validation
class UserCreate(BaseModel):
    email: EmailStr
    name: str = Field(..., min_length=1, max_length=100)
    password: str = Field(..., min_length=8)

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        return v

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.lower().strip()

# For updating — all fields optional
class UserUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    is_active: bool | None = None

# For reading — what the API returns (NEVER include passwords!)
class UserResponse(BaseModel):
    model_config = {"from_attributes": True}   # allows ORM model → Pydantic

    id: UUID
    email: str
    name: str
    is_active: bool
    created_at: datetime

# Paginated list response
class UserListResponse(BaseModel):
    items: list[UserResponse]
    total: int
    skip: int
    limit: int
    has_more: bool

    @classmethod
    def from_results(cls, items: list, total: int, skip: int, limit: int):
        return cls(
            items=items,
            total=total,
            skip=skip,
            limit=limit,
            has_more=skip + limit < total,
        )

# Cross-field validation
class PasswordChange(BaseModel):
    old_password: str
    new_password: str
    confirm_password: str

    @model_validator(mode="after")
    def passwords_match(self) -> "PasswordChange":
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self
```

---

## Dependency Injection

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

# Database session — yield pattern (auto-cleanup)
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise

# Current user from JWT
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id: str | None = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = await user_repo.find_by_id(UUID(user_id), db)
    if user is None:
        raise credentials_exception
    return user

# Pagination — reusable
class PaginationParams:
    def __init__(
        self,
        skip: int = Query(0, ge=0),
        limit: int = Query(20, ge=1, le=100),
    ):
        self.skip = skip
        self.limit = limit

# Permission guard
def require_permission(permission: str):
    async def checker(
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        user_permissions = await permission_service.get_user_permissions(current_user.id, db)
        if permission not in user_permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing permission: {permission}",
            )
        return current_user
    return checker

# Usage
@router.delete("/{user_id}",
    dependencies=[Depends(require_permission("users:delete"))])
async def delete_user(user_id: UUID):
    ...
```

---

## Exception Handling

```python
from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

# Custom exception class
class AppException(Exception):
    def __init__(self, message: str, status_code: int = 400, error_code: str = "APP_ERROR"):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(message)

class NotFoundException(AppException):
    def __init__(self, resource: str, id: str):
        super().__init__(f"{resource} with id {id} not found", 404, "NOT_FOUND")

# Register global handlers
@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message, "error_code": exc.error_code},
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors(), "body": exc.body},
    )

@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error("Unhandled exception", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal error occurred"},
    )
```

---

## Middleware

```python
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
import time, uuid

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        start = time.time()

        response = await call_next(request)

        duration_ms = (time.time() - start) * 1000
        logger.info(
            "request",
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            duration_ms=round(duration_ms, 2),
            request_id=request_id,
        )
        response.headers["X-Request-ID"] = request_id
        return response

app.add_middleware(RequestLoggingMiddleware)
```

---

## Background Tasks

```python
from fastapi import BackgroundTasks

@router.post("/users", status_code=201)
async def create_user(data: UserCreate, background_tasks: BackgroundTasks):
    user = await user_service.create(data)
    # Run after response is sent
    background_tasks.add_task(send_welcome_email, user.email, user.name)
    return user
```

---

## Settings (pydantic-settings)

```python
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr
from functools import lru_cache

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # App
    APP_NAME: str = "My API"
    DEBUG: bool = False
    SECRET_KEY: SecretStr
    ALLOWED_ORIGINS: list[str] = []

    # Database
    DATABASE_URL: SecretStr

    # Redis
    REDIS_URL: str = "redis://localhost:6379"

    # JWT
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

@lru_cache
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
```

---

## HTTPException Patterns

```python
from fastapi import HTTPException, status

# 400 — bad request
raise HTTPException(status_code=400, detail="Invalid date range")

# 401 — not authenticated
raise HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Token expired",
    headers={"WWW-Authenticate": "Bearer"},
)

# 403 — authenticated but no permission
raise HTTPException(status_code=403, detail="Insufficient permissions")

# 404 — not found
raise HTTPException(status_code=404, detail=f"User {user_id} not found")

# 409 — conflict
raise HTTPException(status_code=409, detail="Email already registered")

# 422 — Pydantic raises this automatically for validation failures
# 500 — let global handler catch unhandled exceptions
```

---

## File Upload

```python
from fastapi import UploadFile, File
import magic   # pip install python-magic

ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

@router.post("/users/{user_id}/avatar")
async def upload_avatar(
    user_id: UUID,
    file: UploadFile = File(...),
):
    # Validate size
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(400, "File too large (max 5MB)")

    # Validate MIME type (don't trust the Content-Type header!)
    mime = magic.from_buffer(content[:2048], mime=True)
    if mime not in ALLOWED_MIME_TYPES:
        raise HTTPException(400, f"Invalid file type: {mime}")

    # Upload to storage
    url = await storage_service.upload(content, file.filename)
    return {"avatar_url": url}
```

---

## Including Routers in main.py

```python
from app.routers import auth, users, departments, leave

app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(users.router, prefix="/api/v1/users", tags=["Users"])
app.include_router(departments.router, prefix="/api/v1/departments", tags=["Departments"])
app.include_router(leave.router, prefix="/api/v1/leave", tags=["Leave Management"])
```

---

## Annotated Type Aliases (Clean Dependencies)

```python
from typing import Annotated
from fastapi import Depends

# Define once
DBSession = Annotated[AsyncSession, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]
AdminUser = Annotated[User, Depends(require_role("admin"))]
Pagination = Annotated[PaginationParams, Depends(PaginationParams)]

# Use cleanly in routes
@router.get("/")
async def list_users(
    db: DBSession,
    current_user: CurrentUser,
    pagination: Pagination,
) -> UserListResponse:
    ...
```
