# 🟢 Easy — FastAPI First Steps

**Estimated time:** 3–4 hours  
**Prerequisites:** Python basics, Phase 3 API Fundamentals  
**Goal:** Build your first working FastAPI app, understand path/query params, Pydantic models, and complete a full CRUD Todo API.

---

## Table of Contents

1. [Installation and Setup](#1-installation-and-setup)
2. [Your First FastAPI App](#2-your-first-fastapi-app)
3. [Running with Uvicorn](#3-running-with-uvicorn)
4. [Auto-Generated Docs](#4-auto-generated-docs)
5. [Path Parameters](#5-path-parameters)
6. [Query Parameters](#6-query-parameters)
7. [Request Body with Pydantic](#7-request-body-with-pydantic)
8. [Response Models](#8-response-models)
9. [Status Codes and HTTPException](#9-status-codes-and-httpexception)
10. [Complete Todo CRUD App](#10-complete-todo-crud-app)
11. [Common Mistakes & Fixes](#11-common-mistakes--fixes)
12. [Quiz](#12-quiz)

---

## 1. Installation and Setup

### Creating a Virtual Environment

Always use a virtual environment — it isolates your project's dependencies from the system Python.

```bash
# Create the project directory
mkdir my-fastapi-project
cd my-fastapi-project

# Create a virtual environment named 'venv'
python -m venv venv

# Activate it (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Activate it (Windows CMD)
.\venv\Scripts\activate.bat

# Activate it (macOS/Linux)
source venv/bin/activate

# Your prompt should now show (venv)
# (venv) PS C:\my-fastapi-project>
```

### Installing FastAPI

```bash
# Install FastAPI and uvicorn (with all standard extras)
pip install "fastapi[standard]"

# This installs:
# - fastapi — the framework
# - uvicorn[standard] — the ASGI server
# - httpx — for testing
# - python-multipart — for file uploads / form data
# - email-validator — for email validation in Pydantic

# Verify installation
pip show fastapi
# Name: fastapi
# Version: 0.115.x
# ...
```

### Saving Dependencies

```bash
# Save your dependencies to requirements.txt
pip freeze > requirements.txt

# Later, someone else can install the same versions:
pip install -r requirements.txt
```

A good starting `requirements.txt` for a FastAPI project:

```text
fastapi[standard]>=0.100.0
uvicorn[standard]>=0.22.0
pydantic>=2.0.0
pydantic-settings>=2.0.0
python-dotenv>=1.0.0
```

---

## 2. Your First FastAPI App

Create a file called `main.py`:

```python
from fastapi import FastAPI

# Create the FastAPI application instance
app = FastAPI(
    title="My First API",
    description="Learning FastAPI step by step",
    version="0.1.0",
)


@app.get("/")
async def root() -> dict[str, str]:
    """The home endpoint — returns a welcome message."""
    return {"message": "Hello, World!"}


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint — used by load balancers to verify the app is alive."""
    return {"status": "ok"}
```

That's it. A working API in 15 lines.

### Breaking it Down

```python
app = FastAPI(...)
```
Creates the application. This is the object you pass to uvicorn to run.

```python
@app.get("/")
```
Registers a route: `GET /` maps to this function. Other decorators: `@app.post`, `@app.put`, `@app.patch`, `@app.delete`.

```python
async def root() -> dict[str, str]:
```
`async def` makes the function asynchronous (non-blocking I/O). For now, treat it like `def` — we'll cover the difference later.

The return type annotation `-> dict[str, str]` is used by FastAPI to validate and serialize the response.

---

## 3. Running with Uvicorn

```bash
# Run the app — uvicorn looks for 'app' in 'main.py'
uvicorn main:app --reload

# What the flags mean:
# main       — the module name (main.py)
# app        — the FastAPI instance variable name
# --reload   — automatically restart when you save a file (development only!)
```

**Expected terminal output:**
```
INFO:     Will watch for changes in these directories: ['C:\\my-fastapi-project']
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [1234] using WatchFiles
INFO:     Started server process [5678]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

Your API is now running at `http://localhost:8000`.

```bash
# Test it with curl
curl http://localhost:8000/
# {"message":"Hello, World!"}

curl http://localhost:8000/health
# {"status":"ok"}
```

### Running on a Different Port

```bash
uvicorn main:app --reload --port 8080
```

---

## 4. Auto-Generated Docs

Open your browser and visit:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

### Using Swagger UI

1. Open http://localhost:8000/docs
2. You'll see all your endpoints listed
3. Click on `GET /` to expand it
4. Click the "Try it out" button
5. Click "Execute"
6. See the actual response in the browser

This is your best friend during development — no Postman needed for basic testing.

---

## 5. Path Parameters

Path parameters are variable parts of the URL path.

```python
from fastapi import FastAPI

app = FastAPI()


@app.get("/users/{user_id}")
async def get_user(user_id: int) -> dict:
    """
    {user_id} in the path maps to the user_id parameter.
    FastAPI automatically converts the URL string "42" to the integer 42.
    If you send /users/abc, FastAPI returns 422 Unprocessable Entity automatically.
    """
    return {"user_id": user_id, "name": f"User {user_id}"}


@app.get("/products/{product_id}/reviews/{review_id}")
async def get_review(product_id: int, review_id: int) -> dict:
    """Multiple path parameters in one endpoint."""
    return {
        "product_id": product_id,
        "review_id": review_id,
    }


@app.get("/files/{file_path:path}")
async def get_file(file_path: str) -> dict:
    """
    :path type captures everything including slashes.
    GET /files/documents/reports/q1.pdf
    → file_path = "documents/reports/q1.pdf"
    """
    return {"file_path": file_path}
```

**Important: Order matters!** Fixed paths must come before parameterised paths.

```python
# WRONG order — /users/me will be matched as user_id="me" (fails int conversion)
@app.get("/users/{user_id}")  # registered first — greedy
async def get_user(user_id: int): ...

@app.get("/users/me")         # never reached — overshadowed
async def get_me(): ...

# CORRECT order — more specific routes first
@app.get("/users/me")         # registered first — matches exact string
async def get_me(): ...

@app.get("/users/{user_id}")  # registered second — only matches if "me" didn't match
async def get_user(user_id: int): ...
```

**Testing with curl:**

```bash
curl http://localhost:8000/users/42
# {"user_id": 42, "name": "User 42"}

curl http://localhost:8000/users/abc
# 422 Unprocessable Entity
# {"detail": [{"type": "int_parsing", "loc": ["path", "user_id"], "msg": "Input should be a valid integer..."}]}
```

---

## 6. Query Parameters

Query parameters come after the `?` in the URL. Any function parameter that is NOT in the path is treated as a query parameter.

```python
from fastapi import FastAPI

app = FastAPI()


@app.get("/users")
async def list_users(
    skip: int = 0,
    limit: int = 20,
    active: bool = True,
    role: str | None = None,
) -> dict:
    """
    GET /users                           → skip=0, limit=20, active=True, role=None
    GET /users?skip=10&limit=5           → skip=10, limit=5, active=True, role=None
    GET /users?active=false&role=admin   → skip=0, limit=20, active=False, role="admin"
    
    Parameters with defaults are optional.
    Parameters with no default (not shown here) are required.
    """
    return {
        "skip": skip,
        "limit": limit,
        "active": active,
        "role": role,
        "message": f"Listing users (skip={skip}, limit={limit}, active={active}, role={role})",
    }


@app.get("/search")
async def search(q: str) -> dict:
    """
    q has no default — it is a required query parameter.
    GET /search        → 422 Unprocessable Entity (q is required)
    GET /search?q=john → works fine
    """
    return {"query": q, "results": []}
```

**Testing with curl:**

```bash
# Required parameter
curl "http://localhost:8000/search?q=john"
# {"query": "john", "results": []}

# Missing required parameter
curl "http://localhost:8000/search"
# 422 Unprocessable Entity

# Optional parameters with defaults
curl "http://localhost:8000/users?skip=20&limit=10&role=admin"
# {"skip": 20, "limit": 10, "active": true, "role": "admin", ...}

# Boolean parsing: "false", "0", "no" → False; "true", "1", "yes" → True
curl "http://localhost:8000/users?active=false"
# {"active": false, ...}
```

---

## 7. Request Body with Pydantic

For POST, PUT, PATCH requests, data is sent in the request body — typically as JSON. FastAPI uses **Pydantic BaseModel** classes to define the expected shape of the body.

```python
from fastapi import FastAPI
from pydantic import BaseModel, EmailStr, field_validator

app = FastAPI()


class UserCreate(BaseModel):
    """
    Pydantic model for creating a user.
    
    FastAPI uses this to:
    1. Parse and validate the JSON request body
    2. Show the schema in Swagger UI
    3. Return 422 with detailed errors if validation fails
    """
    name: str
    email: EmailStr       # validates email format (requires pip install email-validator)
    age: int
    role: str = "viewer"  # default value — field is optional in the request


@app.post("/users")
async def create_user(user: UserCreate) -> dict:
    """
    The 'user' parameter is a Pydantic model.
    FastAPI automatically reads the JSON body and validates it.
    
    If the body is invalid:
    - Not valid JSON → 400 Bad Request
    - Missing required field → 422 Unprocessable Entity
    - Wrong type (age is "hello") → 422 Unprocessable Entity
    - Invalid email format → 422 Unprocessable Entity
    """
    return {
        "message": "User created",
        "user": {
            "name": user.name,
            "email": user.email,
            "age": user.age,
            "role": user.role,
        }
    }
```

**Testing with curl:**

```bash
# Valid request
curl -X POST http://localhost:8000/users \
  -H "Content-Type: application/json" \
  -d '{"name": "Alice", "email": "alice@example.com", "age": 30}'

# Missing required field (email)
curl -X POST http://localhost:8000/users \
  -H "Content-Type: application/json" \
  -d '{"name": "Alice", "age": 30}'
# 422: {"detail": [{"loc": ["body", "email"], "msg": "field required", ...}]}

# Invalid email
curl -X POST http://localhost:8000/users \
  -H "Content-Type: application/json" \
  -d '{"name": "Alice", "email": "not-an-email", "age": 30}'
# 422: {"detail": [{"loc": ["body", "email"], "msg": "value is not a valid email..."}]}
```

---

## 8. Response Models

Use `response_model` to specify what the API returns. This:
1. Filters out any extra fields (security — prevents leaking internal data)
2. Validates the response (catches bugs where you return wrong data)
3. Documents the response schema in Swagger

```python
from fastapi import FastAPI
from pydantic import BaseModel, EmailStr

app = FastAPI()


class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str  # We receive this but NEVER return it


class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    # Notice: no 'password' field here — it is excluded from responses


# Simulated database
fake_db: dict[int, dict] = {}
next_id = 1


@app.post("/users", response_model=UserResponse, status_code=201)
async def create_user(user: UserCreate) -> dict:
    global next_id
    
    # Store the user (in a real app, hash the password!)
    user_data = {
        "id": next_id,
        "name": user.name,
        "email": user.email,
        "password": user.password,  # stored in db
        "role": "viewer",
    }
    fake_db[next_id] = user_data
    next_id += 1
    
    # Return the full dict — response_model filters out 'password' automatically
    return user_data


@app.get("/users/{user_id}", response_model=UserResponse)
async def get_user(user_id: int) -> dict:
    # Even if we accidentally return the password, response_model filters it
    return fake_db.get(user_id, {"id": 0, "name": "unknown", "email": "x@x.com", "role": "?"})
```

---

## 9. Status Codes and HTTPException

### Setting the Status Code

```python
from fastapi import FastAPI, status

app = FastAPI()


@app.post("/users", status_code=status.HTTP_201_CREATED)  # 201
async def create_user() -> dict:
    return {"id": 1, "name": "Alice"}


@app.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)  # 204
async def delete_user(user_id: int) -> None:
    # Delete from DB...
    return None  # 204 returns nothing
```

Using `status.HTTP_*` constants is better than raw numbers — they are self-documenting.

### HTTPException

Raise `HTTPException` to return error responses:

```python
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel

app = FastAPI()

# Simulated database
users_db: dict[int, dict] = {
    1: {"id": 1, "name": "Alice", "email": "alice@example.com"},
}


@app.get("/users/{user_id}")
async def get_user(user_id: int) -> dict:
    user = users_db.get(user_id)
    
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found",
        )
    
    return user


@app.post("/users/{user_id}/activate")
async def activate_user(user_id: int, current_user_role: str = "viewer") -> dict:
    if current_user_role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can activate users",
        )
    
    user = users_db.get(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": f"User {user_id} activated"}
```

---

## 10. Complete Todo CRUD App

Putting everything together: a complete in-memory Todo CRUD API.

```python
"""
Complete Todo CRUD API — in-memory storage (no database yet).

Endpoints:
    GET    /todos          — list all todos (with filtering and pagination)
    GET    /todos/{id}     — get a single todo
    POST   /todos          — create a new todo
    PUT    /todos/{id}     — replace a todo completely
    DELETE /todos/{id}     — delete a todo
"""

from datetime import datetime, timezone
from typing import Sequence

from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field

app = FastAPI(
    title="Todo API",
    description="A simple CRUD API for managing todos. Built with FastAPI.",
    version="1.0.0",
)


# ---------------------------------------------------------------------------
# Pydantic Schemas
# ---------------------------------------------------------------------------


class TodoCreate(BaseModel):
    """Schema for creating a new todo."""
    title: str = Field(..., min_length=1, max_length=200, description="The todo title")
    description: str | None = Field(default=None, max_length=1000, description="Optional details")
    completed: bool = Field(default=False, description="Whether the todo is done")
    priority: int = Field(default=1, ge=1, le=5, description="Priority from 1 (low) to 5 (high)")


class TodoUpdate(BaseModel):
    """Schema for updating a todo. All fields optional (PATCH semantics)."""
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    completed: bool | None = None
    priority: int | None = Field(default=None, ge=1, le=5)


class TodoResponse(BaseModel):
    """Schema for the todo in API responses."""
    id: int
    title: str
    description: str | None
    completed: bool
    priority: int
    created_at: datetime
    updated_at: datetime


class TodoListResponse(BaseModel):
    """Schema for a list of todos with pagination metadata."""
    data: list[TodoResponse]
    total: int
    skip: int
    limit: int


# ---------------------------------------------------------------------------
# In-Memory "Database"
# ---------------------------------------------------------------------------

# In Phase 6 we replace this with a real database
todos_db: dict[int, dict] = {}
_next_id: int = 1


def _next_todo_id() -> int:
    global _next_id
    current = _next_id
    _next_id += 1
    return current


def _now() -> datetime:
    return datetime.now(tz=timezone.utc)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@app.get(
    "/todos",
    response_model=TodoListResponse,
    summary="List all todos",
    tags=["Todos"],
)
async def list_todos(
    skip: int = Query(default=0, ge=0, description="Number of items to skip"),
    limit: int = Query(default=20, ge=1, le=100, description="Maximum items to return"),
    completed: bool | None = Query(default=None, description="Filter by completion status"),
    priority: int | None = Query(default=None, ge=1, le=5, description="Filter by priority"),
) -> TodoListResponse:
    """
    Retrieve a paginated list of todos.
    
    Supports filtering by completion status and priority.
    """
    # Start with all todos
    all_todos = list(todos_db.values())
    
    # Apply filters
    if completed is not None:
        all_todos = [t for t in all_todos if t["completed"] == completed]
    
    if priority is not None:
        all_todos = [t for t in all_todos if t["priority"] == priority]
    
    total = len(all_todos)
    
    # Apply pagination
    paginated = all_todos[skip : skip + limit]
    
    return TodoListResponse(
        data=[TodoResponse(**t) for t in paginated],
        total=total,
        skip=skip,
        limit=limit,
    )


@app.get(
    "/todos/{todo_id}",
    response_model=TodoResponse,
    summary="Get a single todo",
    tags=["Todos"],
)
async def get_todo(todo_id: int) -> TodoResponse:
    """Retrieve a single todo by its ID."""
    todo = todos_db.get(todo_id)
    
    if todo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Todo with ID {todo_id} not found",
        )
    
    return TodoResponse(**todo)


@app.post(
    "/todos",
    response_model=TodoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new todo",
    tags=["Todos"],
)
async def create_todo(todo_in: TodoCreate) -> TodoResponse:
    """
    Create a new todo item.
    
    Returns the created todo with its assigned ID and timestamps.
    """
    now = _now()
    todo_id = _next_todo_id()
    
    todo_data = {
        "id": todo_id,
        "title": todo_in.title,
        "description": todo_in.description,
        "completed": todo_in.completed,
        "priority": todo_in.priority,
        "created_at": now,
        "updated_at": now,
    }
    
    todos_db[todo_id] = todo_data
    
    return TodoResponse(**todo_data)


@app.put(
    "/todos/{todo_id}",
    response_model=TodoResponse,
    summary="Replace a todo completely",
    tags=["Todos"],
)
async def replace_todo(todo_id: int, todo_in: TodoCreate) -> TodoResponse:
    """
    Completely replace a todo with new data.
    
    All fields must be provided (PUT semantics).
    The ID and created_at are preserved; updated_at is refreshed.
    """
    existing = todos_db.get(todo_id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Todo with ID {todo_id} not found",
        )
    
    updated_todo = {
        "id": todo_id,
        "title": todo_in.title,
        "description": todo_in.description,
        "completed": todo_in.completed,
        "priority": todo_in.priority,
        "created_at": existing["created_at"],  # preserve original creation time
        "updated_at": _now(),
    }
    
    todos_db[todo_id] = updated_todo
    
    return TodoResponse(**updated_todo)


@app.patch(
    "/todos/{todo_id}",
    response_model=TodoResponse,
    summary="Partially update a todo",
    tags=["Todos"],
)
async def update_todo(todo_id: int, todo_in: TodoUpdate) -> TodoResponse:
    """
    Update only the provided fields of a todo (PATCH semantics).
    
    Fields not included in the request body remain unchanged.
    """
    existing = todos_db.get(todo_id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Todo with ID {todo_id} not found",
        )
    
    # Only update fields that were explicitly provided (exclude_unset)
    updates = todo_in.model_dump(exclude_unset=True)
    
    updated_todo = {**existing, **updates, "updated_at": _now()}
    todos_db[todo_id] = updated_todo
    
    return TodoResponse(**updated_todo)


@app.delete(
    "/todos/{todo_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a todo",
    tags=["Todos"],
)
async def delete_todo(todo_id: int) -> None:
    """
    Delete a todo by ID.
    
    Returns 204 No Content on success (no body).
    Returns 404 if the todo doesn't exist.
    """
    if todo_id not in todos_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Todo with ID {todo_id} not found",
        )
    
    del todos_db[todo_id]
    # Return None for 204 — FastAPI sends no body
```

### Testing the Todo API

```bash
# Start the server
uvicorn main:app --reload

# Create a todo
curl -X POST http://localhost:8000/todos \
  -H "Content-Type: application/json" \
  -d '{"title": "Learn FastAPI", "priority": 5}'

# Response:
# {
#   "id": 1,
#   "title": "Learn FastAPI",
#   "description": null,
#   "completed": false,
#   "priority": 5,
#   "created_at": "2024-06-20T10:00:00Z",
#   "updated_at": "2024-06-20T10:00:00Z"
# }

# List todos
curl http://localhost:8000/todos

# Get one todo
curl http://localhost:8000/todos/1

# Mark as completed (PATCH — only sending completed field)
curl -X PATCH http://localhost:8000/todos/1 \
  -H "Content-Type: application/json" \
  -d '{"completed": true}'

# Delete a todo
curl -X DELETE http://localhost:8000/todos/1
# 204 No Content (empty body)

# Try to get deleted todo
curl http://localhost:8000/todos/1
# 404: {"detail": "Todo with ID 1 not found"}

# Filter by completion
curl "http://localhost:8000/todos?completed=false&limit=5"

# Filter by priority
curl "http://localhost:8000/todos?priority=5"
```

---

## 11. Common Mistakes & Fixes

### Mistake 1: Forgetting `async` and mixing sync/async

```python
# This works but blocks the event loop for I/O operations
@app.get("/users")
def get_users():  # sync def
    users = slow_database_call()  # blocks all other requests while waiting
    return users

# Correct for I/O-bound operations
@app.get("/users")
async def get_users():  # async def
    users = await async_database_call()  # doesn't block
    return users

# Also correct — FastAPI runs sync functions in a thread pool automatically
# Use this when you must call a sync library that doesn't support async
@app.get("/users")
def get_users():
    users = sync_database_call()  # FastAPI moves this to a thread pool
    return users
```

### Mistake 2: Not using `response_model`

```python
# WRONG — could leak internal fields like password_hash
@app.get("/users/{user_id}")
async def get_user(user_id: int):
    return users_db[user_id]  # returns everything including password_hash!

# FIX — response_model filters the output
@app.get("/users/{user_id}", response_model=UserResponse)
async def get_user(user_id: int):
    return users_db[user_id]  # password_hash is filtered out by UserResponse
```

### Mistake 3: Mutating shared mutable state

```python
# WRONG — this dict is shared across all requests (fine for a simple demo, NOT for production)
# This is a threading/async issue
users_db = {}  # module-level mutable state

# For production, use a database with proper connection pooling
# We cover this in Phase 6 (Database Integration)
```

### Mistake 4: Wrong parameter order

```python
# WRONG — "me" after {user_id} means GET /users/me tries user_id="me"
@app.get("/users/{user_id}")
async def get_user(user_id: int): ...

@app.get("/users/me")  # unreachable!
async def get_me(): ...

# FIX — specific routes BEFORE parameterised ones
@app.get("/users/me")  # exact match — checked first
async def get_me(): ...

@app.get("/users/{user_id}")  # parameterised — checked second
async def get_user(user_id: int): ...
```

### Mistake 5: Not setting Content-Type in curl

```bash
# WRONG — FastAPI doesn't know the body is JSON
curl -X POST http://localhost:8000/todos -d '{"title": "Task"}'
# 422 Unprocessable Entity

# FIX
curl -X POST http://localhost:8000/todos \
  -H "Content-Type: application/json" \
  -d '{"title": "Task"}'
```

---

## 12. Quiz

**Question 1:** You want an endpoint `GET /orders/{order_id}/items`. How do you define the path parameters in the function signature?

**Question 2:** What happens if you send `GET /users/hello` to an endpoint defined as `GET /users/{user_id}` where `user_id: int`?

**Question 3:** In a Pydantic model, if a field has `= None` as its default, what does that mean for the API client?

**Question 4:** Why should you use `response_model` on your endpoints?

**Question 5:** What is the difference between a `TodoCreate` and `TodoUpdate` schema in the Todo app above?

**Question 6:** What does `model_dump(exclude_unset=True)` do, and why is it used in the PATCH endpoint?

**Question 7:** You call `DELETE /todos/5` and then `DELETE /todos/5` again. What status code does the second call return?

---

**Answers:**

1. `async def get_order_items(order_id: int) -> list`: The path parameter name must match the `{order_id}` in the path string.

2. FastAPI returns `422 Unprocessable Entity` with a detail explaining that `user_id` must be a valid integer. FastAPI validates path parameter types automatically.

3. The field is optional — clients can omit it from the request body and the field will be `None`.

4. It filters the output (prevents leaking sensitive fields like passwords), validates the response (catches bugs), and documents the response schema in Swagger UI.

5. `TodoCreate` has all required fields for creating (title is required, others have defaults). `TodoUpdate` has all fields optional (for PATCH — you only send what you want to change).

6. `exclude_unset=True` returns only the fields that were explicitly set in the request body (not the defaults). Without it, a `PATCH {"title": "New Title"}` would also include `completed: None, priority: None`, overwriting existing values with None.

7. `404 Not Found` — the todo no longer exists.

---

**Next:** [02-intermediate.md](./02-intermediate.md) — FastAPI Core Features: project structure, advanced Pydantic, routers, and dependency injection.
