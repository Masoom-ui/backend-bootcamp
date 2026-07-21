"""
locustfile.py — Load Test Definition
======================================
Load tests for the FastAPI backend API.

User behaviors modeled:
- LoginUser     : POST /auth/login (most critical — auth gateway)
- GetUsers      : GET /users (read-heavy workload)
- CreatePost    : POST /posts (write workload)
- BrowseContent : GET /posts + GET /posts/{id} (read sequence)

Task weights simulate realistic traffic patterns:
- Browse content is the most common action (~50% of traffic)
- Read users is common (~30% of traffic)
- Login happens less frequently (~15%)
- Creating posts is infrequent (~5%)

Running:
    # Start with web UI (recommended for initial testing)
    locust -f locustfile.py --host=http://localhost:8000

    # Headless for CI
    locust -f locustfile.py --host=http://localhost:8000 \
      --headless --users 50 --spawn-rate 5 --run-time 60s \
      --html=report.html --csv=results

    # Then open: report.html in your browser

Interpreting results:
    - p50 (median): half your users experience this latency
    - p95: 95% of users experience <= this latency (use this for SLA)
    - p99: tail latency — your worst 1% of requests
    - RPS: requests per second — throughput at this load level
    - Failures: any non-2xx response counts as a failure

Target SLOs (Service Level Objectives) to aim for:
    - Login p95 < 500ms
    - GET /users p95 < 200ms
    - POST /posts p95 < 300ms
    - Failure rate < 0.1% under 100 concurrent users
"""

from __future__ import annotations

import json
import random
from typing import Optional

from locust import HttpUser, SequentialTaskSet, TaskSet, between, events, task
from locust.exception import StopUser


# ---------------------------------------------------------------------------
# Shared test data
# ---------------------------------------------------------------------------

# These users must exist in your test/staging environment before running load tests.
# Adjust email/password to match your test user pool.
TEST_USERS = [
    {"email": "loadtest1@example.com", "password": "LoadTest123!"},
    {"email": "loadtest2@example.com", "password": "LoadTest123!"},
    {"email": "loadtest3@example.com", "password": "LoadTest123!"},
    {"email": "loadtest4@example.com", "password": "LoadTest123!"},
    {"email": "loadtest5@example.com", "password": "LoadTest123!"},
]

SAMPLE_POSTS = [
    {"title": "Introduction to FastAPI", "content": "FastAPI is a modern web framework..."},
    {"title": "Python Type Hints Guide", "content": "Type hints make code more readable..."},
    {"title": "SQLAlchemy Best Practices", "content": "When using SQLAlchemy in production..."},
    {"title": "Testing with pytest", "content": "Pytest makes testing Python code easy..."},
    {"title": "Docker for Developers", "content": "Containerization simplifies deployment..."},
]


# ---------------------------------------------------------------------------
# Authenticated User — Base class with login lifecycle
# ---------------------------------------------------------------------------


class AuthenticatedUser(HttpUser):
    """
    Base class for all load test users.

    on_start(): logs in and stores the JWT token
    on_stop():  logs out

    All subclasses inherit the token and use it for authenticated requests.
    """

    # Wait time between tasks: 1-3 seconds (simulates human browsing pace)
    # Reduce this to 0.1-0.5 for aggressive load testing
    wait_time = between(1, 3)

    token: Optional[str] = None
    user_email: Optional[str] = None

    def on_start(self) -> None:
        """
        Called once when a simulated user starts.
        Picks a random user from TEST_USERS and logs in.
        """
        user = random.choice(TEST_USERS)
        self.user_email = user["email"]

        response = self.client.post(
            "/auth/login",
            data={
                "username": user["email"],
                "password": user["password"],
            },
            name="/auth/login [on_start]",  # Named separately to not skew login task stats
        )

        if response.status_code == 200:
            self.token = response.json().get("access_token")
        else:
            # If login fails, this user cannot proceed — stop this virtual user
            print(f"[WARN] Login failed for {user['email']}: {response.status_code}")
            raise StopUser()

    def on_stop(self) -> None:
        """Called when a simulated user stops. Log out cleanly."""
        if self.token:
            self.client.post(
                "/auth/logout",
                headers=self._auth_headers(),
                name="/auth/logout [on_stop]",
            )

    def _auth_headers(self) -> dict:
        """Helper: returns Authorization headers for authenticated requests."""
        return {"Authorization": f"Bearer {self.token}"} if self.token else {}


# ---------------------------------------------------------------------------
# LoginUser — Tests the authentication flow under load
# ---------------------------------------------------------------------------


class LoginUser(HttpUser):
    """
    Simulates users who repeatedly log in.

    This models:
    - Password managers auto-logging in
    - Mobile apps re-authenticating after token expiry
    - Bots probing for weak passwords (this is also a rate limiting test)

    The login endpoint is the most security-sensitive — it should:
    - Handle high concurrency without errors
    - Respond consistently (no degradation under load)
    - Rate limit at ~5 req/min per IP (may cause failures in this test — that's expected)
    """

    wait_time = between(2, 5)

    @task
    def login_and_logout(self) -> None:
        """POST /auth/login followed by POST /auth/logout."""
        user = random.choice(TEST_USERS)

        # Login
        with self.client.post(
            "/auth/login",
            data={"username": user["email"], "password": user["password"]},
            catch_response=True,
        ) as response:
            if response.status_code == 200:
                token = response.json().get("access_token")
                response.success()
            elif response.status_code == 429:
                # Rate limit hit — this is expected behavior, not a failure
                response.success()
                return
            else:
                response.failure(f"Login failed with {response.status_code}")
                return

        # Logout
        self.client.post(
            "/auth/logout",
            headers={"Authorization": f"Bearer {token}"},
        )

    @task(2)  # Weight 2 = runs twice as often as login_and_logout
    def register_new_user(self) -> None:
        """POST /auth/register — creates new accounts."""
        import uuid
        unique_id = uuid.uuid4().hex[:8]

        with self.client.post(
            "/auth/register",
            json={
                "email": f"loadtest_{unique_id}@example.com",
                "username": f"load_{unique_id}",
                "password": "LoadTest123!",
            },
            catch_response=True,
        ) as response:
            if response.status_code in (200, 201):
                response.success()
            elif response.status_code == 409:
                # Conflict (duplicate) is acceptable in load tests
                response.success()
            else:
                response.failure(f"Register failed: {response.status_code}")


# ---------------------------------------------------------------------------
# GetUsers — Read-heavy workload
# ---------------------------------------------------------------------------


class GetUsers(AuthenticatedUser):
    """
    Simulates users browsing the user directory.
    Models a read-heavy, authenticated workload.
    """

    @task(5)  # Weight 5 — most common action
    def list_users(self) -> None:
        """GET /users — list all users with pagination."""
        page = random.randint(1, 3)
        page_size = random.choice([10, 20, 50])

        with self.client.get(
            f"/users?page={page}&page_size={page_size}",
            headers=self._auth_headers(),
            catch_response=True,
            name="/users?page=[page]&page_size=[size]",  # Group in stats
        ) as response:
            if response.status_code == 200:
                users = response.json()
                if not isinstance(users, list):
                    response.failure("Expected list response")
                else:
                    response.success()
            elif response.status_code == 403:
                # Viewer role can't list users — not a load test failure
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    @task(3)  # Weight 3
    def get_specific_user(self) -> None:
        """GET /users/{id} — fetch a specific user profile."""
        user_id = random.randint(1, 10)  # Adjust range to your test data

        with self.client.get(
            f"/users/{user_id}",
            headers=self._auth_headers(),
            catch_response=True,
            name="/users/[id]",
        ) as response:
            if response.status_code in (200, 404):
                response.success()  # Both are valid outcomes
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    @task(1)
    def get_own_profile(self) -> None:
        """GET /auth/me — fetch own profile."""
        with self.client.get(
            "/auth/me",
            headers=self._auth_headers(),
            catch_response=True,
        ) as response:
            if response.status_code == 200:
                data = response.json()
                if "email" not in data:
                    response.failure("Profile response missing 'email' field")
                else:
                    response.success()
            else:
                response.failure(f"GET /auth/me failed: {response.status_code}")


# ---------------------------------------------------------------------------
# CreatePost — Write workload
# ---------------------------------------------------------------------------


class CreatePost(AuthenticatedUser):
    """
    Simulates users creating content (posts, articles, etc.).
    Lower weight — writes are less common than reads.
    """

    @task(3)
    def create_post(self) -> None:
        """POST /posts — create a new post."""
        post_template = random.choice(SAMPLE_POSTS)
        import uuid
        unique_suffix = uuid.uuid4().hex[:6]

        with self.client.post(
            "/posts",
            json={
                "title": f"{post_template['title']} [{unique_suffix}]",
                "content": post_template["content"],
                "tags": ["loadtest", "performance"],
            },
            headers=self._auth_headers(),
            catch_response=True,
        ) as response:
            if response.status_code in (200, 201):
                response.success()
            elif response.status_code == 422:
                # Validation error — log but don't fail the load test
                response.success()
            else:
                response.failure(f"POST /posts failed: {response.status_code}")

    @task(5)
    def list_posts(self) -> None:
        """GET /posts — browse post list."""
        page = random.randint(1, 5)

        with self.client.get(
            f"/posts?page={page}&page_size=20",
            headers=self._auth_headers(),
            catch_response=True,
            name="/posts?page=[page]",
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"GET /posts failed: {response.status_code}")

    @task(2)
    def read_single_post(self) -> None:
        """GET /posts/{id} — read a single post."""
        post_id = random.randint(1, 50)

        with self.client.get(
            f"/posts/{post_id}",
            headers=self._auth_headers(),
            catch_response=True,
            name="/posts/[id]",
        ) as response:
            if response.status_code in (200, 404):
                response.success()
            else:
                response.failure(f"GET /posts/{post_id} failed: {response.status_code}")


# ---------------------------------------------------------------------------
# BrowseContent — Sequential task set (realistic user journey)
# ---------------------------------------------------------------------------


class ContentBrowsingJourney(SequentialTaskSet):
    """
    Models a realistic user session as a sequence of steps:
    1. Fetch own profile
    2. Browse post list
    3. Read a specific post
    4. Check a user profile
    5. Update own profile

    SequentialTaskSet executes tasks in order, then loops.
    This is more realistic than random task execution for user journey testing.
    """

    @task
    def step1_get_own_profile(self) -> None:
        self.client.get("/auth/me", headers=self.user._auth_headers(), name="[journey] GET /auth/me")

    @task
    def step2_browse_posts(self) -> None:
        self.client.get("/posts?page=1&page_size=10", headers=self.user._auth_headers(), name="[journey] GET /posts")

    @task
    def step3_read_post(self) -> None:
        post_id = random.randint(1, 20)
        self.client.get(f"/posts/{post_id}", headers=self.user._auth_headers(), name="[journey] GET /posts/[id]")

    @task
    def step4_view_user_profile(self) -> None:
        user_id = random.randint(1, 10)
        self.client.get(f"/users/{user_id}", headers=self.user._auth_headers(), name="[journey] GET /users/[id]")

    @task
    def step5_update_own_profile(self) -> None:
        import uuid
        self.client.patch(
            "/users/me",
            json={"display_name": f"Load Tester {uuid.uuid4().hex[:4]}"},
            headers=self.user._auth_headers(),
            name="[journey] PATCH /users/me",
        )


class BrowseUser(AuthenticatedUser):
    """User that follows a realistic browsing journey."""
    tasks = [ContentBrowsingJourney]
    wait_time = between(0.5, 2)


# ---------------------------------------------------------------------------
# Health Check — Always-on monitoring
# ---------------------------------------------------------------------------


class HealthCheckUser(HttpUser):
    """
    Continuously pings /health.
    In a real load test, this verifies the server never goes completely down.
    Use weight=1 to have very few of these.
    """

    wait_time = between(5, 10)

    @task
    def health_check(self) -> None:
        with self.client.get("/health", catch_response=True) as response:
            if response.status_code == 200:
                data = response.json()
                if data.get("status") != "ok":
                    response.failure(f"Health check returned non-ok status: {data}")
                else:
                    response.success()
            else:
                response.failure(f"Health check failed: {response.status_code}")


# ---------------------------------------------------------------------------
# Locust Event Hooks — for custom logging and reporting
# ---------------------------------------------------------------------------


@events.test_start.add_listener
def on_test_start(environment, **kwargs) -> None:  # type: ignore[no-untyped-def]
    """Called once when the load test starts."""
    print("\n" + "="*60)
    print("LOAD TEST STARTING")
    print(f"  Target host: {environment.host}")
    print("  Ensure test users are created in the target environment.")
    print("="*60 + "\n")


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs) -> None:  # type: ignore[no-untyped-def]
    """Called once when the load test finishes. Print summary."""
    stats = environment.stats

    print("\n" + "="*60)
    print("LOAD TEST COMPLETE — SUMMARY")
    print("="*60)

    for name, stat in stats.entries.items():
        if stat.num_requests == 0:
            continue
        print(
            f"  {stat.method:6} {name[:40]:40} "
            f"| n={stat.num_requests:5} "
            f"| fail={stat.num_failures:4} "
            f"| p50={stat.get_response_time_percentile(0.50):5.0f}ms "
            f"| p95={stat.get_response_time_percentile(0.95):5.0f}ms "
            f"| p99={stat.get_response_time_percentile(0.99):5.0f}ms"
        )

    total = stats.total
    print("-"*60)
    print(
        f"  TOTAL: {total.num_requests} requests, "
        f"{total.num_failures} failures "
        f"({100 * total.num_failures / max(total.num_requests, 1):.2f}% failure rate)"
    )
    print("="*60 + "\n")
