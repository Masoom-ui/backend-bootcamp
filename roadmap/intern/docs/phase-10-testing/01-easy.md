# 🟢 Easy — Unit Testing with pytest

Unit testing means testing one function or method in isolation — with all external dependencies removed. If your function calls the database, you replace the database with a fake. If it sends email, you fake the email sender.

The goal is to answer: **does this specific piece of logic work correctly, given these specific inputs?**

---

## What pytest Is

pytest is the dominant testing framework for Python. It is:
- Simple: test functions start with `test_`, no classes required
- Powerful: fixtures, parametrize, plugins
- Discoverable: automatically finds test files matching `test_*.py` or `*_test.py`
- Descriptive: on failure it shows you exactly what value you got vs what you expected

---

## Running Tests

```bash
# Run all tests
pytest

# Run with verbose output (shows each test name and PASSED/FAILED)
pytest -v

# Run a specific file
pytest tests/test_auth.py

# Run tests whose name contains "login"
pytest -k "login"

# Run tests whose name contains "login" OR "register"
pytest -k "login or register"

# Stop after first failure
pytest -x

# Show local variables on failure (very useful for debugging)
pytest -l

# Run with coverage report
pytest --cov=app --cov-report=term-missing
```

**Example output of `pytest -v`:**

```
============================= test session starts ==============================
platform linux -- Python 3.10.10, pytest-7.4.0, pluggy-1.3.0
collected 12 items

tests/test_utils.py::test_add_positive_numbers PASSED                   [  8%]
tests/test_utils.py::test_add_negative_numbers PASSED                   [ 16%]
tests/test_utils.py::test_add_floats PASSED                             [ 25%]
tests/test_utils.py::test_divide_by_zero PASSED                         [ 33%]
tests/test_auth.py::test_hash_password_not_plaintext PASSED             [ 41%]
tests/test_auth.py::test_verify_password_correct PASSED                 [ 50%]
tests/test_auth.py::test_verify_password_wrong PASSED                   [ 58%]
tests/test_auth.py::test_create_token_has_sub PASSED                    [ 66%]
tests/test_auth.py::test_create_token_expires PASSED                    [ 75%]
tests/test_auth.py::test_decode_expired_token_raises PASSED             [ 83%]
tests/test_auth.py::test_email_validation_valid PASSED                  [ 91%]
tests/test_auth.py::test_email_validation_invalid PASSED                [100%]

============================== 12 passed in 0.43s ==============================
```

---

## 1. Basic Test Functions

```python
# tests/test_math_utils.py

# No imports needed for simple assertions
# pytest discovers any function starting with test_

def test_add_two_positive_numbers() -> None:
    result = 2 + 3
    assert result == 5


def test_string_upper() -> None:
    result = "hello".upper()
    assert result == "HELLO"


def test_list_length() -> None:
    items = [1, 2, 3, 4, 5]
    assert len(items) == 5


def test_dict_contains_key() -> None:
    user = {"id": 1, "email": "alice@example.com", "role": "admin"}
    assert "email" in user
    assert user["role"] == "admin"


def test_empty_list_is_falsy() -> None:
    assert not []
    assert not {}
    assert not ""
    assert not 0
    assert not None


def test_nonempty_list_is_truthy() -> None:
    assert [1]
    assert {"key": "value"}
    assert "hello"
    assert 42
```

---

## 2. Testing Custom Functions

```python
# app/utils.py
from typing import Optional

def slugify(text: str) -> str:
    """Convert a title like 'Hello World!' to a URL slug like 'hello-world'."""
    import re
    text = text.lower().strip()
    text = re.sub(r'[^\w\s-]', '', text)  # Remove non-word chars
    text = re.sub(r'[\s_]+', '-', text)   # Replace spaces/underscores with hyphens
    text = re.sub(r'-+', '-', text)        # Collapse multiple hyphens
    return text.strip('-')


def calculate_discount(price: float, discount_percent: float) -> float:
    """Apply a percentage discount to a price. discount_percent is 0-100."""
    if discount_percent < 0 or discount_percent > 100:
        raise ValueError(f"discount_percent must be 0-100, got {discount_percent}")
    return round(price * (1 - discount_percent / 100), 2)


def truncate(text: str, max_length: int, suffix: str = "...") -> str:
    """Truncate text to max_length characters, adding suffix if truncated."""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def parse_tags(raw: str, separator: str = ",") -> list[str]:
    """Parse a comma-separated tag string into a clean list."""
    return [tag.strip() for tag in raw.split(separator) if tag.strip()]
```

```python
# tests/test_utils.py
import pytest
from app.utils import slugify, calculate_discount, truncate, parse_tags


class TestSlugify:
    def test_basic_conversion(self) -> None:
        assert slugify("Hello World") == "hello-world"

    def test_removes_special_chars(self) -> None:
        assert slugify("Hello, World!") == "hello-world"

    def test_multiple_spaces_become_single_hyphen(self) -> None:
        assert slugify("Hello   World") == "hello-world"

    def test_already_lowercase(self) -> None:
        assert slugify("already lower") == "already-lower"

    def test_numbers_preserved(self) -> None:
        assert slugify("Phase 10 Testing") == "phase-10-testing"

    def test_empty_string(self) -> None:
        assert slugify("") == ""

    def test_only_special_chars(self) -> None:
        assert slugify("!!!") == ""


class TestCalculateDiscount:
    def test_ten_percent_discount(self) -> None:
        assert calculate_discount(100.0, 10) == 90.0

    def test_fifty_percent_discount(self) -> None:
        assert calculate_discount(200.0, 50) == 100.0

    def test_zero_discount(self) -> None:
        assert calculate_discount(50.0, 0) == 50.0

    def test_hundred_percent_discount(self) -> None:
        assert calculate_discount(100.0, 100) == 0.0

    def test_result_is_rounded_to_two_decimal_places(self) -> None:
        # 3.99 * 0.90 = 3.591 → should round to 3.59
        result = calculate_discount(3.99, 10)
        assert result == 3.59

    def test_negative_discount_raises_value_error(self) -> None:
        with pytest.raises(ValueError, match="must be 0-100"):
            calculate_discount(100.0, -5)

    def test_over_100_discount_raises_value_error(self) -> None:
        with pytest.raises(ValueError, match="must be 0-100"):
            calculate_discount(100.0, 101)


class TestTruncate:
    def test_short_string_unchanged(self) -> None:
        assert truncate("Hello", 10) == "Hello"

    def test_exact_length_unchanged(self) -> None:
        assert truncate("Hello", 5) == "Hello"

    def test_long_string_truncated(self) -> None:
        result = truncate("Hello World", 8)
        assert result == "Hello..."
        assert len(result) == 8

    def test_custom_suffix(self) -> None:
        assert truncate("Hello World", 7, " [more]") == " [more]"

    def test_empty_string(self) -> None:
        assert truncate("", 10) == ""


class TestParseTags:
    def test_basic_parsing(self) -> None:
        assert parse_tags("python,fastapi,testing") == ["python", "fastapi", "testing"]

    def test_strips_whitespace(self) -> None:
        assert parse_tags(" python , fastapi , testing ") == ["python", "fastapi", "testing"]

    def test_removes_empty_items(self) -> None:
        assert parse_tags("python,,fastapi") == ["python", "fastapi"]

    def test_empty_string(self) -> None:
        assert parse_tags("") == []

    def test_single_tag(self) -> None:
        assert parse_tags("python") == ["python"]

    def test_custom_separator(self) -> None:
        assert parse_tags("python|fastapi|testing", separator="|") == ["python", "fastapi", "testing"]
```

---

## 3. pytest Fixtures

Fixtures are reusable setup functions. They replace copy-pasted setup code in every test.

```python
# tests/test_fixtures_demo.py
import pytest
from typing import Generator

# ---------------------------------------------------------------------------
# Fixture scopes:
#   function (default) — runs fresh for every single test
#   class              — runs once per test class
#   module             — runs once per test module (file)
#   session            — runs once for the entire test session
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_user() -> dict:
    """A basic user dict. Created fresh for every test that uses it."""
    return {
        "id": 1,
        "email": "alice@example.com",
        "username": "alice",
        "role": "viewer",
    }


@pytest.fixture
def admin_user() -> dict:
    """An admin user. Named fixture — tests explicitly request this one."""
    return {
        "id": 2,
        "email": "admin@example.com",
        "username": "admin",
        "role": "admin",
    }


@pytest.fixture(scope="module")
def expensive_resource() -> Generator[dict, None, None]:
    """
    Simulates an expensive setup (e.g., starting a process).
    scope="module" — created once for the whole file, reused across all tests in the file.
    The yield splits setup (before) from teardown (after).
    """
    print("\n[module fixture] Setting up expensive resource")
    resource = {"connection": "open", "data": [1, 2, 3]}
    
    yield resource  # ← Tests receive this value
    
    print("\n[module fixture] Tearing down expensive resource")
    resource["connection"] = "closed"


def test_user_has_email(sample_user: dict) -> None:
    # pytest injects sample_user automatically by name matching
    assert sample_user["email"] == "alice@example.com"


def test_user_is_not_admin(sample_user: dict) -> None:
    assert sample_user["role"] != "admin"


def test_admin_can_delete(admin_user: dict) -> None:
    assert admin_user["role"] == "admin"


def test_uses_expensive_resource(expensive_resource: dict) -> None:
    assert expensive_resource["connection"] == "open"
    assert len(expensive_resource["data"]) == 3
```

---

## 4. conftest.py — Shared Fixtures

`conftest.py` is a special file that pytest automatically loads. Any fixture defined in `conftest.py` is available to all test files in the same directory and all subdirectories.

```python
# tests/conftest.py
import pytest
from typing import Generator


@pytest.fixture(scope="session")
def app_config() -> dict:
    """
    Global test configuration. scope="session" means it's created once
    for the entire test run. Good for configuration that does not change.
    """
    return {
        "database_url": "sqlite:///:memory:",
        "secret_key": "test-secret-key-not-for-production",
        "environment": "test",
    }


@pytest.fixture
def sample_post() -> dict:
    return {
        "id": 1,
        "title": "My First Post",
        "content": "Hello World",
        "author_id": 1,
        "published": True,
    }
```

---

## 5. Assertions

```python
# tests/test_assertions.py
import pytest
from pytest import approx


def test_equality() -> None:
    assert 1 + 1 == 2


def test_inequality() -> None:
    assert "hello" != "world"


def test_membership() -> None:
    roles = ["admin", "editor", "viewer"]
    assert "admin" in roles
    assert "superuser" not in roles


def test_type_checking() -> None:
    result = 42
    assert isinstance(result, int)
    assert not isinstance(result, str)


def test_none_checking() -> None:
    value = None
    assert value is None

    other = "something"
    assert other is not None


def test_float_comparison_wrong_way() -> None:
    # ❌ This can fail due to floating point precision:
    # assert 0.1 + 0.2 == 0.3  ← Often fails! 0.1 + 0.2 = 0.30000000000000004

    # ✅ Use pytest.approx() for floating point comparisons
    assert 0.1 + 0.2 == approx(0.3)
    assert 0.1 + 0.2 == approx(0.3, abs=1e-9)  # Absolute tolerance
    assert 0.1 + 0.2 == approx(0.3, rel=1e-6)  # Relative tolerance


def test_list_contents() -> None:
    result = [1, 2, 3, 4, 5]
    assert result == [1, 2, 3, 4, 5]
    assert len(result) == 5
    assert result[0] == 1
    assert result[-1] == 5


def test_dict_contents() -> None:
    user = {"id": 1, "name": "Alice", "active": True}
    assert user == {"id": 1, "name": "Alice", "active": True}
    assert user.get("id") == 1
    assert "name" in user
```

---

## 6. Testing Exceptions with pytest.raises

```python
# tests/test_exceptions.py
import pytest


def divide(a: float, b: float) -> float:
    if b == 0:
        raise ZeroDivisionError("Cannot divide by zero")
    return a / b


def parse_user_id(raw: str) -> int:
    try:
        value = int(raw)
    except ValueError:
        raise ValueError(f"'{raw}' is not a valid user ID")
    if value <= 0:
        raise ValueError(f"User ID must be positive, got {value}")
    return value


def test_divide_by_zero_raises() -> None:
    with pytest.raises(ZeroDivisionError):
        divide(10, 0)


def test_divide_by_zero_message() -> None:
    # Match against the exception message using regex
    with pytest.raises(ZeroDivisionError, match="Cannot divide by zero"):
        divide(10, 0)


def test_divide_normal_does_not_raise() -> None:
    result = divide(10, 2)
    assert result == 5.0


def test_parse_valid_id() -> None:
    assert parse_user_id("42") == 42


def test_parse_non_numeric_raises() -> None:
    with pytest.raises(ValueError, match="not a valid user ID"):
        parse_user_id("abc")


def test_parse_zero_raises() -> None:
    with pytest.raises(ValueError, match="must be positive"):
        parse_user_id("0")


def test_parse_negative_raises() -> None:
    with pytest.raises(ValueError):
        parse_user_id("-5")


def test_raises_captures_exception_for_inspection() -> None:
    # If you need to inspect the exception after it was raised:
    with pytest.raises(ValueError) as exc_info:
        parse_user_id("not-a-number")
    
    assert "not a valid user ID" in str(exc_info.value)
    assert exc_info.type is ValueError
```

---

## 7. Parametrize — Testing Multiple Inputs

```python
# tests/test_parametrize.py
import pytest
from app.utils import slugify, calculate_discount


# ✅ Test the same function with multiple inputs — no code duplication
@pytest.mark.parametrize("input_text,expected_slug", [
    ("Hello World",        "hello-world"),
    ("Hello, World!",      "hello-world"),
    ("Python FastAPI",     "python-fastapi"),
    ("  Spaces   Around  ","spaces-around"),
    ("123 Numbers",        "123-numbers"),
    ("UPPERCASE",          "uppercase"),
    ("already-slug",       "already-slug"),
])
def test_slugify_parametrized(input_text: str, expected_slug: str) -> None:
    assert slugify(input_text) == expected_slug


@pytest.mark.parametrize("price,discount,expected", [
    (100.0, 0,   100.0),
    (100.0, 10,  90.0),
    (100.0, 25,  75.0),
    (100.0, 50,  50.0),
    (100.0, 100, 0.0),
    (49.99, 20,  39.99),
    (0.0,   50,  0.0),
])
def test_discount_parametrized(price: float, discount: float, expected: float) -> None:
    result = calculate_discount(price, discount)
    assert result == pytest.approx(expected, abs=0.01)


@pytest.mark.parametrize("invalid_discount", [-1, -100, 101, 200, 1000])
def test_invalid_discounts_raise(invalid_discount: float) -> None:
    with pytest.raises(ValueError):
        calculate_discount(100.0, invalid_discount)


# Parametrize with IDs for readable test names
@pytest.mark.parametrize("email,is_valid", [
    ("user@example.com",    True),
    ("user@sub.domain.com", True),
    ("not-an-email",        False),
    ("@nodomain.com",       False),
    ("spaces in@email.com", False),
    ("",                    False),
], ids=[
    "valid-standard",
    "valid-subdomain",
    "invalid-no-at",
    "invalid-no-local",
    "invalid-spaces",
    "invalid-empty",
])
def test_email_validation_parametrized(email: str, is_valid: bool) -> None:
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    result = bool(re.match(pattern, email))
    assert result == is_valid
```

---

## 8. Mocking with unittest.mock

Mocking replaces a real dependency (database, HTTP call, file system, email sender) with a fake that you control. This is what makes unit tests "unit" tests — isolated from everything external.

```python
# tests/test_mocking.py
import pytest
from unittest.mock import Mock, MagicMock, patch, call
from typing import Optional


# ---------------------------------------------------------------------------
# The function under test — calls an external email service
# ---------------------------------------------------------------------------
def send_welcome_email(
    email: str,
    username: str,
    email_client  # Injected dependency — easy to replace in tests
) -> bool:
    """Send a welcome email. Returns True on success, False on failure."""
    try:
        email_client.send(
            to=email,
            subject=f"Welcome, {username}!",
            body=f"Thanks for joining. Your username is {username}."
        )
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Tests with Mock
# ---------------------------------------------------------------------------

def test_send_welcome_email_calls_send() -> None:
    # Arrange: create a Mock object — it records all calls made to it
    mock_client = Mock()

    # Act
    result = send_welcome_email("alice@example.com", "alice", mock_client)

    # Assert: verify the return value
    assert result is True

    # Assert: verify the mock was called with the right arguments
    mock_client.send.assert_called_once_with(
        to="alice@example.com",
        subject="Welcome, alice!",
        body="Thanks for joining. Your username is alice."
    )


def test_send_welcome_email_returns_false_on_exception() -> None:
    # Arrange: make the mock raise an exception when .send() is called
    mock_client = Mock()
    mock_client.send.side_effect = ConnectionError("SMTP server unreachable")

    # Act
    result = send_welcome_email("alice@example.com", "alice", mock_client)

    # Assert
    assert result is False


def test_mock_return_value() -> None:
    mock_db = Mock()
    # Control what the mock returns
    mock_db.get_user.return_value = {"id": 1, "email": "alice@example.com"}

    user = mock_db.get_user(user_id=1)
    assert user["email"] == "alice@example.com"
    mock_db.get_user.assert_called_once_with(user_id=1)


def test_mock_called_multiple_times() -> None:
    mock_notify = Mock()

    # Call it multiple times
    mock_notify("user1@example.com")
    mock_notify("user2@example.com")
    mock_notify("user3@example.com")

    # Verify call count
    assert mock_notify.call_count == 3

    # Verify all calls
    mock_notify.assert_any_call("user1@example.com")
    mock_notify.assert_any_call("user3@example.com")

    # Verify exact call sequence
    assert mock_notify.call_args_list == [
        call("user1@example.com"),
        call("user2@example.com"),
        call("user3@example.com"),
    ]


# ---------------------------------------------------------------------------
# patch() — replaces a name in a module's namespace
# ---------------------------------------------------------------------------

def get_current_timestamp() -> float:
    """Returns the current Unix timestamp. Hard to test without mocking time."""
    import time
    return time.time()


def format_event(name: str) -> str:
    import time
    return f"Event '{name}' at timestamp {time.time():.0f}"


def test_format_event_with_patched_time() -> None:
    # patch replaces time.time in the module where format_event calls it
    with patch("time.time", return_value=1_700_000_000.0):
        result = format_event("login")
    
    assert result == "Event 'login' at timestamp 1700000000"


# patch as a decorator (equivalent to context manager)
@patch("time.time", return_value=1_700_000_000.0)
def test_format_event_decorator_patch(mock_time: Mock) -> None:
    result = format_event("signup")
    assert "1700000000" in result
    mock_time.assert_called()  # time.time() was called


# ---------------------------------------------------------------------------
# MagicMock — Mock with magic methods (__len__, __iter__, __str__, etc.)
# ---------------------------------------------------------------------------

def test_magic_mock_len() -> None:
    mock_list = MagicMock()
    mock_list.__len__.return_value = 5

    assert len(mock_list) == 5


def test_magic_mock_iteration() -> None:
    mock_queryset = MagicMock()
    mock_queryset.__iter__.return_value = iter([
        {"id": 1, "name": "Alice"},
        {"id": 2, "name": "Bob"},
    ])

    users = list(mock_queryset)
    assert len(users) == 2
    assert users[0]["name"] == "Alice"


# ---------------------------------------------------------------------------
# Mocking database calls
# ---------------------------------------------------------------------------

def get_user_profile(user_id: int, db) -> Optional[dict]:
    """Fetch user profile from database."""
    user = db.query_one("SELECT * FROM users WHERE id = ?", user_id)
    if not user:
        return None
    return {"id": user["id"], "email": user["email"], "username": user["username"]}


def test_get_user_profile_found() -> None:
    mock_db = Mock()
    mock_db.query_one.return_value = {
        "id": 42,
        "email": "bob@example.com",
        "username": "bob",
        "password_hash": "should-not-appear-in-result"
    }

    result = get_user_profile(42, mock_db)

    assert result == {"id": 42, "email": "bob@example.com", "username": "bob"}
    # password_hash should NOT be in the result — this verifies the function filters it
    assert "password_hash" not in result


def test_get_user_profile_not_found() -> None:
    mock_db = Mock()
    mock_db.query_one.return_value = None

    result = get_user_profile(999, mock_db)

    assert result is None
    mock_db.query_one.assert_called_once_with(
        "SELECT * FROM users WHERE id = ?", 999
    )
```

---

## Quick Reference

| Assertion | What It Checks |
|---|---|
| `assert x == y` | Equality |
| `assert x != y` | Inequality |
| `assert x in y` | Membership |
| `assert x is None` | None check |
| `assert isinstance(x, T)` | Type check |
| `pytest.raises(ExcType)` | Exception raised |
| `pytest.approx(value)` | Float equality |
| `mock.assert_called_once_with(...)` | Mock call verification |
| `mock.assert_any_call(...)` | Mock was called at least once with these args |
| `mock.call_count` | Number of times mock was called |
