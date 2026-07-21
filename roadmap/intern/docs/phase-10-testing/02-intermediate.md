# 🟡 Intermediate — Testing FastAPI Applications

Testing a FastAPI application means sending real HTTP requests to your routes and verifying the responses — without needing a running server. FastAPI's `TestClient` (built on `httpx`) handles this with a simple, synchronous interface.

---

## 1. TestClient Basics

```bash
pip install httpx pytest pytest-asyncio pytest-cov
```

```python
# app/main.py (minimal example for demonstration)
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

@app.get("/health")
def health_check() -> dict:
    return {"status": "ok", "version": "1.0.0"}

@app.get("/items/{item_id}")
def get_item(item_id: int) -> dict:
    if item_id == 0:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Item not found")
    return {"id": item_id, "name": f"Item {item_id}"}
```

```python
# tests/test_basic.py
from fastapi.testclient import TestClient
from app.main import app

# TestClient is synchronous — no async/await needed for most tests
client = TestClient(app)


def test_health_check_returns_200() -> None:
    response = client.get("/health")
    assert response.status_code == 200


def test_health_check_body() -> None:
    response = client.get("/health")
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data


def test_get_item_success() -> None:
    response = client.get("/items/42")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == 42


def test_get_item_not_found() -> None:
    response = client.get("/items/0")
    assert response.status_code == 404
    assert response.json()["detail"] == "Item not found"
```

---

## 2. AsyncClient with pytest-asyncio

For async endpoints or when you need more control:

```python
# tests/test_async.py
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.mark.asyncio
async def test_health_async() -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        response = await client.get("/health")
    
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
```

**pytest.ini (or pyproject.toml) — configure asyncio mode:**

```ini
# pytest.ini
[pytest]
asyncio_mode = auto
```

Or:

```toml
# pyproject.toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
```

---

## 3. Overriding Dependencies

This is the most important FastAPI testing pattern. It lets you swap real implementations (database, email sender, external API client) for test fakes — **without changing any production code**.

```python
# app/database.py
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

DATABASE_URL = "postgresql://user:pass@localhost/mydb"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

```python
# tests/conftest.py (see code-refs for the full version)
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from app.main import app
from app.database import get_db
from app.models import Base

# ✅ Use SQLite in-memory for tests — fast, no external process required
TEST_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False}  # Required for SQLite in tests
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db() -> Session:
    """
    Creates a fresh database for each test.
    All tables are created before the test and dropped after.
    This gives each test complete isolation.
    """
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db: Session):
    """
    TestClient with the real database dependency replaced by our test database.
    The dependency_overrides dict maps the real dependency to a test replacement.
    """
    def override_get_db():
        try:
            yield db
        finally:
            pass  # Session is managed by the db fixture above

    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    # Clean up: restore real dependencies after each test
    app.dependency_overrides.clear()
```

---

## 4. Testing Authentication Endpoints

Full test suite for a typical auth router:

```python
# tests/test_auth_routes.py
import pytest
from fastapi.testclient import TestClient


def test_register_new_user_success(client: TestClient) -> None:
    """
    Arrange: valid registration data
    Act: POST /auth/register
    Assert: 201 Created, response body contains user info (not password)
    """
    response = client.post("/auth/register", json={
        "email": "newuser@example.com",
        "username": "newuser",
        "password": "SecurePass123!"
    })
    
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "newuser@example.com"
    assert data["username"] == "newuser"
    assert "password" not in data           # Password must NEVER be in response
    assert "password_hash" not in data      # Hash must NEVER be in response
    assert "id" in data                     # Should have an auto-assigned ID


def test_register_duplicate_email_returns_409(client: TestClient) -> None:
    """Registering with an already-used email should fail with 409 Conflict."""
    # Register first time
    client.post("/auth/register", json={
        "email": "existing@example.com",
        "username": "user1",
        "password": "SecurePass123!"
    })
    
    # Try to register same email again
    response = client.post("/auth/register", json={
        "email": "existing@example.com",
        "username": "user2",  # Different username, same email
        "password": "AnotherPass456!"
    })
    
    assert response.status_code == 409


def test_register_invalid_email_returns_422(client: TestClient) -> None:
    """Invalid email format should return 422 Unprocessable Entity (Pydantic validation)."""
    response = client.post("/auth/register", json={
        "email": "not-an-email",
        "username": "testuser",
        "password": "SecurePass123!"
    })
    
    assert response.status_code == 422


def test_login_success_returns_token(client: TestClient) -> None:
    """Successful login returns access_token and token_type."""
    # Set up: create a user first
    client.post("/auth/register", json={
        "email": "logintest@example.com",
        "username": "logintest",
        "password": "MyPassword99!"
    })
    
    # Act: login
    response = client.post("/auth/login", data={
        "username": "logintest@example.com",
        "password": "MyPassword99!"
    })
    
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert len(data["access_token"]) > 20  # Token should be substantial length


def test_login_wrong_password_returns_401(client: TestClient) -> None:
    """Wrong password must return 401 with a generic message."""
    client.post("/auth/register", json={
        "email": "user@example.com",
        "username": "testuser",
        "password": "CorrectPassword1!"
    })
    
    response = client.post("/auth/login", data={
        "username": "user@example.com",
        "password": "WrongPassword999!"
    })
    
    assert response.status_code == 401
    # Error message must be generic — should not reveal which part was wrong
    assert "detail" in response.json()


def test_login_nonexistent_user_returns_401(client: TestClient) -> None:
    """Login for non-existent email should also return 401 (not 404)."""
    # 404 would reveal that the email is not registered (user enumeration)
    response = client.post("/auth/login", data={
        "username": "nobody@example.com",
        "password": "SomePassword1!"
    })
    
    assert response.status_code == 401


def test_access_protected_endpoint_with_token(client: TestClient) -> None:
    """Authenticated user can access protected endpoints."""
    # Register and login to get a token
    client.post("/auth/register", json={
        "email": "me@example.com",
        "username": "me",
        "password": "Password123!"
    })
    login = client.post("/auth/login", data={
        "username": "me@example.com",
        "password": "Password123!"
    })
    token = login.json()["access_token"]
    
    # Access protected endpoint with Bearer token
    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "me@example.com"


def test_access_protected_endpoint_without_token_returns_401(client: TestClient) -> None:
    """Accessing a protected endpoint without a token must return 401."""
    response = client.get("/auth/me")
    assert response.status_code == 401


def test_access_protected_endpoint_with_invalid_token_returns_401(client: TestClient) -> None:
    """Invalid or expired tokens must return 401."""
    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer this.is.not.a.valid.jwt.token"}
    )
    assert response.status_code == 401
```

---

## 5. Testing Error Cases and Validation

```python
# tests/test_validation.py
import pytest
from fastapi.testclient import TestClient


@pytest.mark.parametrize("email,password,expected_status", [
    ("",                    "Password1!", 422),  # Empty email
    ("not-an-email",        "Password1!", 422),  # Invalid email format
    ("a@b.com",             "",           422),  # Empty password
    ("a@b.com",             "short",      422),  # Password too short (< 8 chars)
    ("valid@example.com",   "Password1!", 201),  # Valid — should succeed
])
def test_registration_validation(
    client: TestClient,
    email: str,
    password: str,
    expected_status: int
) -> None:
    response = client.post("/auth/register", json={
        "email": email,
        "username": "testuser",
        "password": password
    })
    assert response.status_code == expected_status


def test_422_response_has_detail_field(client: TestClient) -> None:
    """FastAPI validation errors should have a 'detail' field with error info."""
    response = client.post("/auth/register", json={
        "email": "invalid",
        "username": "u",
        "password": "x"
    })
    assert response.status_code == 422
    data = response.json()
    assert "detail" in data
    assert isinstance(data["detail"], list)  # FastAPI validation errors are a list
```

---

## 6. The `authenticated_client` Fixture Pattern

```python
# In conftest.py — add these fixtures for convenience

@pytest.fixture
def registered_user(client: TestClient) -> dict:
    """Register a standard user and return their details."""
    response = client.post("/auth/register", json={
        "email": "testuser@example.com",
        "username": "testuser",
        "password": "TestPass123!"
    })
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def auth_token(client: TestClient, registered_user: dict) -> str:
    """Log in and return the access token."""
    response = client.post("/auth/login", data={
        "username": registered_user["email"],
        "password": "TestPass123!"
    })
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.fixture
def auth_headers(auth_token: str) -> dict:
    """Authorization headers dict for use in requests."""
    return {"Authorization": f"Bearer {auth_token}"}


@pytest.fixture
def admin_auth_headers(client: TestClient, db) -> dict:
    """Create an admin user and return their auth headers."""
    from app.models import User
    from passlib.context import CryptContext
    
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    
    admin = User(
        email="admin@example.com",
        username="admin",
        password_hash=pwd_context.hash("AdminPass123!"),
        role="admin",
        is_active=True,
    )
    db.add(admin)
    db.commit()
    
    response = client.post("/auth/login", data={
        "username": "admin@example.com",
        "password": "AdminPass123!"
    })
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# Now tests look clean:
def test_get_my_profile(client: TestClient, auth_headers: dict) -> None:
    response = client.get("/auth/me", headers=auth_headers)
    assert response.status_code == 200


def test_admin_only_endpoint(client: TestClient, admin_auth_headers: dict) -> None:
    response = client.get("/admin/users", headers=admin_auth_headers)
    assert response.status_code == 200
```

---

## 7. Code Coverage

Coverage tells you which lines of code were executed during your test run. High coverage does not guarantee bug-free code, but low coverage guarantees untested behavior.

```bash
# Install coverage tool
pip install pytest-cov

# Run tests with coverage
pytest --cov=app --cov-report=term-missing

# Generate HTML report (open htmlcov/index.html in browser)
pytest --cov=app --cov-report=html

# Fail if coverage drops below 80%
pytest --cov=app --cov-fail-under=80
```

**Reading terminal coverage output:**

```
----------- coverage: platform linux, python 3.10.10 -----------
Name                         Stmts   Miss  Cover   Missing
----------------------------------------------------------
app/__init__.py                  0      0   100%
app/auth.py                     45      3    93%   78-80
app/database.py                  8      1    88%   15
app/main.py                     12      0   100%
app/models.py                   30      0   100%
app/routers/auth.py             55      8    85%   92, 105-112
app/routers/users.py            40      0   100%
----------------------------------------------------------
TOTAL                          190     12    94%

FAILED (coverage under 80%): 94% is fine, but the missing lines at 78-80 of auth.py are worth checking
```

**What NOT to test (to avoid gaming coverage):**
- Third-party library code
- Configuration parsing (covered by integration tests)
- `if __name__ == "__main__"` blocks
- Pure constants and type alias files

---

## 8. pytest.ini / pyproject.toml Configuration

```toml
# pyproject.toml
[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
addopts = [
    "--strict-markers",          # Fail on unknown markers
    "-v",                        # Verbose by default
    "--tb=short",                # Shorter traceback format
]

[tool.coverage.run]
source = ["app"]
omit = [
    "app/migrations/*",
    "app/alembic/*",
    "*/__init__.py",
]

[tool.coverage.report]
exclude_lines = [
    "pragma: no cover",
    "if __name__ == .__main__.:",
    "raise NotImplementedError",
    "def __repr__",
]
fail_under = 80
```

---

## Complete Auth Test Expected Output

Running `pytest tests/test_auth.py -v`:

```
============================= test session starts ==============================
platform linux -- Python 3.10.10, pytest-7.4.0
collected 9 items

tests/test_auth.py::test_register_new_user_success PASSED                [ 11%]
tests/test_auth.py::test_register_duplicate_email_returns_409 PASSED     [ 22%]
tests/test_auth.py::test_register_invalid_email_returns_422 PASSED       [ 33%]
tests/test_auth.py::test_login_success_returns_token PASSED              [ 44%]
tests/test_auth.py::test_login_wrong_password_returns_401 PASSED         [ 55%]
tests/test_auth.py::test_login_nonexistent_user_returns_401 PASSED       [ 66%]
tests/test_auth.py::test_access_protected_endpoint_with_token PASSED     [ 77%]
tests/test_auth.py::test_access_protected_endpoint_without_token_returns_401 PASSED [ 88%]
tests/test_auth.py::test_access_protected_endpoint_with_invalid_token_returns_401 PASSED [100%]

============================== 9 passed in 1.24s ===============================
```
