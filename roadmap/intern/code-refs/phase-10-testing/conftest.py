"""
conftest.py — Shared Test Fixtures for FastAPI
================================================
This file is automatically loaded by pytest for all tests in this directory
and all subdirectories.

Fixtures defined here are available to every test without importing.

Architecture:
- db          : SQLite in-memory session (function scope — fresh per test)
- client      : TestClient with db dependency injected
- async_client: AsyncClient for async endpoint tests
- admin_user  : Admin user ORM object persisted to DB
- regular_user: Regular viewer ORM object persisted to DB
- auth_headers: Authorization header dict for the regular_user
- admin_auth_headers: Authorization header dict for the admin_user

Usage in tests:
    def test_example(client, auth_headers):
        response = client.get("/me", headers=auth_headers)
        assert response.status_code == 200
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator, Generator
from typing import Any

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient
from passlib.context import CryptContext
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

# ---------------------------------------------------------------------------
# Import your app's modules here — adjust these paths to match your project
# ---------------------------------------------------------------------------
from app.database import get_db
from app.main import app
from app.models import Base, User

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

TEST_DATABASE_URL = "sqlite:///:memory:"
REGULAR_USER_PASSWORD = "RegularPass123!"
ADMIN_USER_PASSWORD = "AdminPass456!"

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ---------------------------------------------------------------------------
# Database Engine
# ---------------------------------------------------------------------------

# SQLite in-memory database — fast, no external process required.
# check_same_thread=False is required for SQLite when used with SQLAlchemy
# across multiple threads (which TestClient may use internally).
engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,  # Set to True to see all SQL statements during debugging
)

# Enable foreign key enforcement in SQLite (disabled by default)
@event.listens_for(engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection: Any, connection_record: Any) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


# ---------------------------------------------------------------------------
# Core Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="function")
def db() -> Generator[Session, None, None]:
    """
    Provides a clean SQLAlchemy Session for each test.

    Scope: function — a fresh database is created for every test.
    Tables are created before each test and dropped after.

    This gives each test a completely isolated state. No test can accidentally
    affect another through shared database state.

    Yield: SQLAlchemy Session object
    """
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db: Session) -> Generator[TestClient, None, None]:
    """
    Provides a TestClient with the database dependency overridden to use the test DB.

    The dependency_overrides mechanism replaces the real get_db() function with
    one that returns our test session. No production code is changed.

    Scope: function — new client per test (tied to the db fixture).

    Yield: fastapi.testclient.TestClient
    """
    def override_get_db() -> Generator[Session, None, None]:
        # yield the already-created test session
        yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app, raise_server_exceptions=True) as test_client:
        yield test_client

    # Always clean up overrides after each test
    app.dependency_overrides.clear()


@pytest_asyncio.fixture(scope="function")
async def async_client(db: Session) -> AsyncGenerator[AsyncClient, None]:
    """
    Provides an AsyncClient for testing async endpoints.

    Use this instead of `client` when testing async route handlers or
    when you need features of httpx.AsyncClient (streaming, WebSockets, etc.).

    Scope: function.

    Yield: httpx.AsyncClient
    """
    def override_get_db() -> Generator[Session, None, None]:
        yield db

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# User Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="function")
def regular_user(db: Session) -> User:
    """
    Creates and persists a standard viewer-role user for use in tests.

    The password is REGULAR_USER_PASSWORD (defined at the top of this file).
    Use the auth_headers fixture to get the Authorization header for this user.

    Scope: function — created fresh per test.

    Yield: User ORM model instance
    """
    user = User(
        email="regular@example.com",
        username="regularuser",
        display_name="Regular User",
        password_hash=pwd_context.hash(REGULAR_USER_PASSWORD),
        role="viewer",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture(scope="function")
def admin_user(db: Session) -> User:
    """
    Creates and persists an admin-role user for use in tests.

    The password is ADMIN_USER_PASSWORD (defined at the top of this file).
    Use the admin_auth_headers fixture to get the Authorization header.

    Scope: function — created fresh per test.

    Yield: User ORM model instance
    """
    user = User(
        email="admin@example.com",
        username="adminuser",
        display_name="Admin User",
        password_hash=pwd_context.hash(ADMIN_USER_PASSWORD),
        role="admin",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture(scope="function")
def inactive_user(db: Session) -> User:
    """
    Creates and persists a deactivated user.
    Useful for testing that inactive users cannot authenticate.
    """
    user = User(
        email="inactive@example.com",
        username="inactiveuser",
        display_name="Inactive User",
        password_hash=pwd_context.hash("SomePass123!"),
        role="viewer",
        is_active=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


# ---------------------------------------------------------------------------
# Authentication Header Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="function")
def auth_headers(client: TestClient, regular_user: User) -> dict[str, str]:
    """
    Returns Authorization headers for the regular_user.

    Performs a login request to obtain a fresh JWT token.
    Use these headers in any request that requires authentication:

        def test_example(client, auth_headers):
            response = client.get("/auth/me", headers=auth_headers)

    Scope: function — fresh token per test.

    Returns: {"Authorization": "Bearer <token>"}
    """
    response = client.post(
        "/auth/login",
        data={
            "username": regular_user.email,
            "password": REGULAR_USER_PASSWORD,
        },
    )
    assert response.status_code == 200, (
        f"Failed to log in as regular_user. Status: {response.status_code}, "
        f"Body: {response.text}"
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="function")
def admin_auth_headers(client: TestClient, admin_user: User) -> dict[str, str]:
    """
    Returns Authorization headers for the admin_user.

    Use for testing admin-only endpoints:

        def test_example(client, admin_auth_headers):
            response = client.delete("/admin/users/1", headers=admin_auth_headers)

    Scope: function — fresh token per test.

    Returns: {"Authorization": "Bearer <token>"}
    """
    response = client.post(
        "/auth/login",
        data={
            "username": admin_user.email,
            "password": ADMIN_USER_PASSWORD,
        },
    )
    assert response.status_code == 200, (
        f"Failed to log in as admin_user. Status: {response.status_code}, "
        f"Body: {response.text}"
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="function")
def expired_auth_headers() -> dict[str, str]:
    """
    Returns headers with a known-expired JWT token.
    Use this to test that your endpoints correctly reject expired tokens.
    
    This is a hardcoded expired token (expires 2020-01-01) — safe to commit.
    """
    # A real expired JWT token (expired 2020-01-01T00:00:00Z)
    # Header: {"alg":"HS256","typ":"JWT"}
    # Payload: {"sub":"1","exp":1577836800,"iat":1577836800}
    expired_token = (
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
        "eyJzdWIiOiIxIiwiZXhwIjoxNTc3ODM2ODAwLCJpYXQiOjE1Nzc4MzY4MDB9."
        "signature_here"
    )
    return {"Authorization": f"Bearer {expired_token}"}


# ---------------------------------------------------------------------------
# Async Event Loop (required for pytest-asyncio with session scope)
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def event_loop():
    """
    Override the default event loop to use session scope.
    Required when using session-scoped async fixtures.
    """
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()
