# Step 5 — Testing Strategy

> **Phase connection:** This entire document draws from Phase 6 (pytest), Phase 7 (async testing), and Phase 14 (testing patterns). Good tests are not optional on production projects — they're what make you confident to deploy on Fridays.

---

## Testing Philosophy

**What to test:**
- Business logic (services) — always
- API contract (endpoints) — always
- Database queries with real data — integration tests
- Happy paths AND error paths — both

**What NOT to test:**
- Framework internals (don't test that FastAPI routing works)
- ORM mapping (SQLAlchemy handles this)
- Pure configuration values

**The 70/20/10 split:**
- 70% unit tests (fast, isolated, mock dependencies)
- 20% integration tests (real DB, real Redis, test full flows)
- 10% end-to-end tests (optional for this project)

---

## Test Configuration

### `pyproject.toml` (test section)

```toml
[tool.pytest.ini_options]
asyncio_mode = "auto"        # All async tests run automatically
testpaths = ["tests"]
addopts = [
    "--cov=app",
    "--cov-report=term-missing",
    "--cov-report=html:htmlcov",
    "--cov-fail-under=80",
    "-v",
]
env = [
    "APP_ENV=testing",
    "POSTGRES_DB=hrms_test",
    "DEBUG=false",
    "CELERY_TASK_ALWAYS_EAGER=true",   # Run Celery tasks synchronously in tests
]

[tool.coverage.report]
exclude_lines = [
    "pragma: no cover",
    "if TYPE_CHECKING:",
    "raise NotImplementedError",
    "@overload",
    "if __name__ == .__main__.:",
]
```

---

## Conftest.py — Shared Fixtures

```python
# tests/conftest.py
import asyncio
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.main import app
from app.core.database import get_db
from app.core.config import get_settings
from app.models.base import Base

settings = get_settings()

# ─── Database Fixtures ─────────────────────────────────────────────────────────

@pytest.fixture(scope="session")
def event_loop():
    """Single event loop for the entire test session."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    """Create test database engine. Shared across all tests in the session."""
    engine = create_async_engine(
        settings.database_url.replace("/hrms", "/hrms_test"),
        echo=False,
    )
    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    # Drop all tables after tests
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(test_engine) -> AsyncSession:
    """
    Provide a database session that rolls back after each test.
    
    This is the key isolation technique: we wrap each test in a transaction
    that we roll back at the end. This means:
    1. Each test starts with a clean state
    2. No need to manually clean up data
    3. Tests can run in any order
    """
    connection = await test_engine.connect()
    transaction = await connection.begin()
    
    session_factory = async_sessionmaker(
        bind=connection,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    session = session_factory()
    
    yield session
    
    await session.close()
    await transaction.rollback()
    await connection.close()


# ─── HTTP Client Fixture ───────────────────────────────────────────────────────

@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncClient:
    """
    Async HTTP test client with the database dependency overridden.
    
    This is how we inject the test database session into FastAPI:
    we override the 'get_db' dependency to return our rollback-capable session.
    """
    async def override_get_db():
        yield db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        yield client
    
    app.dependency_overrides.clear()


# ─── User & Auth Fixtures ─────────────────────────────────────────────────────

@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession) -> dict:
    """Create a basic verified user."""
    from app.models.user import User
    from app.core.security import hash_password
    
    user = User(
        email="test@example.com",
        hashed_password=hash_password("TestPass123!"),
        first_name="Test",
        last_name="User",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    return {"id": str(user.id), "email": user.email, "password": "TestPass123!"}


@pytest_asyncio.fixture
async def admin_user(db_session: AsyncSession) -> dict:
    """Create an admin user with admin role."""
    from app.models.user import User
    from app.models.rbac import Role, UserRole
    from app.core.security import hash_password
    
    user = User(
        email="admin@example.com",
        hashed_password=hash_password("AdminPass123!"),
        first_name="Admin",
        last_name="User",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.flush()
    
    # Get or create admin role
    admin_role = await db_session.scalar(
        select(Role).where(Role.name == "admin")
    )
    if not admin_role:
        admin_role = Role(name="admin", is_system_role=True)
        db_session.add(admin_role)
        await db_session.flush()
    
    user_role = UserRole(user_id=user.id, role_id=admin_role.id)
    db_session.add(user_role)
    await db_session.flush()
    
    return {"id": str(user.id), "email": user.email, "password": "AdminPass123!"}


async def get_auth_token(client: AsyncClient, email: str, password: str) -> str:
    """Helper: log in and return the access token."""
    response = await client.post("/api/v1/auth/login", json={
        "email": email,
        "password": password,
    })
    return response.json()["data"]["access_token"]


@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient, test_user: dict) -> dict:
    """Returns headers dict with a valid Bearer token for test_user."""
    token = await get_auth_token(client, test_user["email"], test_user["password"])
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def admin_headers(client: AsyncClient, admin_user: dict) -> dict:
    """Returns headers dict with a valid Bearer token for admin_user."""
    token = await get_auth_token(client, admin_user["email"], admin_user["password"])
    return {"Authorization": f"Bearer {token}"}
```

---

## Unit Tests: Auth Service

```python
# tests/unit/test_auth_service.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone, timedelta

from app.services.auth_service import AuthService
from app.schemas.auth import RegisterRequest, LoginRequest
from app.core.exceptions import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    AccountLockedError,
)


@pytest.fixture
def mock_db():
    return AsyncMock()


@pytest.fixture
def mock_redis():
    return AsyncMock()


@pytest.fixture
def auth_service(mock_db, mock_redis):
    return AuthService(db=mock_db, redis=mock_redis)


class TestRegister:
    """Tests for AuthService.register()"""
    
    async def test_register_success(self, auth_service, mock_db):
        """New user can register successfully."""
        # Arrange
        request = RegisterRequest(
            email="new@example.com",
            password="SecurePass123!",
            first_name="New",
            last_name="User",
        )
        
        # Mock the repository: email doesn't exist yet
        auth_service.user_repo.get_by_email = AsyncMock(return_value=None)
        auth_service.user_repo.create = AsyncMock(return_value=MagicMock(
            id="test-uuid",
            email="new@example.com",
            first_name="New",
            last_name="User",
            is_verified=False,
        ))
        auth_service.token_repo.create_email_verification = AsyncMock()
        
        with patch("app.services.auth_service.send_verification_email") as mock_email:
            result = await auth_service.register(request)
        
        # Assert
        assert result.email == "new@example.com"
        assert result.is_verified is False
        mock_email.delay.assert_called_once()  # Email task was queued
    
    async def test_register_duplicate_email(self, auth_service):
        """Registration fails if email already exists."""
        request = RegisterRequest(
            email="existing@example.com",
            password="SecurePass123!",
            first_name="Existing",
            last_name="User",
        )
        
        # Mock: email already exists
        auth_service.user_repo.get_by_email = AsyncMock(
            return_value=MagicMock(email="existing@example.com")
        )
        
        with pytest.raises(EmailAlreadyRegisteredError):
            await auth_service.register(request)
    
    async def test_register_weak_password_rejected(self, auth_service):
        """Weak passwords are rejected at the schema level (Pydantic)."""
        with pytest.raises(ValueError):
            RegisterRequest(
                email="user@example.com",
                password="weak",  # Too short, no special chars
                first_name="User",
                last_name="Test",
            )


class TestLogin:
    """Tests for AuthService.login()"""
    
    async def test_login_success(self, auth_service):
        """Valid credentials return tokens."""
        from app.core.security import hash_password
        
        request = LoginRequest(email="user@example.com", password="Password123!")
        
        auth_service.user_repo.get_by_email = AsyncMock(return_value=MagicMock(
            id="user-uuid",
            email="user@example.com",
            hashed_password=hash_password("Password123!"),
            is_active=True,
            is_verified=True,
            failed_attempts=0,
            locked_until=None,
        ))
        auth_service.user_repo.update_login_success = AsyncMock()
        auth_service.token_repo.create_refresh_token = AsyncMock()
        
        result = await auth_service.login(request, ip_address="127.0.0.1")
        
        assert result.access_token is not None
        assert result.refresh_token is not None
        assert result.token_type == "bearer"
    
    async def test_login_wrong_password_increments_attempts(self, auth_service):
        """Failed login increments failed_attempts counter."""
        request = LoginRequest(email="user@example.com", password="WrongPass!")
        
        mock_user = MagicMock(
            id="user-uuid",
            hashed_password="$2b$12$...",  # bcrypt hash of something else
            is_active=True,
            is_verified=True,
            failed_attempts=0,
            locked_until=None,
        )
        auth_service.user_repo.get_by_email = AsyncMock(return_value=mock_user)
        auth_service.user_repo.increment_failed_attempts = AsyncMock()
        
        with pytest.raises(InvalidCredentialsError):
            await auth_service.login(request, ip_address="127.0.0.1")
        
        auth_service.user_repo.increment_failed_attempts.assert_called_once()
    
    async def test_login_locked_account_rejected(self, auth_service):
        """Locked account cannot log in."""
        request = LoginRequest(email="locked@example.com", password="Password123!")
        
        future_time = datetime.now(timezone.utc) + timedelta(minutes=15)
        auth_service.user_repo.get_by_email = AsyncMock(return_value=MagicMock(
            is_active=True,
            is_verified=True,
            failed_attempts=5,
            locked_until=future_time,
        ))
        
        with pytest.raises(AccountLockedError) as exc_info:
            await auth_service.login(request, ip_address="127.0.0.1")
        
        assert exc_info.value.locked_until == future_time
```

---

## Unit Tests: Leave Service

```python
# tests/unit/test_leave_service.py
import pytest
from datetime import date
from unittest.mock import AsyncMock, MagicMock

from app.services.leave_service import LeaveService
from app.schemas.leave import CreateLeaveRequest
from app.core.exceptions import (
    InsufficientLeaveBalanceError,
    LeaveRequestOverlapError,
    LeaveRequestTooSoonError,
)


class TestCreateLeaveRequest:
    
    async def test_create_leave_success(self):
        """Valid leave request is created and balance updated."""
        db = AsyncMock()
        service = LeaveService(db=db, redis=AsyncMock())
        
        # Setup: user has 15 available days, no overlaps
        service.leave_repo.get_balance = AsyncMock(return_value=MagicMock(
            total_days=20.0, used_days=5.0, pending_days=0.0
        ))
        service.leave_repo.get_overlapping = AsyncMock(return_value=[])
        service.leave_repo.create = AsyncMock(return_value=MagicMock(
            id="leave-uuid", status="pending"
        ))
        service.leave_repo.increment_pending = AsyncMock()
        service.notification_service.notify_manager_new_leave = AsyncMock()
        
        request = CreateLeaveRequest(
            leave_type_id="type-uuid",
            start_date=date(2024, 3, 11),   # Monday
            end_date=date(2024, 3, 13),      # Wednesday = 3 working days
            reason="Vacation",
        )
        
        result = await service.create_request("user-uuid", request)
        
        assert result is not None
        service.leave_repo.increment_pending.assert_called_once_with(
            "user-uuid", "type-uuid", 2024, 3.0
        )
    
    async def test_insufficient_balance_raises_error(self):
        """Cannot request more days than available."""
        db = AsyncMock()
        service = LeaveService(db=db, redis=AsyncMock())
        
        service.leave_repo.get_balance = AsyncMock(return_value=MagicMock(
            total_days=5.0, used_days=4.0, pending_days=0.5  # Only 0.5 days left
        ))
        
        request = CreateLeaveRequest(
            leave_type_id="type-uuid",
            start_date=date(2024, 3, 11),
            end_date=date(2024, 3, 15),   # 5 working days
            reason="Vacation",
        )
        
        with pytest.raises(InsufficientLeaveBalanceError):
            await service.create_request("user-uuid", request)
    
    async def test_overlapping_request_raises_error(self):
        """Cannot create overlapping leave requests."""
        db = AsyncMock()
        service = LeaveService(db=db, redis=AsyncMock())
        
        service.leave_repo.get_balance = AsyncMock(return_value=MagicMock(
            total_days=20.0, used_days=0.0, pending_days=0.0
        ))
        service.leave_repo.get_overlapping = AsyncMock(return_value=[
            MagicMock(id="existing-leave")  # Non-empty = overlap exists
        ])
        
        request = CreateLeaveRequest(
            leave_type_id="type-uuid",
            start_date=date(2024, 3, 11),
            end_date=date(2024, 3, 13),
            reason="Vacation",
        )
        
        with pytest.raises(LeaveRequestOverlapError):
            await service.create_request("user-uuid", request)
```

---

## Integration Tests: Auth Endpoints

```python
# tests/integration/test_auth_endpoints.py
import pytest
from httpx import AsyncClient


class TestRegisterEndpoint:
    
    async def test_register_success(self, client: AsyncClient):
        response = await client.post("/api/v1/auth/register", json={
            "email": "newuser@example.com",
            "password": "SecurePass123!",
            "first_name": "New",
            "last_name": "User",
        })
        assert response.status_code == 201
        data = response.json()["data"]
        assert data["email"] == "newuser@example.com"
        assert data["is_verified"] is False
        assert "hashed_password" not in data  # Security: never expose password hash
    
    async def test_register_duplicate_email(self, client: AsyncClient, test_user: dict):
        response = await client.post("/api/v1/auth/register", json={
            "email": test_user["email"],  # Already exists
            "password": "SecurePass123!",
            "first_name": "Dupe",
            "last_name": "User",
        })
        assert response.status_code == 409
        assert response.json()["code"] == "EMAIL_ALREADY_REGISTERED"
    
    async def test_register_invalid_email(self, client: AsyncClient):
        response = await client.post("/api/v1/auth/register", json={
            "email": "not-an-email",
            "password": "SecurePass123!",
            "first_name": "Bad",
            "last_name": "User",
        })
        assert response.status_code == 422


class TestLoginEndpoint:
    
    async def test_login_success(self, client: AsyncClient, test_user: dict):
        response = await client.post("/api/v1/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"],
        })
        assert response.status_code == 200
        data = response.json()["data"]
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
    
    async def test_login_wrong_password(self, client: AsyncClient, test_user: dict):
        response = await client.post("/api/v1/auth/login", json={
            "email": test_user["email"],
            "password": "WrongPassword!",
        })
        assert response.status_code == 401
    
    async def test_protected_route_without_token(self, client: AsyncClient):
        response = await client.get("/api/v1/auth/me")
        assert response.status_code == 403   # HTTPBearer returns 403 if no credentials
    
    async def test_protected_route_with_token(
        self, client: AsyncClient, test_user: dict, auth_headers: dict
    ):
        response = await client.get("/api/v1/auth/me", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["data"]["email"] == test_user["email"]


class TestRefreshTokenEndpoint:
    
    async def test_refresh_returns_new_tokens(self, client: AsyncClient, test_user: dict):
        # Login to get tokens
        login_response = await client.post("/api/v1/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"],
        })
        refresh_token = login_response.json()["data"]["refresh_token"]
        
        # Use refresh token
        response = await client.post("/api/v1/auth/refresh", json={
            "refresh_token": refresh_token,
        })
        assert response.status_code == 200
        new_data = response.json()["data"]
        assert new_data["refresh_token"] != refresh_token  # Token rotation
    
    async def test_expired_refresh_token_rejected(self, client: AsyncClient):
        response = await client.post("/api/v1/auth/refresh", json={
            "refresh_token": "invalid-or-expired-token",
        })
        assert response.status_code == 401
```

---

## Integration Tests: Leave Endpoints

```python
# tests/integration/test_leave_endpoints.py
import pytest
from httpx import AsyncClient


class TestLeaveRequests:
    
    async def test_employee_can_submit_leave(
        self, client: AsyncClient, auth_headers: dict, seed_leave_types
    ):
        """Employee can submit a leave request when balance is available."""
        response = await client.post(
            "/api/v1/leave/requests",
            headers=auth_headers,
            json={
                "leave_type_id": seed_leave_types["annual"]["id"],
                "start_date": "2024-06-10",
                "end_date": "2024-06-12",
                "reason": "Family trip",
            },
        )
        assert response.status_code == 201
        data = response.json()["data"]
        assert data["status"] == "pending"
        assert data["total_days"] == 3.0
    
    async def test_manager_can_approve_leave(
        self, client: AsyncClient, test_user: dict,
        admin_headers: dict, seed_leave_types
    ):
        """Manager can approve a pending leave request."""
        # Employee submits
        auth_token = await get_auth_token(
            client, test_user["email"], test_user["password"]
        )
        create_resp = await client.post(
            "/api/v1/leave/requests",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "leave_type_id": seed_leave_types["annual"]["id"],
                "start_date": "2024-07-01",
                "end_date": "2024-07-03",
                "reason": "Vacation",
            },
        )
        leave_id = create_resp.json()["data"]["id"]
        
        # Admin approves
        approve_resp = await client.put(
            f"/api/v1/leave/requests/{leave_id}/approve",
            headers=admin_headers,
            json={"comment": "Approved"},
        )
        assert approve_resp.status_code == 200
        assert approve_resp.json()["data"]["status"] == "approved"
    
    async def test_employee_cannot_approve_own_leave(
        self, client: AsyncClient, auth_headers: dict, seed_leave_types
    ):
        """An employee cannot approve their own leave request."""
        # Submit
        create_resp = await client.post(
            "/api/v1/leave/requests",
            headers=auth_headers,
            json={
                "leave_type_id": seed_leave_types["annual"]["id"],
                "start_date": "2024-08-01",
                "end_date": "2024-08-02",
                "reason": "Test",
            },
        )
        leave_id = create_resp.json()["data"]["id"]
        
        # Try to self-approve
        approve_resp = await client.put(
            f"/api/v1/leave/requests/{leave_id}/approve",
            headers=auth_headers,  # Using employee token
            json={},
        )
        assert approve_resp.status_code == 403
```

---

## Coverage Requirements by Module

| Module | Required Coverage | Rationale |
|--------|------------------|-----------|
| `app/services/auth_service.py` | 95% | Security-critical path |
| `app/services/leave_service.py` | 90% | Core business logic |
| `app/services/rbac_service.py` | 90% | Security-critical |
| `app/routers/` | 85% | API contract |
| `app/models/` | 70% | Mostly mapping, tested indirectly |
| `app/core/security.py` | 95% | Security-critical |
| `app/tasks/` | 75% | Side effects, harder to test |
| **Overall** | **80%** | Minimum threshold |

---

## CI Test Configuration

```yaml
# .github/workflows/ci.yml (test job section)
test:
  runs-on: ubuntu-latest
  
  services:
    postgres:
      image: postgres:15-alpine
      env:
        POSTGRES_DB: hrms_test
        POSTGRES_USER: hrms_user
        POSTGRES_PASSWORD: hrms_password
      ports:
        - 5432:5432
      options: >-
        --health-cmd pg_isready
        --health-interval 10s
        --health-timeout 5s
        --health-retries 5
    
    redis:
      image: redis:7-alpine
      ports:
        - 6379:6379
      options: >-
        --health-cmd "redis-cli ping"
        --health-interval 10s

  steps:
    - uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Install Poetry
      run: pip install poetry
    
    - name: Install dependencies
      run: poetry install
    
    - name: Run tests
      run: poetry run pytest
      env:
        POSTGRES_HOST: localhost
        POSTGRES_DB: hrms_test
        POSTGRES_USER: hrms_user
        POSTGRES_PASSWORD: hrms_password
        REDIS_HOST: localhost
        JWT_SECRET_KEY: test-secret-key-for-ci-only
        APP_ENV: testing
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3
      with:
        files: ./coverage.xml
```

---

## Testing Anti-Patterns to Avoid

| Anti-Pattern | Why It's Bad | What to Do Instead |
|-------------|--------------|-------------------|
| Testing the same thing in both unit and integration | Slow test suite, no extra confidence | Unit test logic, integration test the wiring |
| Mocking the thing you're testing | Tests pass but don't verify behavior | Mock dependencies, not the subject under test |
| Tests that depend on execution order | Flaky, hard to debug | Use fixtures that reset state per test |
| Asserting only status codes | Misses regression in response shape | Assert status code AND response body |
| Not testing error paths | Production bugs in error handling | Test every `raise` in your service methods |
| Hardcoded test data in multiple places | Painful to maintain | Define shared fixtures in `conftest.py` |
