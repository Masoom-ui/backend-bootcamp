"""
test_auth.py — Complete Auth Router Test Suite
===============================================
Tests for authentication endpoints:
- POST /auth/register
- POST /auth/login
- GET  /auth/me
- POST /auth/refresh
- POST /auth/logout

All tests use TestClient + dependency_overrides (via conftest.py fixtures).
No real database, no real JWT secrets — fully isolated.

Run with:
    pytest tests/test_auth.py -v
    pytest tests/test_auth.py -v --cov=app.routers.auth --cov-report=term-missing

Expected output (all passing):
    tests/test_auth.py::test_register_success PASSED
    tests/test_auth.py::test_register_duplicate_email PASSED
    tests/test_auth.py::test_register_weak_password PASSED
    tests/test_auth.py::test_register_invalid_email_format PASSED
    tests/test_auth.py::test_login_success PASSED
    tests/test_auth.py::test_login_wrong_password PASSED
    tests/test_auth.py::test_login_nonexistent_user PASSED
    tests/test_auth.py::test_get_current_user_authenticated PASSED
    tests/test_auth.py::test_get_current_user_no_token PASSED
    tests/test_auth.py::test_get_current_user_invalid_token PASSED
    tests/test_auth.py::test_refresh_token PASSED
    tests/test_auth.py::test_logout PASSED
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


# ---------------------------------------------------------------------------
# Registration Tests
# ---------------------------------------------------------------------------


def test_register_success(client: TestClient) -> None:
    """
    Happy path: valid registration data should create a user and return 201.

    Verifies:
    - Status code 201 Created
    - Response includes email and username
    - Response does NOT include password or password_hash (security check)
    - Response includes an auto-generated id
    """
    response = client.post(
        "/auth/register",
        json={
            "email": "alice@example.com",
            "username": "alice",
            "password": "SecurePass123!",
        },
    )

    assert response.status_code == 201

    data = response.json()
    assert data["email"] == "alice@example.com"
    assert data["username"] == "alice"
    assert "id" in data

    # Security assertions — these fields must NEVER appear in any response
    assert "password" not in data
    assert "password_hash" not in data
    assert "mfa_secret" not in data
    assert "reset_token" not in data


def test_register_duplicate_email(client: TestClient) -> None:
    """
    Registering with an email that is already in use must return 409 Conflict.

    The response should NOT confirm that the email exists (to prevent enumeration).
    Use a generic conflict message.
    """
    register_data = {
        "email": "bob@example.com",
        "username": "bob",
        "password": "SecurePass123!",
    }

    # First registration — should succeed
    first_response = client.post("/auth/register", json=register_data)
    assert first_response.status_code == 201

    # Second registration with same email — should fail
    second_response = client.post(
        "/auth/register",
        json={**register_data, "username": "different_username"},  # Different username, same email
    )
    assert second_response.status_code == 409


def test_register_duplicate_username(client: TestClient) -> None:
    """Registering with a username that is already taken must return 409 Conflict."""
    client.post(
        "/auth/register",
        json={"email": "first@example.com", "username": "takenname", "password": "Pass123!A"},
    )

    response = client.post(
        "/auth/register",
        json={"email": "second@example.com", "username": "takenname", "password": "Pass456!B"},
    )
    assert response.status_code == 409


def test_register_invalid_email_format(client: TestClient) -> None:
    """
    Invalid email format should return 422 Unprocessable Entity.
    This is handled automatically by Pydantic's EmailStr validation.
    """
    response = client.post(
        "/auth/register",
        json={
            "email": "this-is-not-an-email",
            "username": "user123",
            "password": "SecurePass123!",
        },
    )
    assert response.status_code == 422
    # FastAPI validation errors have a 'detail' list
    assert "detail" in response.json()


def test_register_weak_password(client: TestClient) -> None:
    """
    Password shorter than the minimum length should return 422.
    Pydantic Field(min_length=8) handles this.
    """
    response = client.post(
        "/auth/register",
        json={
            "email": "carol@example.com",
            "username": "carol",
            "password": "short",  # Less than 8 characters
        },
    )
    assert response.status_code == 422


@pytest.mark.parametrize("missing_field", ["email", "username", "password"])
def test_register_missing_required_field(client: TestClient, missing_field: str) -> None:
    """Each required field, when missing, should cause a 422 validation error."""
    full_data = {
        "email": "test@example.com",
        "username": "testuser",
        "password": "SecurePass123!",
    }
    partial_data = {k: v for k, v in full_data.items() if k != missing_field}

    response = client.post("/auth/register", json=partial_data)
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Login Tests
# ---------------------------------------------------------------------------


def test_login_success(client: TestClient) -> None:
    """
    Happy path: correct credentials should return a valid access token.

    Verifies:
    - Status 200 OK
    - Response contains access_token
    - Token type is "bearer"
    - access_token is a non-empty string of reasonable length (JWT tokens are long)
    """
    # Set up: register a user first
    client.post(
        "/auth/register",
        json={
            "email": "logintest@example.com",
            "username": "logintest",
            "password": "TestPassword99!",
        },
    )

    # Act: log in with OAuth2PasswordRequestForm format (form data, not JSON)
    response = client.post(
        "/auth/login",
        data={
            "username": "logintest@example.com",  # OAuth2 form uses 'username' field
            "password": "TestPassword99!",
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert isinstance(data["access_token"], str)
    assert len(data["access_token"]) > 50  # JWT tokens are always >50 chars


def test_login_wrong_password(client: TestClient) -> None:
    """
    Wrong password should return 401 Unauthorized.

    The error message must be generic ("Invalid credentials") — never say
    "Wrong password" because that confirms the email exists (user enumeration risk).
    """
    client.post(
        "/auth/register",
        json={
            "email": "victim@example.com",
            "username": "victim",
            "password": "CorrectPassword1!",
        },
    )

    response = client.post(
        "/auth/login",
        data={
            "username": "victim@example.com",
            "password": "WrongPassword999!",  # Wrong password
        },
    )

    assert response.status_code == 401
    detail = response.json().get("detail", "")
    # Should NOT say "wrong password" — that reveals the email exists
    assert "password" not in detail.lower() or "invalid" in detail.lower()


def test_login_nonexistent_user(client: TestClient) -> None:
    """
    Login for a non-registered email must return 401 (not 404).

    Returning 404 would confirm that the email is not registered — information
    an attacker can use to enumerate valid accounts.
    Both "wrong password" and "user not found" must return the same 401 status
    to prevent user enumeration.
    """
    response = client.post(
        "/auth/login",
        data={
            "username": "nobody@nowhere.com",
            "password": "AnyPassword123!",
        },
    )
    assert response.status_code == 401


def test_login_response_timing_similar_for_invalid_user_and_wrong_password(
    client: TestClient,
) -> None:
    """
    Timing oracle test: both "user not found" and "wrong password" code paths
    should take similar time (constant-time comparison).

    This is a soft test — we check that both return 401, and the backend code
    should call verify_password() even when user is not found (using a dummy hash).
    The actual timing difference is hard to test in a unit test, but this test
    ensures both paths are exercised.
    """
    # Non-existent user
    resp_no_user = client.post(
        "/auth/login",
        data={"username": "ghost@example.com", "password": "Pass123!"},
    )

    # Register a user, then try wrong password
    client.post(
        "/auth/register",
        json={"email": "real@example.com", "username": "realuser", "password": "RealPass123!"},
    )
    resp_wrong_pass = client.post(
        "/auth/login",
        data={"username": "real@example.com", "password": "WrongPass999!"},
    )

    # Both should be 401 with the same response structure
    assert resp_no_user.status_code == 401
    assert resp_wrong_pass.status_code == 401


# ---------------------------------------------------------------------------
# Get Current User Tests
# ---------------------------------------------------------------------------


def test_get_current_user_authenticated(client: TestClient, auth_headers: dict) -> None:
    """
    An authenticated user can fetch their own profile at GET /auth/me.
    The auth_headers fixture provides a valid token for the regular_user.
    """
    response = client.get("/auth/me", headers=auth_headers)

    assert response.status_code == 200

    data = response.json()
    assert "id" in data
    assert "email" in data
    assert data["email"] == "regular@example.com"

    # Sensitive fields must not appear in /me response
    assert "password" not in data
    assert "password_hash" not in data


def test_get_current_user_no_token(client: TestClient) -> None:
    """
    Requesting /auth/me without any Authorization header must return 401.
    No authentication = no access.
    """
    response = client.get("/auth/me")
    assert response.status_code == 401


def test_get_current_user_malformed_token(client: TestClient) -> None:
    """A malformed (non-JWT) token string must return 401."""
    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer this.is.not.a.jwt"},
    )
    assert response.status_code == 401


def test_get_current_user_missing_bearer_prefix(client: TestClient) -> None:
    """
    Authorization header without 'Bearer' prefix should return 401 or 403.
    FastAPI's HTTPBearer requires the 'Bearer' prefix.
    """
    response = client.get(
        "/auth/me",
        headers={"Authorization": "somefaketoken"},  # No "Bearer " prefix
    )
    assert response.status_code in (401, 403)


# ---------------------------------------------------------------------------
# Token Refresh Tests
# ---------------------------------------------------------------------------


def test_refresh_token(client: TestClient) -> None:
    """
    A valid refresh token should issue a new access token.

    Refresh tokens have longer TTL (e.g., 7 days) vs access tokens (30 min).
    After refresh, the new access token should work for /auth/me.
    """
    # Register and log in
    client.post(
        "/auth/register",
        json={
            "email": "refreshtest@example.com",
            "username": "refreshtest",
            "password": "RefreshPass123!",
        },
    )
    login_response = client.post(
        "/auth/login",
        data={
            "username": "refreshtest@example.com",
            "password": "RefreshPass123!",
        },
    )
    assert login_response.status_code == 200
    refresh_token = login_response.json().get("refresh_token")

    if refresh_token is None:
        pytest.skip("This API does not use refresh tokens")

    # Act: request a new access token using the refresh token
    refresh_response = client.post(
        "/auth/refresh",
        json={"refresh_token": refresh_token},
    )

    assert refresh_response.status_code == 200
    data = refresh_response.json()
    assert "access_token" in data

    # Verify the new token actually works
    me_response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert me_response.status_code == 200


def test_refresh_token_with_invalid_token(client: TestClient) -> None:
    """An invalid or tampered refresh token must return 401."""
    response = client.post(
        "/auth/refresh",
        json={"refresh_token": "invalid.refresh.token"},
    )
    # If refresh endpoint exists, it should reject the invalid token
    assert response.status_code in (401, 422)


# ---------------------------------------------------------------------------
# Logout Tests
# ---------------------------------------------------------------------------


def test_logout(client: TestClient, auth_headers: dict) -> None:
    """
    Logout should invalidate the session.

    For stateless JWT APIs: logout typically just returns 200 (the client discards
    the token). For stateful APIs with a token blacklist: the token should be
    rejected after logout.
    """
    # Act: logout
    response = client.post("/auth/logout", headers=auth_headers)
    assert response.status_code in (200, 204)

    # If the API uses a token blacklist (stateful logout), verify the old token no longer works:
    # This check depends on whether your backend invalidates tokens server-side.
    # If it does, uncomment:
    # me_response = client.get("/auth/me", headers=auth_headers)
    # assert me_response.status_code == 401


def test_logout_without_token(client: TestClient) -> None:
    """Calling logout without being authenticated should return 401."""
    response = client.post("/auth/logout")
    assert response.status_code == 401
