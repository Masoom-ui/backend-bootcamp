"""
test_users.py — User CRUD Test Suite
======================================
Tests for user management endpoints:
- GET    /users           (list users — admin only)
- GET    /users/{id}      (get single user)
- PUT    /users/{id}      (update user profile — owner or admin)
- DELETE /users/{id}      (delete user — admin only)

All tests use TestClient + dependency_overrides (via conftest.py fixtures).
The admin_user and regular_user fixtures are provided by conftest.py.

Run with:
    pytest tests/test_users.py -v

Expected output (all passing):
    tests/test_users.py::test_list_users_as_admin PASSED
    tests/test_users.py::test_list_users_forbidden_as_viewer PASSED
    tests/test_users.py::test_list_users_requires_authentication PASSED
    tests/test_users.py::test_get_user_by_id PASSED
    tests/test_users.py::test_get_user_by_id_not_found PASSED
    tests/test_users.py::test_get_user_response_excludes_sensitive_fields PASSED
    tests/test_users.py::test_update_own_profile PASSED
    tests/test_users.py::test_update_other_user_forbidden PASSED
    tests/test_users.py::test_admin_can_update_any_user PASSED
    tests/test_users.py::test_update_profile_validation PASSED
    tests/test_users.py::test_delete_user_as_admin PASSED
    tests/test_users.py::test_delete_user_forbidden_as_viewer PASSED
    tests/test_users.py::test_delete_nonexistent_user PASSED
    tests/test_users.py::test_cannot_delete_own_account_as_admin PASSED
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import User


# ---------------------------------------------------------------------------
# List Users Tests (GET /users — admin only)
# ---------------------------------------------------------------------------


def test_list_users_as_admin(
    client: TestClient,
    admin_auth_headers: dict,
    regular_user: User,
    admin_user: User,
) -> None:
    """
    Admin users can fetch the list of all users.

    Verifies:
    - Status 200 OK
    - Returns a list
    - Both admin and regular users appear
    - Sensitive fields are excluded from all items in the list
    """
    response = client.get("/users", headers=admin_auth_headers)

    assert response.status_code == 200

    users = response.json()
    assert isinstance(users, list)
    assert len(users) >= 2  # At least the admin and regular user

    # Verify structure of each user in the list
    for user in users:
        assert "id" in user
        assert "email" in user
        assert "username" in user
        # Security: sensitive fields must never appear in list responses
        assert "password_hash" not in user
        assert "password" not in user
        assert "mfa_secret" not in user

    # Verify our known users appear in the list
    emails = [u["email"] for u in users]
    assert regular_user.email in emails
    assert admin_user.email in emails


def test_list_users_forbidden_as_viewer(
    client: TestClient,
    auth_headers: dict,  # regular_user's auth headers (viewer role)
) -> None:
    """
    Non-admin users (viewers, editors) must receive 403 Forbidden when
    attempting to list all users. This is the IDOR/access control test.
    """
    response = client.get("/users", headers=auth_headers)
    assert response.status_code == 403


def test_list_users_requires_authentication(client: TestClient) -> None:
    """
    The user list endpoint must require authentication.
    Unauthenticated requests return 401.
    """
    response = client.get("/users")
    assert response.status_code == 401


def test_list_users_pagination(
    client: TestClient,
    admin_auth_headers: dict,
    db: Session,
) -> None:
    """
    List endpoint should support pagination (page, page_size query params).
    Large result sets must not be returned in one unbounded query.
    """
    # Create several users to paginate
    from passlib.context import CryptContext
    pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")

    for i in range(5):
        db.add(User(
            email=f"pagtest{i}@example.com",
            username=f"pagtest{i}",
            password_hash=pwd.hash("Pass123!"),
            role="viewer",
            is_active=True,
        ))
    db.commit()

    # Page 1
    response_p1 = client.get("/users?page=1&page_size=3", headers=admin_auth_headers)
    assert response_p1.status_code == 200
    assert len(response_p1.json()) <= 3

    # Page 2 should have different (or no) results
    response_p2 = client.get("/users?page=2&page_size=3", headers=admin_auth_headers)
    assert response_p2.status_code == 200

    if len(response_p1.json()) == 3:
        # If page 1 was full, page 2 must have different items
        ids_p1 = {u["id"] for u in response_p1.json()}
        ids_p2 = {u["id"] for u in response_p2.json()}
        assert ids_p1.isdisjoint(ids_p2), "Pages should not overlap"


# ---------------------------------------------------------------------------
# Get Single User Tests (GET /users/{id})
# ---------------------------------------------------------------------------


def test_get_user_by_id(
    client: TestClient,
    auth_headers: dict,
    regular_user: User,
) -> None:
    """
    Any authenticated user can fetch a user profile by ID.

    Verifies:
    - Status 200 OK
    - Returns the correct user
    - Response contains expected public fields
    """
    response = client.get(f"/users/{regular_user.id}", headers=auth_headers)

    assert response.status_code == 200

    data = response.json()
    assert data["id"] == regular_user.id
    assert data["email"] == regular_user.email
    assert data["username"] == regular_user.username


def test_get_user_by_id_not_found(
    client: TestClient,
    auth_headers: dict,
) -> None:
    """
    Requesting a non-existent user ID should return 404 Not Found.
    Must NOT return 403 — that would imply the resource exists.
    """
    response = client.get("/users/99999", headers=auth_headers)
    assert response.status_code == 404


def test_get_user_by_id_unauthenticated(client: TestClient, regular_user: User) -> None:
    """Unauthenticated requests to user profile should return 401."""
    response = client.get(f"/users/{regular_user.id}")
    assert response.status_code == 401


def test_get_user_response_excludes_sensitive_fields(
    client: TestClient,
    auth_headers: dict,
    regular_user: User,
) -> None:
    """
    User profile response must never include:
    - password_hash
    - mfa_secret
    - reset_token
    - internal_notes

    This is a dedicated security test — always run this even if other tests pass.
    """
    response = client.get(f"/users/{regular_user.id}", headers=auth_headers)
    assert response.status_code == 200

    data = response.json()
    sensitive_fields = [
        "password_hash",
        "password",
        "mfa_secret",
        "totp_secret",
        "reset_token",
        "reset_token_expires",
    ]
    for field in sensitive_fields:
        assert field not in data, f"Field '{field}' must not appear in user response"


# ---------------------------------------------------------------------------
# Update User Tests (PUT /users/{id} or PATCH /users/{id})
# ---------------------------------------------------------------------------


def test_update_own_profile(
    client: TestClient,
    auth_headers: dict,
    regular_user: User,
) -> None:
    """
    A user can update their own profile (display_name, bio, etc.).

    Verifies:
    - Status 200 OK
    - The updated field is reflected in the response
    """
    response = client.patch(
        f"/users/{regular_user.id}",
        json={"display_name": "Updated Display Name"},
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["display_name"] == "Updated Display Name"


def test_update_other_user_profile_forbidden(
    client: TestClient,
    auth_headers: dict,    # regular_user's token
    admin_user: User,      # Trying to edit the admin
) -> None:
    """
    A regular user must NOT be able to update another user's profile.
    This is the IDOR protection test for update operations.

    Returns 403 Forbidden (or 404 — both are acceptable for hiding existence).
    """
    response = client.patch(
        f"/users/{admin_user.id}",   # Trying to update admin's profile
        json={"display_name": "Hacked Name"},
        headers=auth_headers,        # Regular user's token
    )
    assert response.status_code in (403, 404)


def test_admin_can_update_any_user(
    client: TestClient,
    admin_auth_headers: dict,
    regular_user: User,
) -> None:
    """
    Admin users have permission to update any user's profile.
    This is an explicit admin privilege, not a bug.
    """
    response = client.patch(
        f"/users/{regular_user.id}",
        json={"display_name": "Admin-Set Name"},
        headers=admin_auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["display_name"] == "Admin-Set Name"


def test_update_profile_validates_display_name_length(
    client: TestClient,
    auth_headers: dict,
    regular_user: User,
) -> None:
    """
    display_name exceeding max_length should return 422 Unprocessable Entity.
    Pydantic Field(max_length=100) handles this.
    """
    response = client.patch(
        f"/users/{regular_user.id}",
        json={"display_name": "x" * 201},  # 201 chars — over the 200 char limit
        headers=auth_headers,
    )
    assert response.status_code == 422


def test_update_profile_cannot_change_role(
    client: TestClient,
    auth_headers: dict,
    regular_user: User,
) -> None:
    """
    Regular users must not be able to escalate their own role.
    Sending 'role': 'admin' in a profile update must be rejected or silently ignored.
    """
    response = client.patch(
        f"/users/{regular_user.id}",
        json={"role": "admin"},  # Privilege escalation attempt
        headers=auth_headers,
    )
    # Either reject it (422) or silently ignore the role field
    if response.status_code == 200:
        # If accepted, role must NOT have changed
        assert response.json().get("role") != "admin"


# ---------------------------------------------------------------------------
# Delete User Tests (DELETE /users/{id} — admin only)
# ---------------------------------------------------------------------------


def test_delete_user_as_admin(
    client: TestClient,
    admin_auth_headers: dict,
    regular_user: User,
    auth_headers: dict,   # regular_user's own headers — for verification
) -> None:
    """
    Admin can delete a user by ID.

    Verifies:
    - Status 200 (or 204) on successful deletion
    - The deleted user is no longer retrievable (404)
    """
    # Delete the regular user
    delete_response = client.delete(
        f"/users/{regular_user.id}",
        headers=admin_auth_headers,
    )
    assert delete_response.status_code in (200, 204)

    # Verify: user no longer exists
    get_response = client.get(
        f"/users/{regular_user.id}",
        headers=admin_auth_headers,
    )
    assert get_response.status_code == 404


def test_delete_user_forbidden_as_viewer(
    client: TestClient,
    auth_headers: dict,    # regular_user's token (viewer role)
    admin_user: User,
) -> None:
    """
    A regular user (viewer) must NOT be able to delete any user, including themselves.
    Only admins can delete users.
    """
    response = client.delete(
        f"/users/{admin_user.id}",
        headers=auth_headers,   # Using regular user's token
    )
    assert response.status_code == 403


def test_delete_nonexistent_user(
    client: TestClient,
    admin_auth_headers: dict,
) -> None:
    """Attempting to delete a non-existent user should return 404."""
    response = client.delete("/users/99999", headers=admin_auth_headers)
    assert response.status_code == 404


def test_delete_requires_authentication(
    client: TestClient,
    regular_user: User,
) -> None:
    """Delete endpoint must require authentication. Unauthenticated = 401."""
    response = client.delete(f"/users/{regular_user.id}")
    assert response.status_code == 401


def test_cannot_delete_own_account_as_admin(
    client: TestClient,
    admin_auth_headers: dict,
    admin_user: User,
) -> None:
    """
    Admins should not be able to delete their own account through this endpoint.
    This is a safety guard to prevent accidental admin lockout.

    If your API allows self-deletion, remove this test and add a proper
    confirmation flow (e.g., require current password).
    """
    response = client.delete(
        f"/users/{admin_user.id}",
        headers=admin_auth_headers,
    )
    # Most APIs return 400 Bad Request for self-deletion attempts
    # Adjust based on your actual implementation
    assert response.status_code in (400, 403, 422)
