# Phase 10: Testing

## Why Testing Is Not Optional

Shipping code without tests is not "moving fast" — it is taking out a loan with compounding interest that you will eventually be forced to pay back, usually at the worst possible moment.

Consider what happens in a production codebase without tests:

- A developer modifies a utility function used in 12 places. 3 of those usages break silently.
- A refactoring session introduces a subtle off-by-one error in authentication. It goes undetected for two weeks until a customer reports being locked out.
- A dependency update changes the behavior of a JSON parsing function. Tests would have caught it in CI. Without them, it ships to production.
- A new engineer does not understand a "magic" conditional in the authentication middleware. They "clean it up." They break login for all non-admin users. No tests catch it.

Every one of these scenarios is real, common, and preventable.

**Tests are not overhead — they are the mechanism by which you know your code works.**

---

## The Cost of Not Testing

| Phase | Cost to Fix a Bug |
|---|---|
| During development (caught by tests) | 1× |
| In code review (caught by reviewer) | 6× |
| In QA / staging | 15× |
| In production (caught by user) | 100× |
| After a major incident | 1000× |

This is the NIST Software Cost to Fix Bugs study — widely cited in the industry.

---

## The Testing Pyramid

The testing pyramid describes the optimal distribution of test types:

```
           /\
          /  \
         / E2E \           ← Few, slow, expensive — test critical user flows
        /________\
       /          \
      / Integration \      ← Some — test how components work together
     /______________\
    /                \
   /   Unit Tests     \    ← Many, fast, cheap — test individual functions
  /____________________\
```

**Unit tests** form the base. They are fast (milliseconds each), cheap to write, and give immediate feedback. You should have hundreds or thousands of them.

**Integration tests** test how multiple components work together — a FastAPI route with a real database, or multiple services communicating. They are slower and fewer.

**End-to-end tests** simulate a real user interacting with the full application. They are the most realistic but also the slowest and most brittle.

A healthy ratio for a backend API: roughly 70% unit tests, 20% integration tests, 10% E2E tests.

---

## What This Module Covers

### 🟢 Easy — Unit Testing with pytest (`01-easy.md`)
The fundamentals of writing effective unit tests:
- pytest syntax, fixtures, parametrize
- Mocking with unittest.mock
- 20+ complete test examples
- Testing exceptions and edge cases

### 🟡 Intermediate — Testing FastAPI Applications (`02-intermediate.md`)
Testing a real FastAPI backend:
- TestClient and AsyncClient
- Dependency override pattern
- Test database setup with SQLite
- conftest.py architecture
- Code coverage with pytest-cov
- Complete test suite for an auth router

### 🔴 Advanced — Integration, E2E & Load Testing (`03-advanced.md`)
- Integration testing with real PostgreSQL in Docker
- Postman collections and automated tests
- Factory Boy and Faker for test data
- Load testing with Locust
- Understanding p50/p95/p99 latencies
- Performance benchmarking

### Code References (`code-refs/phase-10-testing/`)
- `conftest.py` — Complete shared fixtures for FastAPI testing
- `test_auth.py` — Full auth router test suite (9 test functions)
- `test_users.py` — User CRUD test suite (6 test functions)
- `locustfile.py` — Locust load test file

---

## Prerequisites

Before starting this module you should be comfortable with:
- Writing Python functions and classes
- FastAPI routing and dependency injection (Phase 3–4)
- SQLAlchemy models (Phase 5)
- JWT authentication (Phase 6)

---

## Learning Objectives

By the end of this phase you will be able to:

1. Write unit tests for any Python function with pytest
2. Use fixtures and parametrize to eliminate test duplication
3. Mock external dependencies (HTTP calls, database, email) in tests
4. Write a complete test suite for a FastAPI router
5. Override FastAPI dependencies in tests with a test database
6. Achieve and maintain 80%+ code coverage
7. Read and act on coverage reports
8. Generate realistic test data with Factory Boy and Faker
9. Write a Locust load test for an API endpoint
10. Interpret load test results (p50, p95, p99 latencies)

---

## Setting Up Your Test Environment

```bash
pip install pytest pytest-asyncio httpx pytest-cov faker factory-boy

# Run all tests
pytest

# Run with verbose output (see each test name)
pytest -v

# Run with coverage
pytest --cov=app --cov-report=html --cov-report=term-missing

# Run a specific test file
pytest tests/test_auth.py -v

# Run tests matching a name pattern
pytest -k "test_login" -v

# Run tests and stop on first failure
pytest -x

# Run tests in parallel (pip install pytest-xdist)
pytest -n auto
```

---

## Project Test Structure

```
your-project/
├── app/
│   ├── main.py
│   ├── routers/
│   │   ├── auth.py
│   │   └── users.py
│   ├── models.py
│   └── database.py
└── tests/
    ├── conftest.py           ← Shared fixtures (db, client, users)
    ├── test_auth.py          ← Tests for /auth endpoints
    ├── test_users.py         ← Tests for /users endpoints
    ├── test_models.py        ← Tests for ORM models / business logic
    └── integration/
        ├── test_full_flow.py ← Multi-step integration tests
        └── conftest.py       ← Integration-specific fixtures
```

---

## Test Naming Conventions

```python
# Format: test_{what_is_being_tested}_{condition}_{expected_result}

def test_register_success():           # Happy path
def test_register_duplicate_email():   # Edge case
def test_login_wrong_password():       # Failure case
def test_login_rate_limit_exceeded():  # Security case
def test_get_user_unauthenticated():   # Auth case
def test_create_post_as_admin():       # Permission case
```

---

## The AAA Pattern

Every test should follow Arrange, Act, Assert:

```python
def test_example():
    # Arrange: set up inputs and expected values
    username = "alice"
    expected = "ALICE"
    
    # Act: call the thing being tested
    result = username.upper()
    
    # Assert: verify the outcome
    assert result == expected
```

Simple, readable, consistent. If you cannot fit your test into AAA cleanly, your function might be doing too much.

---

## Checklist: Testing Phase

- [ ] Every public function has at least one test
- [ ] Happy path tested (correct inputs, expected output)
- [ ] Error paths tested (invalid input, not found, unauthorized)
- [ ] Edge cases tested (empty strings, None, boundary values)
- [ ] No tests that depend on test execution order
- [ ] No tests that depend on external services (mock them)
- [ ] No tests that read from or write to a real database (use test DB)
- [ ] All tests pass in CI on every pull request
- [ ] Coverage ≥ 80% before merging any PR
- [ ] Test run time under 30 seconds for the unit test suite

---

## Key Python Testing Libraries

| Library | Purpose | Install |
|---|---|---|
| `pytest` | Core testing framework | `pip install pytest` |
| `httpx` | HTTP client — required by FastAPI TestClient | `pip install httpx` |
| `pytest-asyncio` | Async test support | `pip install pytest-asyncio` |
| `pytest-cov` | Code coverage reporting | `pip install pytest-cov` |
| `factory-boy` | Test data factories | `pip install factory-boy` |
| `faker` | Realistic fake data generation | `pip install faker` |
| `locust` | Load and stress testing | `pip install locust` |
| `pytest-xdist` | Parallel test execution | `pip install pytest-xdist` |
| `pytest-benchmark` | Performance micro-benchmarking | `pip install pytest-benchmark` |
| `freezegun` | Mock date/time in tests | `pip install freezegun` |

---

## Common Testing Mistakes to Avoid

### Testing implementation instead of behavior

```python
# ❌ WRONG — coupled to how the code works internally
def test_login_calls_verify_password():
    with patch("app.auth.pwd_context.verify") as mock_verify:
        login(email="a@b.com", password="pass")
        mock_verify.assert_called_once()

# ✅ RIGHT — test the observable behavior
def test_login_returns_token_for_valid_credentials(client):
    response = client.post("/auth/login", data={"username": "a@b.com", "password": "pass"})
    assert response.status_code == 200
    assert "access_token" in response.json()
```

### Not isolating tests from each other

```python
# ❌ WRONG — global state shared between tests
users_db: list = []

def test_a():
    users_db.append({"id": 1})

def test_b():
    assert len(users_db) == 0  # Fails if test_a ran first

# ✅ RIGHT — each test uses a fresh fixture
@pytest.fixture
def empty_db():
    return []

def test_b(empty_db):
    assert len(empty_db) == 0  # Always true
```

### Using real external services in unit tests

```python
# ❌ WRONG — sends a real email on every test run
def test_register_sends_email():
    register_user(email="test@example.com")

# ✅ RIGHT — mock the sender
from unittest.mock import patch

def test_register_sends_email():
    with patch("app.email.send_email") as mock_send:
        register_user(email="test@example.com")
        mock_send.assert_called_once()
```

---

## Quick Self-Assessment

After completing this module, you should be able to answer yes to all of these:

- [ ] Can you write a pytest test for any Python function?
- [ ] Do you know what `@pytest.fixture` does and when to use `scope`?
- [ ] Can you use `@pytest.mark.parametrize` to test multiple inputs?
- [ ] Can you mock an external service with `unittest.mock.patch`?
- [ ] Can you set up a FastAPI TestClient with a test database override?
- [ ] Do you understand what `app.dependency_overrides` does?
- [ ] Can you write tests that verify 401 and 403 responses on protected endpoints?
- [ ] Can you run `pytest --cov=app` and read the coverage output?
- [ ] Do you know what the AAA pattern means?
- [ ] Can you write a basic Locust load test for a login endpoint?
- [ ] Can you explain what p95 latency means and why it matters?
- [ ] Can you explain the difference between unit, integration, and E2E tests?
