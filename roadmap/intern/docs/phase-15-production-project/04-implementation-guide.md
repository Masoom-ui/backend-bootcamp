# Step 4 — Implementation Guide

> This guide walks you through every sprint of the build. It assumes you've completed setup from Step 1. Follow in order — each sprint builds on the previous one.

---

## Sprint 1 (Week 1): Foundation

**Goal:** A running FastAPI app connected to PostgreSQL and Redis, with all models defined.

---

### 1.1 — Database Base & TimestampMixin

Create `app/models/base.py`. This becomes the parent of every model:

```python
# app/models/base.py
import uuid
from datetime import datetime
from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """All SQLAlchemy models inherit from this."""
    pass


class TimestampMixin:
    """Adds created_at and updated_at to any model."""
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class SoftDeleteMixin:
    """Adds deleted_at for soft-delete pattern."""
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None
```

**Why `Mapped[datetime | None]` instead of `Optional[datetime]`?**
SQLAlchemy 2.0 uses `Mapped` for fully typed column definitions. The `|` union syntax requires Python 3.10+. This is the modern, preferred way.

---

### 1.2 — Async Database Engine

```python
# app/core/database.py
from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from app.core.config import get_settings

settings = get_settings()

# Create engine once — connection pool is shared across all requests
engine = create_async_engine(
    settings.database_url,
    pool_size=settings.database_pool_size,
    max_overflow=settings.database_max_overflow,
    pool_pre_ping=True,   # Verify connections before using them (handles DB restarts)
    echo=settings.debug,  # Log SQL in development
)

# Session factory — not a session instance. Call it to get a session.
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Don't expire objects after commit — avoid N+1 in async
    autocommit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that provides a database session per request."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
```

**Why `expire_on_commit=False`?**
In synchronous SQLAlchemy, when you commit a session, all loaded objects are "expired" — accessing their attributes triggers another DB query to refresh them. In async code, this is dangerous because it can trigger lazy loads in unexpected places. Setting this to `False` means objects retain their values after commit.

---

### 1.3 — Settings Configuration

Use `pydantic-settings` to load from environment variables with validation:

```python
# app/core/config.py — see code-refs for full implementation
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    app_env: str = "development"
    # ... (see code-refs/phase-15-production-project/hrms/app/core/config.py)

@lru_cache
def get_settings() -> Settings:
    """Cached settings — loaded once per process."""
    return Settings()
```

**Why `@lru_cache`?**
`Settings()` reads environment variables and parses them. Calling it on every request is wasteful. `lru_cache` ensures it's instantiated once. In tests, you can clear the cache with `get_settings.cache_clear()`.

---

### 1.4 — FastAPI App Factory

```python
# app/main.py — see code-refs for full implementation
# Key structure:
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await startup_db()
    await startup_redis()
    yield
    # Shutdown
    await shutdown_db()
    await shutdown_redis()

app = FastAPI(lifespan=lifespan)
```

**Why `lifespan` instead of `@app.on_event("startup")`?**
`lifespan` is the modern way (FastAPI 0.93+). `@app.on_event` is deprecated. The `lifespan` context manager clearly shows startup and shutdown logic together.

---

### 1.5 — Health Check Endpoint

Create this first. It's your proof that the system is working:

```python
# app/routers/health.py
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.database import get_db
from app.core.redis import get_redis

router = APIRouter(tags=["health"])

@router.get("/health")
async def liveness():
    return {"status": "alive", "version": "1.0.0"}

@router.get("/health/ready")
async def readiness(
    db: AsyncSession = Depends(get_db),
    redis = Depends(get_redis),
):
    # Test DB
    await db.execute(text("SELECT 1"))
    # Test Redis
    await redis.ping()
    return {"status": "ready", "database": "connected", "redis": "connected"}
```

**Sprint 1 Checkpoint:** `GET /health/ready` → `{"status": "ready", ...}`

---

## Sprint 2 (Week 2): Authentication

**Goal:** Full auth flow — register, verify email, login, refresh, logout, forgot/reset password.

---

### 2.1 — Password Hashing

```python
# app/core/security.py
from passlib.context import CryptContext
import secrets
import hashlib

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against a stored hash."""
    return pwd_context.verify(plain_password, hashed_password)


def generate_secure_token() -> str:
    """Generate a cryptographically secure URL-safe token."""
    # 32 bytes = 256 bits of entropy — unguessable
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """SHA-256 hash of a token for safe storage."""
    return hashlib.sha256(token.encode()).hexdigest()
```

**Why bcrypt?**
bcrypt is intentionally slow (configurable cost factor). This makes brute-force attacks expensive. MD5 and SHA-256 are NOT appropriate for passwords — they're too fast.

---

### 2.2 — JWT Utilities

```python
# app/core/security.py (continued)
from datetime import datetime, timedelta, timezone
from jose import JWTError, jwt
from app.core.config import get_settings

settings = get_settings()


def create_access_token(user_id: str, extra_claims: dict | None = None) -> str:
    """
    Create a short-lived JWT access token.
    
    The token embeds the user_id and expiry. It is stateless — the server
    doesn't need to look it up in the DB to verify it.
    """
    now = datetime.now(timezone.utc)
    claims = {
        "sub": user_id,                       # Subject (user ID)
        "iat": now,                            # Issued at
        "exp": now + timedelta(minutes=settings.jwt_access_token_expire_minutes),
        "type": "access",
        **(extra_claims or {}),
    }
    return jwt.encode(claims, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    """
    Decode and validate a JWT. Raises JWTError on failure.
    
    The JWT library automatically validates:
    - Signature (tamper detection)
    - Expiry (exp claim)
    - Not before (nbf claim, if present)
    """
    return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
```

---

### 2.3 — Authentication Dependency

The most important FastAPI dependency in the system:

```python
# app/core/dependencies.py
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.user import User
from app.repositories.user import UserRepository

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Dependency: resolve Bearer token to a User instance.
    
    Used as: user: User = Depends(get_current_user)
    Any route with this dependency requires authentication.
    """
    token = credentials.credentials
    try:
        payload = decode_access_token(token)
        user_id: str | None = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )

    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    return user


async def get_verified_user(user: User = Depends(get_current_user)) -> User:
    """Dependency: requires authenticated + verified user."""
    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email verification required",
        )
    return user
```

---

### 2.4 — Auth Service

The service contains business logic. It should never touch FastAPI (no `Request`, `Response`, `Depends`):

```python
# Key patterns in app/services/auth_service.py (see code-refs for full file)

class AuthService:
    def __init__(self, db: AsyncSession, redis: Redis):
        self.db = db
        self.redis = redis
        self.user_repo = UserRepository(db)
        self.token_repo = TokenRepository(db)

    async def register(self, request: RegisterRequest) -> UserResponse:
        # 1. Check email uniqueness
        # 2. Hash password
        # 3. Create user
        # 4. Generate verification token
        # 5. Send verification email (via Celery)
        # 6. Return user response
        ...

    async def login(self, request: LoginRequest, ip_address: str) -> TokenResponse:
        # 1. Find user by email
        # 2. Check account lock
        # 3. Verify password
        # 4. On failure: increment failed_attempts, possibly lock account
        # 5. On success: reset failed_attempts, create tokens
        # 6. Store refresh token hash in DB
        # 7. Return tokens
        ...
```

**Sprint 2 Checkpoint:** Register → verify email → login → refresh → logout all work via curl/Postman

---

## Sprint 3 (Week 3): RBAC & Users

**Goal:** Role/permission system + user management APIs.

---

### 3.1 — RBAC Dependency Factory

The permission checking dependency is a **factory** (a function that returns a dependency):

```python
# app/core/dependencies.py (continued)
from typing import Callable
from app.services.rbac_service import RBACService


def require_permission(resource: str, action: str) -> Callable:
    """
    Dependency factory: creates a dependency that checks for a specific permission.
    
    Usage:
        @router.get("/users")
        async def list_users(
            _: None = Depends(require_permission("users", "read")),
            user: User = Depends(get_verified_user),
        ):
            ...
    
    Why a factory? Because FastAPI dependencies are resolved by identity. If we
    returned a single function, we couldn't pass different resource/action pairs.
    """
    async def check_permission(
        user: User = Depends(get_verified_user),
        db: AsyncSession = Depends(get_db),
        redis: Redis = Depends(get_redis),
    ) -> None:
        rbac_service = RBACService(db, redis)
        has_permission = await rbac_service.check_permission(user.id, resource, action)
        if not has_permission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: {resource}:{action}",
            )

    return check_permission
```

Usage in a router:
```python
@router.get("", response_model=PaginatedResponse[UserResponse])
async def list_users(
    params: UserFilterParams = Depends(),
    _: None = Depends(require_permission("users", "read")),
    current_user: User = Depends(get_verified_user),
    db: AsyncSession = Depends(get_db),
):
    ...
```

---

### 3.2 — RBAC Caching Strategy

Checking permissions on every request means a DB query on every request. Cache it:

```python
# app/services/rbac_service.py
class RBACService:
    CACHE_TTL = 300  # 5 minutes

    async def get_user_permissions(self, user_id: str) -> set[str]:
        """
        Get all permissions for a user as a set of "resource:action" strings.
        Results are cached in Redis.
        """
        cache_key = f"permissions:{user_id}"
        
        # Try cache first
        cached = await self.redis.get(cache_key)
        if cached:
            return set(json.loads(cached))
        
        # Load from DB
        permissions = await self.rbac_repo.get_user_permissions(user_id)
        permission_set = {f"{p.resource}:{p.action}" for p in permissions}
        
        # Cache for 5 minutes
        await self.redis.setex(cache_key, self.CACHE_TTL, json.dumps(list(permission_set)))
        
        return permission_set

    async def invalidate_user_permissions(self, user_id: str) -> None:
        """Call this when a user's roles change."""
        await self.redis.delete(f"permissions:{user_id}")
```

---

### 3.3 — Database Seeding

Create `app/scripts/seed.py` to populate initial data:

```python
# app/scripts/seed.py
"""
Seed script: creates system roles, permissions, and a Super Admin user.
Run once: python -m app.scripts.seed
"""
import asyncio
from app.core.database import AsyncSessionLocal
from app.models.rbac import Role, Permission, RolePermission

SYSTEM_ROLES = [
    {"name": "super_admin", "description": "Full system access"},
    {"name": "admin", "description": "Administrative access"},
    {"name": "manager", "description": "Department management"},
    {"name": "employee", "description": "Standard employee access"},
]

PERMISSIONS = [
    ("users", "create"), ("users", "read"), ("users", "update"), ("users", "delete"),
    ("departments", "create"), ("departments", "read"), ("departments", "update"),
    ("leave_requests", "create"), ("leave_requests", "read"), ("leave_requests", "approve"),
    ("attendance", "read"), ("attendance", "read_all"),
    ("projects", "create"), ("projects", "read"), ("projects", "update"),
    ("roles", "assign"), ("roles", "revoke"),
    ("reports", "generate"),
    ("system", "admin"),
]

# Role → Permissions mapping
ROLE_PERMISSIONS = {
    "super_admin": "all",
    "admin": [
        "users:*", "departments:*", "leave_requests:*",
        "attendance:read_all", "projects:*", "roles:assign", "roles:revoke",
    ],
    "manager": [
        "users:read", "departments:read",
        "leave_requests:read", "leave_requests:approve",
        "attendance:read_all", "projects:read", "projects:update",
    ],
    "employee": [
        "users:read", "departments:read",
        "leave_requests:create", "leave_requests:read",
        "attendance:read", "projects:read",
    ],
}
```

**Sprint 3 Checkpoint:** Create a Manager, assign department role, verify they can approve leave but cannot delete users.

---

## Sprint 4 (Week 4): Core HR Features

**Goal:** Leave management + attendance tracking — the heart of the HRMS.

---

### 4.1 — Leave Request Validation

The service must enforce business rules before touching the database:

```python
# app/services/leave_service.py
class LeaveService:
    async def create_request(
        self,
        user_id: str,
        request: CreateLeaveRequest,
    ) -> LeaveRequestResponse:
        
        # 1. Validate dates
        if request.start_date < date.today() + timedelta(days=1):
            raise ValidationError("Leave must start at least 1 day in advance")
        
        if request.end_date < request.start_date:
            raise ValidationError("End date must be after start date")
        
        # 2. Calculate working days (exclude weekends)
        total_days = self._calculate_working_days(request.start_date, request.end_date)
        
        # 3. Check balance
        balance = await self.leave_repo.get_balance(
            user_id, request.leave_type_id, request.start_date.year
        )
        available = balance.total_days - balance.used_days - balance.pending_days
        if total_days > available:
            raise InsufficientBalanceError(f"Requested {total_days} days, but only {available} available")
        
        # 4. Check overlaps
        overlapping = await self.leave_repo.get_overlapping(
            user_id, request.start_date, request.end_date
        )
        if overlapping:
            raise OverlapError("You have an existing request for these dates")
        
        # 5. Create request + update pending_days atomically
        async with self.db.begin():
            leave_req = await self.leave_repo.create(user_id, request, total_days)
            await self.leave_repo.increment_pending(
                user_id, request.leave_type_id, request.start_date.year, total_days
            )
        
        # 6. Notify manager (non-blocking)
        await self.notification_service.notify_manager_new_leave(leave_req)
        
        return LeaveRequestResponse.model_validate(leave_req)
```

**Why `async with self.db.begin()`?**
The request creation and balance update must be atomic. If the request is created but the balance update fails (or vice versa), you'd have inconsistent data. A transaction ensures both happen or neither happens.

---

### 4.2 — Working Days Calculator

```python
def _calculate_working_days(self, start: date, end: date) -> float:
    """
    Calculate working days between two dates, excluding weekends.
    Does not account for holidays (that's a stretch goal).
    """
    total = 0.0
    current = start
    while current <= end:
        if current.weekday() < 5:  # 0=Monday, 4=Friday
            total += 1.0
        current += timedelta(days=1)
    return total
```

---

### 4.3 — Attendance Check-in/out

```python
# app/services/attendance_service.py
class AttendanceService:
    async def check_in(self, user_id: str, ip_address: str) -> AttendanceRecord:
        today = date.today()
        
        # Check for existing record today
        existing = await self.attendance_repo.get_for_date(user_id, today)
        if existing and existing.check_in:
            raise AlreadyCheckedInError("Already checked in today")
        
        if existing is None:
            record = await self.attendance_repo.create(user_id, today)
        else:
            record = existing
        
        return await self.attendance_repo.set_check_in(record.id, datetime.now(timezone.utc))
    
    async def check_out(self, user_id: str) -> AttendanceRecord:
        today = date.today()
        record = await self.attendance_repo.get_for_date(user_id, today)
        
        if not record or not record.check_in:
            raise NotCheckedInError("No check-in found for today")
        
        if record.check_out:
            raise AlreadyCheckedOutError("Already checked out today")
        
        check_out_time = datetime.now(timezone.utc)
        work_hours = (check_out_time - record.check_in).total_seconds() / 3600
        
        return await self.attendance_repo.set_check_out(
            record.id, check_out_time, round(work_hours, 2)
        )
```

---

## Sprint 5 (Week 5): Advanced Features

### 5.1 — Celery Email Notifications

```python
# app/tasks/email.py
from app.tasks.celery_app import celery_app


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,    # Wait 60s between retries
    autoretry_for=(Exception,),
)
def send_leave_approval_email(
    self,
    user_email: str,
    user_name: str,
    leave_type: str,
    start_date: str,
    end_date: str,
) -> None:
    """
    Celery task: send email notification when leave is approved.
    
    This runs in a separate worker process, not in the API process.
    This means even if email sending is slow, the API response is fast.
    """
    try:
        email_client.send(
            to=user_email,
            subject=f"Leave Approved: {leave_type}",
            template="leave_approved",
            context={"name": user_name, "leave_type": leave_type, ...},
        )
    except Exception as exc:
        # Celery will retry up to max_retries times
        raise self.retry(exc=exc)
```

Trigger from the service layer:
```python
# In leave_service.py after approval
send_leave_approval_email.delay(
    user_email=user.email,
    user_name=user.first_name,
    leave_type=leave_type.name,
    start_date=str(leave_request.start_date),
    end_date=str(leave_request.end_date),
)
```

**Why `.delay()` instead of calling the function directly?**
`.delay()` puts the task on the Redis queue and returns immediately. The Celery worker picks it up asynchronously. This decouples email sending from the HTTP request — if the email server is slow, the API is not.

---

### 5.2 — WebSocket Notifications

```python
# app/routers/notifications.py
from fastapi import WebSocket, WebSocketDisconnect
from app.core.security import decode_access_token

class ConnectionManager:
    def __init__(self):
        # user_id → list of WebSocket connections (multiple tabs)
        self.active_connections: dict[str, list[WebSocket]] = {}
    
    async def connect(self, user_id: str, ws: WebSocket) -> None:
        await ws.accept()
        self.active_connections.setdefault(user_id, []).append(ws)
    
    def disconnect(self, user_id: str, ws: WebSocket) -> None:
        connections = self.active_connections.get(user_id, [])
        connections.remove(ws)
    
    async def send_to_user(self, user_id: str, message: dict) -> None:
        for ws in self.active_connections.get(user_id, []):
            await ws.send_json(message)


manager = ConnectionManager()

@router.websocket("/ws/notifications")
async def notification_ws(
    websocket: WebSocket,
    token: str,              # Passed as query param: /ws/notifications?token=...
    db: AsyncSession = Depends(get_db),
):
    # Auth
    try:
        payload = decode_access_token(token)
        user_id = payload["sub"]
    except Exception:
        await websocket.close(code=4001)
        return
    
    await manager.connect(user_id, websocket)
    try:
        while True:
            # Keep connection alive; send pings
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(user_id, websocket)
```

---

## Sprint 6 (Week 6): Production Hardening

### 6.1 — Rate Limiting

```python
# app/middleware/rate_limit.py
from fastapi import Request, Response
from redis.asyncio import Redis
import time


async def rate_limit_middleware(request: Request, call_next):
    """
    Sliding window rate limiter using Redis.
    
    Limits:
    - Auth endpoints: 10 req/15 min per IP
    - Other endpoints: 100 req/min per user
    """
    if request.url.path.startswith("/api/v1/auth/"):
        key = f"rate_limit:auth:{request.client.host}"
        limit, window = 10, 900  # 10 requests per 15 minutes
    else:
        key = f"rate_limit:api:{request.client.host}"
        limit, window = 100, 60
    
    redis: Redis = request.app.state.redis
    now = time.time()
    
    # Remove old requests outside the window
    await redis.zremrangebyscore(key, 0, now - window)
    
    # Count requests in window
    count = await redis.zcard(key)
    
    if count >= limit:
        return Response(
            content='{"detail": "Rate limit exceeded", "code": "RATE_LIMIT_EXCEEDED"}',
            status_code=429,
            headers={"Retry-After": str(window)},
        )
    
    # Add current request
    await redis.zadd(key, {str(now): now})
    await redis.expire(key, window)
    
    response = await call_next(request)
    response.headers["X-RateLimit-Limit"] = str(limit)
    response.headers["X-RateLimit-Remaining"] = str(limit - count - 1)
    return response
```

### 6.2 — Structured Logging

```python
# app/core/logging.py
import structlog
import logging

def configure_logging(log_level: str = "INFO") -> None:
    """
    Configure structlog to output JSON logs.
    
    In development: pretty colored output.
    In production: JSON lines for log aggregation (Loki, Datadog, etc.)
    """
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.dev.set_exc_info,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.dev.ConsoleRenderer()   # Use JSONRenderer() in production
        ],
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )
    logging.basicConfig(level=getattr(logging, log_level))


# Usage in a service:
import structlog
logger = structlog.get_logger(__name__)

async def login(self, request: LoginRequest) -> TokenResponse:
    logger.info("login_attempt", email=request.email)
    # ...
    logger.warning("login_failed", email=request.email, reason="invalid_password")
```

---

### 6.3 — Audit Logging Middleware

```python
# app/middleware/audit.py
AUDITED_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

async def audit_middleware(request: Request, call_next):
    """Log all write operations to audit_logs table."""
    if request.method not in AUDITED_METHODS:
        return await call_next(request)
    
    # Get user from token (if present)
    user_id = None
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        try:
            token = auth_header.split(" ")[1]
            payload = decode_access_token(token)
            user_id = payload.get("sub")
        except Exception:
            pass
    
    response = await call_next(request)
    
    # Log to audit_logs asynchronously (don't block the response)
    if response.status_code < 400:
        asyncio.create_task(
            write_audit_log(
                user_id=user_id,
                method=request.method,
                path=request.url.path,
                ip_address=request.client.host,
                status_code=response.status_code,
            )
        )
    
    return response
```

---

## Sprint 7 (Week 7): Testing & Deployment

### 7.1 — Test Setup

See [Step 5 — Testing Strategy](./05-testing-strategy.md) for the full test plan.

### 7.2 — Docker Multi-Stage Build

See [Step 6 — Deployment Guide](./06-deployment-guide.md) for Dockerfile and CI/CD.

---

## Common Pitfalls to Avoid

| Pitfall | Correct Approach |
|---------|-----------------|
| Calling `session.execute()` without `await` | Always `await` async DB calls |
| Loading relationships with `user.roles` after session closes | Use `selectinload()` in the query |
| Storing plain text tokens in DB | Always store `hash_token(token)` |
| Checking permissions with string comparison | Use the RBAC service, not `if user.role == "admin"` |
| Catching `Exception` and swallowing it | Log and re-raise, or convert to HTTP exception |
| Mutating request body Pydantic model | Pydantic v2 models are immutable; create a new dict |
| Running Celery tasks synchronously in tests | Use `CELERY_TASK_ALWAYS_EAGER=True` in test config |
