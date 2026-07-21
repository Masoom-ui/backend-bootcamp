"""
API Design Examples using the requests library.

This file demonstrates how to interact with REST APIs from Python:
- Making all HTTP methods (GET, POST, PUT, PATCH, DELETE)
- Adding headers (Authorization, Content-Type)
- Handling responses and status codes
- Pagination
- Error handling

Run against the public JSONPlaceholder API (https://jsonplaceholder.typicode.com)
for GET/POST/PUT/PATCH/DELETE examples — it accepts any data but doesn't persist it.

Requirements:
    pip install requests

Usage:
    python api_design_examples.py
"""

from __future__ import annotations

import time
from typing import Any, Generator

import requests
from requests import Response

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BASE_URL = "https://jsonplaceholder.typicode.com"

# For a real API, load from environment variables, never hardcode tokens
BEARER_TOKEN = "your-token-here"

# Default session — reuses TCP connections (faster for multiple requests)
session = requests.Session()
session.headers.update(
    {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "X-Request-ID": "demo-request-001",
    }
)


# ---------------------------------------------------------------------------
# Helper Utilities
# ---------------------------------------------------------------------------


def print_response(label: str, response: Response) -> None:
    """Print a formatted summary of an HTTP response."""
    print(f"\n{'=' * 60}")
    print(f"  {label}")
    print(f"{'=' * 60}")
    print(f"  Status  : {response.status_code} {response.reason}")
    print(f"  URL     : {response.request.method} {response.url}")
    print(f"  Headers : Content-Type={response.headers.get('Content-Type', 'N/A')}")

    try:
        body = response.json()
        # Truncate large responses for readability
        if isinstance(body, list) and len(body) > 3:
            print(f"  Body    : [{len(body)} items] first 3 shown:")
            for item in body[:3]:
                print(f"            {item}")
        else:
            print(f"  Body    : {body}")
    except ValueError:
        text = response.text[:200]
        print(f"  Body    : {text}")


def raise_for_status_with_detail(response: Response) -> None:
    """
    Like response.raise_for_status() but includes the response body in the error.
    Prevents silent failures where you get a 4xx but don't know why.
    """
    if response.status_code >= 400:
        try:
            detail = response.json()
        except ValueError:
            detail = response.text
        raise requests.HTTPError(
            f"HTTP {response.status_code}: {detail}",
            response=response,
        )


# ---------------------------------------------------------------------------
# 1. GET Requests — Reading Data
# ---------------------------------------------------------------------------


def example_get_single_resource() -> dict[str, Any]:
    """
    GET /posts/1 — retrieve a single resource by ID.
    
    Real-world equivalent:
        GET /api/v1/users/42
    """
    print("\n--- GET: Single Resource ---")
    
    response = session.get(f"{BASE_URL}/posts/1")
    print_response("GET /posts/1", response)
    
    # Always check the status before using the data
    response.raise_for_status()
    
    post: dict[str, Any] = response.json()
    return post


def example_get_collection() -> list[dict[str, Any]]:
    """
    GET /posts — retrieve a collection of resources.
    
    Real-world: GET /api/v1/products?category=electronics&limit=10
    """
    print("\n--- GET: Collection ---")
    
    # Query parameters passed as a dict — requests handles URL encoding
    params = {
        "userId": 1,  # filter by user
        "_limit": 5,  # limit results (JSONPlaceholder-specific)
        "_sort": "id",
        "_order": "desc",
    }
    
    response = session.get(f"{BASE_URL}/posts", params=params)
    print_response("GET /posts?userId=1&_limit=5&_sort=id&_order=desc", response)
    
    response.raise_for_status()
    posts: list[dict[str, Any]] = response.json()
    
    print(f"  → Retrieved {len(posts)} posts")
    return posts


def example_get_nested_resource() -> list[dict[str, Any]]:
    """
    GET /posts/1/comments — retrieve nested/related resources.
    
    Real-world: GET /api/v1/orders/101/items
    """
    print("\n--- GET: Nested Resource ---")
    
    post_id = 1
    response = session.get(f"{BASE_URL}/posts/{post_id}/comments")
    print_response(f"GET /posts/{post_id}/comments", response)
    
    response.raise_for_status()
    comments: list[dict[str, Any]] = response.json()
    
    print(f"  → Post {post_id} has {len(comments)} comments")
    return comments


# ---------------------------------------------------------------------------
# 2. POST Request — Creating Data
# ---------------------------------------------------------------------------


def example_post_create_resource() -> dict[str, Any]:
    """
    POST /posts — create a new resource.
    
    The request body contains the data for the new resource.
    Successful creation returns 201 Created with the new resource in the body.
    """
    print("\n--- POST: Create Resource ---")
    
    new_post = {
        "title": "My New Post",
        "body": "This is the content of my post. It is very interesting.",
        "userId": 1,
    }
    
    response = session.post(
        f"{BASE_URL}/posts",
        json=new_post,  # 'json=' automatically sets Content-Type: application/json
    )
    print_response("POST /posts", response)
    
    # Expect 201 Created (JSONPlaceholder returns 201 for posts)
    response.raise_for_status()
    
    created_post: dict[str, Any] = response.json()
    print(f"  → Created post with ID: {created_post.get('id')}")
    return created_post


# ---------------------------------------------------------------------------
# 3. PUT Request — Replacing a Resource
# ---------------------------------------------------------------------------


def example_put_replace_resource() -> dict[str, Any]:
    """
    PUT /posts/1 — completely replace a resource.
    
    You MUST send the complete resource. Fields you omit may be cleared.
    Returns 200 OK with the updated resource.
    """
    print("\n--- PUT: Replace Resource ---")
    
    # Must include ALL fields — this is a full replacement
    updated_post = {
        "id": 1,
        "title": "Updated Title — Full Replacement",
        "body": "This completely replaces the original post body.",
        "userId": 1,
    }
    
    response = session.put(
        f"{BASE_URL}/posts/1",
        json=updated_post,
    )
    print_response("PUT /posts/1", response)
    
    response.raise_for_status()
    
    result: dict[str, Any] = response.json()
    return result


# ---------------------------------------------------------------------------
# 4. PATCH Request — Partial Update
# ---------------------------------------------------------------------------


def example_patch_partial_update() -> dict[str, Any]:
    """
    PATCH /posts/1 — update only specific fields.
    
    Only send the fields you want to change.
    All other fields remain unchanged on the server.
    """
    print("\n--- PATCH: Partial Update ---")
    
    # Only the fields to change — much lighter than PUT
    partial_update = {
        "title": "Only the Title Changed via PATCH",
    }
    
    response = session.patch(
        f"{BASE_URL}/posts/1",
        json=partial_update,
    )
    print_response("PATCH /posts/1", response)
    
    response.raise_for_status()
    
    result: dict[str, Any] = response.json()
    return result


# ---------------------------------------------------------------------------
# 5. DELETE Request — Removing a Resource
# ---------------------------------------------------------------------------


def example_delete_resource() -> None:
    """
    DELETE /posts/1 — remove a resource.
    
    Successful delete typically returns 204 No Content (empty body).
    Some APIs return 200 with the deleted resource in the body.
    """
    print("\n--- DELETE: Remove Resource ---")
    
    response = session.delete(f"{BASE_URL}/posts/1")
    print_response("DELETE /posts/1", response)
    
    # 204 No Content — success, no body
    # 200 OK — success with body
    # 404 Not Found — resource didn't exist
    response.raise_for_status()
    
    if response.status_code == 204:
        print("  → Resource deleted successfully (204 No Content)")
    elif response.status_code == 200:
        print(f"  → Resource deleted: {response.json()}")


# ---------------------------------------------------------------------------
# 6. Headers — Authorization and Custom Headers
# ---------------------------------------------------------------------------


def example_with_authorization_header() -> None:
    """
    Demonstrates how to add Authorization headers.
    
    Three common patterns:
    - Bearer Token (JWT)
    - API Key
    - Basic Auth
    """
    print("\n--- Headers: Authorization Patterns ---")
    
    # Pattern 1: Bearer Token (JWT)
    bearer_headers = {
        "Authorization": f"Bearer {BEARER_TOKEN}",
        "Content-Type": "application/json",
        "X-Request-ID": "req_abc123",
    }
    
    print("  Bearer Token header:")
    print(f"  Authorization: Bearer eyJhbGci...{BEARER_TOKEN[-10:]}")
    
    # Pattern 2: API Key in header
    api_key_headers = {
        "X-API-Key": "sk-live-your-api-key-here",
        "Accept": "application/json",
    }
    
    print("  API Key header:")
    print(f"  X-API-Key: sk-live-...{api_key_headers['X-API-Key'][-8:]}")
    
    # Pattern 3: Basic Auth
    import base64
    credentials = base64.b64encode(b"username:password").decode("utf-8")
    basic_headers = {
        "Authorization": f"Basic {credentials}",
    }
    
    print("  Basic Auth header:")
    print(f"  Authorization: Basic {credentials}")
    print("  (Decoded: 'username:password' — NEVER use over HTTP!)")
    
    # Using requests built-in Basic Auth
    response_with_basic_auth = requests.get(
        f"{BASE_URL}/posts/1",
        auth=("username", "password"),  # requests handles base64 encoding
    )
    print(f"\n  Basic auth request status: {response_with_basic_auth.status_code}")


def example_reading_response_headers() -> None:
    """Read and use important response headers."""
    print("\n--- Response Headers ---")
    
    response = session.get(f"{BASE_URL}/posts")
    
    print(f"  Content-Type: {response.headers.get('Content-Type', 'N/A')}")
    print(f"  Cache-Control: {response.headers.get('Cache-Control', 'N/A')}")
    print(f"  X-RateLimit-Limit: {response.headers.get('X-RateLimit-Limit', 'N/A')}")
    print(f"  X-RateLimit-Remaining: {response.headers.get('X-RateLimit-Remaining', 'N/A')}")
    
    # ETag for conditional requests
    etag = response.headers.get("ETag")
    if etag:
        print(f"  ETag: {etag}")
        
        # Second request using If-None-Match
        conditional_response = session.get(
            f"{BASE_URL}/posts",
            headers={"If-None-Match": etag},
        )
        if conditional_response.status_code == 304:
            print("  → 304 Not Modified — use cached copy!")
        else:
            print(f"  → {conditional_response.status_code} — data changed, got fresh copy")


# ---------------------------------------------------------------------------
# 7. Pagination — Offset + Limit
# ---------------------------------------------------------------------------


def example_offset_pagination(total_pages: int = 3) -> list[dict[str, Any]]:
    """
    Demonstrates offset + limit pagination.
    
    Real-world: GET /api/v1/products?limit=10&offset=0
    """
    print("\n--- Pagination: Offset + Limit ---")
    
    all_posts: list[dict[str, Any]] = []
    limit = 5
    offset = 0
    page = 1
    
    while page <= total_pages:
        response = session.get(
            f"{BASE_URL}/posts",
            params={"_start": offset, "_limit": limit},
        )
        response.raise_for_status()
        
        posts: list[dict[str, Any]] = response.json()
        
        if not posts:
            print("  → No more results")
            break
        
        all_posts.extend(posts)
        print(f"  Page {page}: offset={offset}, limit={limit} → {len(posts)} items (total so far: {len(all_posts)})")
        
        offset += limit
        page += 1
    
    print(f"  → Total retrieved: {len(all_posts)} posts across {page - 1} pages")
    return all_posts


def example_cursor_pagination_simulation() -> None:
    """
    Simulates cursor-based pagination logic.
    
    In a real cursor API (e.g. GitHub, Stripe), the response includes
    a cursor you pass in the next request.
    
    Real-world: GET /api/v1/posts?limit=5&after=cursor_value
    """
    print("\n--- Pagination: Cursor-Based (Simulated) ---")
    
    # Simulate cursor by using the last item's ID as the cursor
    import base64
    import json
    
    def encode_cursor(last_id: int) -> str:
        return base64.b64encode(json.dumps({"id": last_id}).encode()).decode()
    
    def decode_cursor(cursor: str) -> dict[str, Any]:
        return json.loads(base64.b64decode(cursor.encode()).decode())
    
    # Simulate 3 pages
    all_items: list[dict[str, Any]] = []
    cursor: str | None = None
    limit = 3
    
    for page_num in range(1, 4):
        if cursor:
            cursor_data = decode_cursor(cursor)
            after_id = cursor_data["id"]
            # In a real API: params={"limit": limit, "after": cursor}
            params = {"_start": after_id, "_limit": limit}
        else:
            params = {"_start": 0, "_limit": limit}
        
        response = session.get(f"{BASE_URL}/posts", params=params)
        response.raise_for_status()
        items = response.json()
        
        if not items:
            break
        
        all_items.extend(items)
        last_id = items[-1]["id"]
        cursor = encode_cursor(last_id)
        
        print(f"  Page {page_num}: {len(items)} items, last_id={last_id}, cursor={cursor[:20]}...")
    
    print(f"  → Total retrieved: {len(all_items)} items")


# ---------------------------------------------------------------------------
# 8. Error Handling
# ---------------------------------------------------------------------------


def example_error_handling() -> None:
    """
    Demonstrates proper error handling for API requests.
    
    Common scenarios:
    - 404 Not Found
    - 429 Too Many Requests (rate limited)
    - 500 Internal Server Error
    - Network timeout
    - JSON decode error
    """
    print("\n--- Error Handling ---")
    
    # Scenario 1: 404 Not Found
    print("  Scenario 1: 404 Not Found")
    try:
        response = session.get(f"{BASE_URL}/posts/99999")  # doesn't exist
        response.raise_for_status()
    except requests.HTTPError as e:
        if e.response is not None and e.response.status_code == 404:
            print(f"  → Resource not found: {e}")
        else:
            print(f"  → HTTP error: {e}")
    
    # Scenario 2: Network timeout
    print("\n  Scenario 2: Timeout handling")
    try:
        # timeout=(connect_timeout, read_timeout)
        response = requests.get(
            "https://httpbin.org/delay/10",  # delays 10 seconds
            timeout=(3.05, 5),  # connect: 3s, read: 5s
        )
    except requests.exceptions.ConnectTimeout:
        print("  → Connection timed out — could not reach server")
    except requests.exceptions.ReadTimeout:
        print("  → Read timed out — server took too long to respond")
    except requests.exceptions.ConnectionError:
        print("  → Connection error — network is down or host unreachable")
    
    # Scenario 3: Comprehensive error handling
    print("\n  Scenario 3: Production-grade error handling")
    
    def safe_api_call(url: str, method: str = "GET", **kwargs: Any) -> dict[str, Any] | None:
        """
        Makes an API call with full error handling.
        Returns the parsed JSON or None on failure.
        """
        try:
            response = session.request(method, url, timeout=(5, 30), **kwargs)
            
            if response.status_code == 429:
                retry_after = int(response.headers.get("Retry-After", 60))
                print(f"  Rate limited. Would retry after {retry_after} seconds.")
                return None
            
            response.raise_for_status()
            
            if response.status_code == 204:
                return {}  # Success with no body
            
            return response.json()
        
        except requests.exceptions.Timeout:
            print(f"  Request to {url} timed out")
            return None
        except requests.exceptions.ConnectionError:
            print(f"  Failed to connect to {url}")
            return None
        except requests.HTTPError as e:
            status = e.response.status_code if e.response else "unknown"
            print(f"  HTTP {status} error calling {url}: {e}")
            return None
        except ValueError as e:
            print(f"  Failed to parse JSON response from {url}: {e}")
            return None
    
    result = safe_api_call(f"{BASE_URL}/posts/1")
    if result:
        print(f"  → Success: post title = '{result.get('title', 'N/A')[:40]}...'")


# ---------------------------------------------------------------------------
# 9. Retry with Exponential Backoff
# ---------------------------------------------------------------------------


def example_retry_with_backoff() -> None:
    """
    Retry logic with exponential backoff.
    
    Use for:
    - 503 Service Unavailable
    - 429 Rate Limited (with Retry-After header)
    - Network timeouts
    
    DO NOT retry:
    - 400 Bad Request (your request is wrong, retrying won't help)
    - 401 Unauthorized
    - 403 Forbidden
    - 404 Not Found
    """
    print("\n--- Retry with Exponential Backoff ---")
    
    RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
    MAX_RETRIES = 5
    BASE_DELAY = 1.0  # seconds
    
    def request_with_retry(url: str, max_retries: int = MAX_RETRIES) -> Response | None:
        for attempt in range(max_retries):
            try:
                response = session.get(url, timeout=(5, 30))
                
                if response.status_code not in RETRYABLE_STATUS_CODES:
                    return response  # Success or non-retryable error
                
                # Check for Retry-After header
                retry_after = response.headers.get("Retry-After")
                if retry_after:
                    delay = float(retry_after)
                else:
                    # Exponential backoff: 1s, 2s, 4s, 8s, 16s
                    delay = BASE_DELAY * (2 ** attempt)
                
                print(f"  Attempt {attempt + 1}/{max_retries}: Got {response.status_code}. Retrying in {delay:.1f}s...")
                
                if attempt < max_retries - 1:
                    time.sleep(delay)
            
            except requests.exceptions.Timeout:
                delay = BASE_DELAY * (2 ** attempt)
                print(f"  Attempt {attempt + 1}/{max_retries}: Timeout. Retrying in {delay:.1f}s...")
                if attempt < max_retries - 1:
                    time.sleep(delay)
        
        print(f"  All {max_retries} attempts failed")
        return None
    
    # Test with a working endpoint (simulating the concept)
    result = request_with_retry(f"{BASE_URL}/posts/1")
    if result and result.status_code == 200:
        print(f"  → Success on attempt (status: {result.status_code})")


# ---------------------------------------------------------------------------
# 10. Using requests.Session for Performance
# ---------------------------------------------------------------------------


def example_session_usage() -> None:
    """
    requests.Session reuses TCP connections — much faster for multiple requests.
    Also allows setting default headers and auth once.
    """
    print("\n--- Session: Efficient Multiple Requests ---")
    
    with requests.Session() as s:
        # Set auth and headers once for all requests in this session
        s.headers.update({
            "Authorization": f"Bearer {BEARER_TOKEN}",
            "Accept": "application/json",
            "User-Agent": "MyApp/1.0",
        })
        
        # All these requests reuse the same TCP connection
        import time
        
        start = time.time()
        responses = []
        
        for post_id in range(1, 6):
            resp = s.get(f"{BASE_URL}/posts/{post_id}")
            resp.raise_for_status()
            responses.append(resp.json())
        
        elapsed = time.time() - start
        print(f"  → Fetched {len(responses)} resources in {elapsed:.2f}s using persistent session")
        print("  (Would be ~3x slower without session — new TCP handshake each time)")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> None:
    """Run all examples in sequence."""
    print("=" * 60)
    print("  REST API Examples — requests library")
    print("=" * 60)
    
    # 1. GET examples
    example_get_single_resource()
    example_get_collection()
    example_get_nested_resource()
    
    # 2. Write operations (POST, PUT, PATCH, DELETE)
    example_post_create_resource()
    example_put_replace_resource()
    example_patch_partial_update()
    example_delete_resource()
    
    # 3. Headers
    example_with_authorization_header()
    example_reading_response_headers()
    
    # 4. Pagination
    example_offset_pagination(total_pages=2)
    example_cursor_pagination_simulation()
    
    # 5. Error handling
    example_error_handling()
    example_retry_with_backoff()
    
    # 6. Performance
    example_session_usage()
    
    print("\n" + "=" * 60)
    print("  All examples completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
