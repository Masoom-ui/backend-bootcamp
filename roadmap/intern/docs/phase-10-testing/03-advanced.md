# 🔴 Advanced — Integration, E2E & Load Testing

This document covers testing strategies beyond unit tests: integration tests that touch real infrastructure, E2E tests that verify full user flows, and load tests that measure how your system behaves under pressure.

---

## 1. Integration Testing vs Unit Testing

| | Unit Tests | Integration Tests |
|---|---|---|
| What is tested | One function in isolation | Multiple components working together |
| Speed | Milliseconds | Seconds to minutes |
| External deps | All mocked | Real DB, real services (or Docker containers) |
| When to use | All business logic | Database queries, API routing, auth flows |
| Failure isolation | Easy — one function | Harder — multiple moving parts |

**Use unit tests for:** pure functions, business logic, validation, calculations.
**Use integration tests for:** database queries, full HTTP request/response cycles, auth middleware, multi-step business flows.

---

## 2. Testing with Real PostgreSQL in Docker

For CI, run a real PostgreSQL container:

```yaml
# docker-compose.test.yml
version: "3.9"
services:
  postgres-test:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: testdb
      POSTGRES_USER: testuser
      POSTGRES_PASSWORD: testpassword
    ports:
      - "5433:5432"  # Use 5433 to avoid conflict with dev database on 5432
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U testuser -d testdb"]
      interval: 5s
      timeout: 5s
      retries: 10
```

```python
# tests/integration/conftest.py
import pytest
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from app.models import Base
from fastapi.testclient import TestClient
from app.main import app
from app.database import get_db

# Read from environment — set by CI or docker-compose
TEST_DB_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql://testuser:testpassword@localhost:5433/testdb"
)

engine = create_engine(TEST_DB_URL)
TestingSession = sessionmaker(bind=engine)


@pytest.fixture(scope="session", autouse=True)
def setup_database() -> None:
    """Create all tables once for the integration test session."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session() -> Session:
    """
    Each test gets a transaction that is rolled back after the test.
    This keeps integration tests isolated without recreating tables.
    """
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection)
    
    yield session
    
    session.close()
    transaction.rollback()  # ← Undo all changes — next test starts clean
    connection.close()


@pytest.fixture
def integration_client(db_session: Session) -> TestClient:
    def override_get_db():
        yield db_session
    
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
```

**GitHub Actions CI configuration:**

```yaml
# .github/workflows/test.yml
name: Tests
on: [push, pull_request]

jobs:
  unit-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.10"
      - run: pip install -r requirements.txt
      - run: pytest tests/ --ignore=tests/integration -v --cov=app --cov-fail-under=80

  integration-tests:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15-alpine
        env:
          POSTGRES_DB: testdb
          POSTGRES_USER: testuser
          POSTGRES_PASSWORD: testpassword
        ports:
          - 5433:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.10"
      - run: pip install -r requirements.txt
      - run: pytest tests/integration -v
        env:
          TEST_DATABASE_URL: postgresql://testuser:testpassword@localhost:5433/testdb
```

---

## 3. Factory Boy & Faker for Test Data

Writing `{"email": "user@example.com", "username": "testuser"}` manually gets tedious. Factory Boy generates realistic test data with sensible defaults.

```bash
pip install factory-boy faker
```

```python
# tests/factories.py
import factory
from factory import Faker
from faker import Faker as FakerLib
from passlib.context import CryptContext
from datetime import datetime, timezone
from app.models import User, Post, Comment

fake = FakerLib()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class UserFactory(factory.Factory):
    class Meta:
        model = User

    id = factory.Sequence(lambda n: n + 1)           # Unique: 1, 2, 3, ...
    email = factory.LazyAttribute(lambda obj: f"user{obj.id}@example.com")
    username = Faker("user_name")                     # Realistic fake username
    password_hash = factory.LazyFunction(
        lambda: pwd_context.hash("DefaultPass123!")   # Tests can override
    )
    display_name = Faker("name")
    role = "viewer"
    is_active = True
    created_at = factory.LazyFunction(lambda: datetime.now(timezone.utc))


class AdminUserFactory(UserFactory):
    """Admin variant — inherits UserFactory, overrides role."""
    role = "admin"
    email = factory.LazyAttribute(lambda obj: f"admin{obj.id}@example.com")


class PostFactory(factory.Factory):
    class Meta:
        model = Post

    id = factory.Sequence(lambda n: n + 1)
    title = Faker("sentence", nb_words=6)
    content = Faker("paragraphs", nb=3, as_text=True)
    author_id = factory.SubFactory(UserFactory)
    published = True
    created_at = factory.LazyFunction(lambda: datetime.now(timezone.utc))


# ---- SQLAlchemy-aware factory (persists to DB) ----

class SQLAlchemyUserFactory(factory.alchemy.SQLAlchemyModelFactory):
    class Meta:
        model = User
        sqlalchemy_session = None  # Set per-test: SQLAlchemyUserFactory._meta.sqlalchemy_session = db

    id = factory.Sequence(lambda n: n + 1)
    email = factory.LazyAttribute(lambda obj: f"user{obj.id}@example.com")
    username = factory.LazyAttribute(lambda obj: f"user{obj.id}")
    password_hash = factory.LazyFunction(lambda: pwd_context.hash("TestPass123!"))
    role = "viewer"
    is_active = True
```

```python
# Using factories in tests:
def test_with_factory(db: Session) -> None:
    SQLAlchemyUserFactory._meta.sqlalchemy_session = db
    
    # Create 5 users with one line
    users = SQLAlchemyUserFactory.create_batch(5)
    db.commit()
    
    assert len(users) == 5
    assert all(u.is_active for u in users)

def test_override_factory_fields() -> None:
    # Override specific fields
    admin = AdminUserFactory.build(
        email="specific@example.com",
        username="specificadmin"
    )
    assert admin.role == "admin"
    assert admin.email == "specific@example.com"
```

---

## 4. Load Testing with Locust

Locust lets you write load tests in Python. You define user behaviors as tasks, run hundreds or thousands of simulated users, and measure throughput and latency.

```bash
pip install locust
```

### Running Locust

```bash
# Start Locust with web UI (open http://localhost:8089)
locust -f locustfile.py --host=http://localhost:8000

# Headless mode (for CI)
locust -f locustfile.py --host=http://localhost:8000 \
  --headless \
  --users 100 \
  --spawn-rate 10 \
  --run-time 60s \
  --html=load-report.html
```

**Locust web UI parameters:**
- **Number of users**: Concurrent simulated users (e.g., 100)
- **Spawn rate**: How many users start per second (e.g., 10 = ramp up over 10 seconds)
- **Host**: The base URL of your API

---

### Reading Load Test Results

Locust reports several key metrics:

**Throughput:** Requests per second (RPS) — how many requests your server handles per second.

**Latency percentiles:**
- **p50 (median):** 50% of requests completed faster than this time
- **p95:** 95% of requests completed faster than this. This is your "typical user experience"
- **p99:** 99% of requests completed faster than this. This catches your outliers
- **p99.9:** Worst 0.1% of requests — important for SLA compliance

```
Type    Name                        # Reqs    Fail%    Avg    Min    Max    p50    p90    p95    p99
-----   ------                      ------    -----    ---    ---    ---    ---    ---    ---    ---
POST    /auth/login                   1823      0.0%     45     12    890     42     78     95    312
GET     /users                        2891      0.0%     23      8    450     21     38     52    145
POST    /posts                         934      0.1%     67     15   2100     58    112    156    890
```

**Interpreting this:**
- Login p99 is 312ms — 99% of logins complete within 312ms. Good.
- POST /posts p99 is 890ms — there are some slow outliers. Investigate.
- POST /posts failure rate 0.1% — some failures at load. Investigate.

**What to look for:**
- p95 > 1000ms = users experiencing slow responses
- Failure rate > 0.1% = server errors under load
- p99 / p50 ratio > 10× = high variance, likely resource contention
- Memory or CPU increases linearly with load without stabilizing = memory leak

---

## 5. Stress Testing — Finding Breaking Points

```bash
# Ramp up users until the server starts failing
# Start with 100 users, increase by 50 every minute

locust -f locustfile.py --host=http://localhost:8000 \
  --headless \
  --users 500 \
  --spawn-rate 50 \
  --run-time 300s \
  --html=stress-report.html
```

Watch for:
- The point where error rate starts climbing above 1%
- The point where p99 latency spikes dramatically
- Memory growth that doesn't plateau
- CPU saturation (100% on all cores)

The point where errors start is your **saturation point**. The point where errors are > 5% is your **break point**. Design your infrastructure to run at <70% of saturation under expected peak load.

---

## 6. k6 — Alternative Load Testing Tool

k6 is a modern load testing tool written in Go — very fast and scriptable in JavaScript:

```javascript
// k6_test.js — run with: k6 run k6_test.js
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  stages: [
    { duration: '30s', target: 20 },   // Ramp up to 20 users
    { duration: '60s', target: 20 },   // Hold at 20 users
    { duration: '10s', target: 0 },    // Ramp down
  ],
  thresholds: {
    http_req_duration: ['p(95)<500'],  // 95% of requests < 500ms
    http_req_failed: ['rate<0.01'],    // Error rate < 1%
  },
};

export default function () {
  const response = http.get('http://localhost:8000/health');
  check(response, {
    'status is 200': (r) => r.status === 200,
    'response time < 200ms': (r) => r.timings.duration < 200,
  });
  sleep(1);
}
```

---

## 7. Performance Benchmarking

Use `pytest-benchmark` for micro-benchmarking specific functions:

```bash
pip install pytest-benchmark
```

```python
# tests/test_performance.py
import pytest
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def test_password_hashing_benchmark(benchmark) -> None:
    """Benchmark how long bcrypt takes — important for capacity planning."""
    result = benchmark(pwd_context.hash, "TestPassword123!")
    assert result  # Sanity check that hashing worked


def test_password_verification_benchmark(benchmark) -> None:
    hashed = pwd_context.hash("TestPassword123!")
    result = benchmark(pwd_context.verify, "TestPassword123!", hashed)
    assert result is True
```

```
benchmark: 3 tests
--------------------------------------------- benchmark: 2 tests -------
Name                                    Min        Max     Mean   StdDev
-----------------------------------------------------------------------
test_password_hashing_benchmark       248ms      265ms    255ms    4.1ms
test_password_verification_benchmark  249ms      258ms    252ms    2.8ms
```

This tells you: each bcrypt operation takes ~250ms. With 10 workers, you can handle ~40 logins/second before bcrypt becomes the bottleneck.

---

## 8. Testing Best Practices

### AAA Pattern (Arrange, Act, Assert)

```python
def test_deactivate_user() -> None:
    # Arrange: prepare the test state
    user = UserFactory.build(is_active=True)
    
    # Act: call the function under test
    deactivated = deactivate_user(user)
    
    # Assert: verify the expected outcome
    assert deactivated.is_active is False
    assert deactivated.deactivated_at is not None
```

### One Assertion Per Test (when possible)

```python
# ✅ Focused — each test has one clear failure mode
def test_register_returns_201() -> None:
    response = client.post("/auth/register", json=valid_data)
    assert response.status_code == 201

def test_register_returns_user_email() -> None:
    response = client.post("/auth/register", json=valid_data)
    assert response.json()["email"] == "test@example.com"

# ❌ Unfocused — when this fails, which assertion caused it?
def test_register_everything() -> None:
    response = client.post("/auth/register", json=valid_data)
    assert response.status_code == 201
    assert response.json()["email"] == "test@example.com"
    assert "password_hash" not in response.json()
    assert response.json()["role"] == "viewer"
    # ... 10 more assertions
```

The "one assertion per test" rule is a guideline, not a law. Multiple assertions are fine when they are testing the same logical concern (e.g., all fields of a response object are correct).

### Tests Must Be Independent

```python
# ❌ BAD — test2 depends on test1 having run first
def test1_create_user() -> None:
    global created_user_id
    created_user_id = create_user_in_db()

def test2_get_user() -> None:
    user = get_user(created_user_id)  # Fails if test1 didn't run
    assert user is not None

# ✅ GOOD — each test sets up its own state
def test_get_user() -> None:
    user = create_user_in_db()  # Self-contained setup
    result = get_user(user.id)
    assert result is not None
```

### Tests Must Be Deterministic

```python
# ❌ BAD — result depends on the current time
def test_token_valid() -> None:
    token = create_token(user_id=1)
    assert is_valid(token)  # Might fail if test runs after token expires

# ✅ GOOD — control time in tests
from unittest.mock import patch
from datetime import datetime, timezone

def test_token_valid_with_mocked_time() -> None:
    fixed_time = datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    with patch("app.auth.datetime") as mock_dt:
        mock_dt.now.return_value = fixed_time
        token = create_token(user_id=1)
        assert is_valid(token)
```

---

## 9. Postman — Collections and Automated Tests

Postman lets you write tests against a running API with a GUI and export them as versioned collections.

### Writing Postman Tests (JavaScript)

```javascript
// In Postman test tab for POST /auth/login:

pm.test("Status code is 200", function () {
    pm.response.to.have.status(200);
});

pm.test("Response contains access_token", function () {
    const body = pm.response.json();
    pm.expect(body).to.have.property("access_token");
    pm.expect(body.access_token).to.be.a("string");
    pm.expect(body.access_token.length).to.be.greaterThan(20);
});

// Save token to environment for use in subsequent requests
const token = pm.response.json().access_token;
pm.environment.set("access_token", token);

pm.test("Token type is bearer", function () {
    pm.expect(pm.response.json().token_type).to.eql("bearer");
});
```

### Running Postman Collections in CI

```bash
# Install Newman (Postman CLI runner)
npm install -g newman newman-reporter-htmlextra

# Run collection headlessly
newman run postman/api-tests.json \
  --environment postman/staging.env.json \
  --reporters cli,htmlextra \
  --reporter-htmlextra-export newman-report.html

# In GitHub Actions:
# - name: Run Postman tests
#   run: newman run postman/api-tests.json --environment postman/staging.env.json
```

---

## 10. HTTPX for E2E Testing Against a Running Server

```python
# tests/e2e/test_e2e_auth.py
# Run against a live staging server — not a TestClient

import httpx
import pytest
import os

BASE_URL = os.getenv("E2E_BASE_URL", "https://staging.myapp.com")


@pytest.mark.e2e
def test_full_auth_flow() -> None:
    """
    Full end-to-end test: register → login → access protected endpoint → logout.
    Runs against a real running server.
    """
    import uuid
    unique = uuid.uuid4().hex[:8]
    email = f"e2e_{unique}@example.com"

    with httpx.Client(base_url=BASE_URL, timeout=10.0) as client:
        # Step 1: Register
        reg = client.post("/auth/register", json={
            "email": email,
            "username": f"e2e_{unique}",
            "password": "E2ETestPass123!",
        })
        assert reg.status_code == 201

        # Step 2: Login
        login = client.post("/auth/login", data={
            "username": email,
            "password": "E2ETestPass123!",
        })
        assert login.status_code == 200
        token = login.json()["access_token"]

        # Step 3: Access protected resource
        me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
        assert me.json()["email"] == email

        # Step 4: Logout
        logout = client.post("/auth/logout", headers={"Authorization": f"Bearer {token}"})
        assert logout.status_code in (200, 204)
```

---

## Testing Checklist: Advanced

- [ ] Integration tests use transaction rollback to isolate state between tests
- [ ] CI runs against real PostgreSQL, not just SQLite
- [ ] Factories used for test data — no hardcoded dictionaries scattered across tests
- [ ] Load test exists for critical paths (login, main data endpoint)
- [ ] p95 latency targets documented and tested in CI
- [ ] Stress test has been run to find the system's saturation point
- [ ] Performance baseline documented — regression detected automatically
- [ ] Tests are independent — can run in any order
- [ ] Tests are deterministic — same result every run
- [ ] No sleeping in tests — use mocks for time-dependent code
- [ ] E2E tests run against staging before each production deploy
- [ ] Postman collection checked in to the repo alongside source code
- [ ] Newman runs in CI on the staging environment
