# Debugging Guide — Python, FastAPI, SQLAlchemy, PostgreSQL

> **Who this is for:** Interns who have never debugged code systematically. Every technique here is practical. By the end, you will have a repeatable process for any bug you encounter.

---

## Quick Reference Card

| Problem | Go to |
|---|---|
| Python crashes with a traceback | [Part 1 — Reading tracebacks](#part-1--the-debugging-mindset) |
| Need to inspect a variable's value | [Part 2 — print() debugging](#print-debugging) |
| Need to pause execution and look around | [Part 2 — pdb / breakpoint()](#pythons-built-in-debugger-pdb) |
| Want a proper debugger with a UI | [Part 3 — VS Code Debugger](#part-3--vs-code-debugger) |
| FastAPI returns 422 Unprocessable Entity | [Part 4 — FastAPI validation errors](#reading-fastapi-validation-errors-422-unprocessable-entity) |
| SQLAlchemy is doing something wrong | [Part 4 — Database debugging](#debugging-database-issues) |
| JWT token errors | [Part 4 — JWT debugging](#debugging-jwt-errors) |
| Need to test an API endpoint manually | [Part 5 — HTTP request debugging](#part-5--http-request-debugging) |
| Database table is missing or wrong | [Part 6 — Database debugging](#part-6--database-debugging) |
| Something is broken and you don't know where to start | [Part 7 — Debugging checklist](#part-7--the-debugging-checklist) |
| You have a specific error message | [Part 8 — Common errors decoded](#part-8--common-error-messages-decoded) |

---

## Part 1 — The Debugging Mindset

### Debugging is a skill, not a talent

Every experienced engineer you've ever seen debug quickly got that way by debugging slowly, many times, until patterns became recognizable. There is no such thing as "being bad at debugging." There is only: do you have a systematic process, or are you guessing?

Guessing is what beginners do. Systematic investigation is what professionals do. This guide gives you the system.

### The scientific method applied to bugs

Debugging is literally just the scientific method:

1. **Observe**: Something is wrong. What exactly? What is the error message, what is the unexpected behavior?
2. **Hypothesize**: Form a specific theory. "I think the user_id is None at this point because the token parsing failed."
3. **Test**: Make the minimum change to verify or disprove your hypothesis. Add a print(), set a breakpoint, check a value.
4. **Observe the result**: Was your hypothesis correct?
5. **Repeat**: If wrong, form a new hypothesis. Never change multiple things at once — you won't know which one fixed it.

The most common mistake interns make is changing multiple things simultaneously and then not knowing why something worked. Change one thing, observe, repeat.

### Reading error messages — the most important skill

Most bugs tell you exactly what is wrong. The problem is that people don't read the error message — they see red text and panic.

**Read from the bottom up.** Python tracebacks show the call stack from outermost to innermost. The bottom is where the problem actually occurred.

#### Anatomy of a real Python traceback

Here is a traceback from a FastAPI application:

```
Traceback (most recent call last):
  File "c:\Users\NValluri\intern\.venv\lib\site-packages\uvicorn\protocols\http\h11_impl.py", line 404, in run_asgi
    result = await app(scope, receive, send)
  File "c:\Users\NValluri\intern\.venv\lib\site-packages\fastapi\applications.py", line 1054, in __call__
    await super().__call__(scope, receive, send)
  File "c:\Users\NValluri\intern\app\routers\users.py", line 47, in get_user
    user = await user_service.get_by_id(user_id)
  File "c:\Users\NValluri\intern\app\services\user_service.py", line 23, in get_by_id
    return await self.repo.find_one(id=user_id)
  File "c:\Users\NValluri\intern\app\repositories\user_repo.py", line 18, in find_one
    result = await session.execute(select(User).where(User.id == id))
sqlalchemy.exc.OperationalError: (asyncpg.exceptions.ConnectionDoesNotExistError) connection was closed in the middle of operation
```

Line by line:

| Line | What it means |
|---|---|
| `Traceback (most recent call last):` | Python is about to show you a call chain. "Most recent call last" means the LAST entry is where the crash happened. |
| `File "...uvicorn/..."` | Uvicorn (the web server) received a request. Not your code yet. |
| `File "...fastapi/..."` | FastAPI processed it. Still not your code. |
| `File "...routers/users.py", line 47, in get_user` | **Your code.** Route handler `get_user` at line 47. |
| `File "...services/user_service.py", line 23, in get_by_id` | **Your code.** Called `get_by_id`. |
| `File "...repositories/user_repo.py", line 18, in find_one` | **Your code.** Called `find_one`. This is where the crash happened. |
| `sqlalchemy.exc.OperationalError: ...connection was closed...` | **The actual error.** Database connection was closed. |

**The useful line is almost always the last one.** That is the error type and message. The lines above it are just showing you the path to get there.

**DO THIS FIRST:** When you see a traceback, scroll to the very bottom. Read that line. Then look at the last few "File" entries that contain your code (not library code).

### Rubber duck debugging

Keep a rubber duck (or any object) on your desk. When you are stuck, explain the problem out loud to the duck, line by line, as if it has never heard of programming. You will very often discover the bug mid-sentence because verbalizing forces you to be precise about your assumptions.

This is not a joke. It works because explaining something out loud requires you to be explicit about every assumption, and bugs usually live in unexamined assumptions.

If you don't have a rubber duck, explain it in a comment block before asking for help. The act of writing the explanation frequently reveals the answer.

### Adding print() is not shameful

Every engineer uses print() for debugging. Senior engineers use print(). Experienced open source maintainers use print(). It is fast, it works, and it requires no setup. Do not feel embarrassed to use it.

The only bad version of print debugging is leaving the debug prints in your production code. Add them, fix the bug, remove them.

---

## Part 2 — Python Debugging Basics

### print() debugging

The fastest way to debug is to print the values you're uncertain about, exactly where you're uncertain about them.

```python
# Bad: not enough information
print(user)

# Better: labeled so you can find it in terminal output
print(f"DEBUG: user={user}")

# Best: shows value AND type (type mismatches are a very common bug)
print(f"DEBUG user_id={user_id!r} type={type(user_id).__name__}")
```

The `!r` format spec calls `repr()` on the value, which shows quotes around strings, `None` vs `'None'`, etc. Very useful for spotting type bugs.

**Strategic placement** — don't spray print everywhere. Put them at:
- The entry point of the function you suspect (to confirm it's even being called)
- Right before the line that crashes (to see the value going in)
- After a data transformation (to confirm the transformation worked)

```python
async def get_user(user_id: int, db: AsyncSession = Depends(get_db)):
    print(f"DEBUG get_user called with user_id={user_id!r} type={type(user_id).__name__}")
    
    user = await user_service.get_by_id(db, user_id)
    print(f"DEBUG user returned: {user!r}")
    
    if user is None:
        print(f"DEBUG user not found for id={user_id}")
        raise HTTPException(status_code=404, detail="User not found")
    
    return user
```

#### Pretty-printing with pprint

When you're debugging a large dict or list, regular print() is unreadable. Use `pprint`:

```python
from pprint import pprint

# Instead of:
print(response_data)  # one long line, impossible to read

# Do this:
pprint(response_data)  # properly indented, much easier to read

# Control indentation depth for deeply nested objects:
pprint(response_data, indent=2, depth=3)
```

This is especially useful when debugging Pydantic model data, API responses, or SQLAlchemy query results.

### Python's built-in debugger (pdb)

`pdb` pauses execution at a point you choose and gives you an interactive prompt where you can inspect any variable, run any Python expression, and step through code line by line.

```python
# Old way (still works everywhere)
import pdb; pdb.set_trace()

# Modern way — Python 3.7+ (preferred)
breakpoint()
```

Put either of these on the line before the code you want to inspect. When Python hits this line, execution pauses and you get a `(Pdb)` prompt in your terminal.

#### pdb commands

| Command | What it does |
|---|---|
| `n` | **next** — run the current line and move to the next one (don't step into function calls) |
| `s` | **step** — step INTO the next function call |
| `c` | **continue** — run until the next breakpoint or the program ends |
| `q` | **quit** — stop execution immediately |
| `l` | **list** — show the current code (10 lines around current position) |
| `ll` | **longlist** — show the full function |
| `p <expr>` | **print** — evaluate and print an expression. `p user_id` |
| `pp <expr>` | **pretty print** — like `p` but formatted. `pp response` |
| `where` | show the full call stack (where am I in the code?) |
| `up` | move up one level in the call stack |
| `down` | move down one level in the call stack |
| `h` | **help** — list all commands |

**Example session:**

```
> c:\Users\NValluri\intern\app\services\user_service.py(23)get_by_id()
-> return await self.repo.find_one(id=user_id)
(Pdb) p user_id
None
(Pdb) where
  ...
  app/routers/users.py(47)get_user()
-> user = await user_service.get_by_id(user_id)
  app/services/user_service.py(23)get_by_id()
-> return await self.repo.find_one(id=user_id)
(Pdb) up
> app/routers/users.py(47)get_user()
-> user = await user_service.get_by_id(user_id)
(Pdb) p user_id
None
```

You can see `user_id` is `None` even in the router. The problem is upstream — the dependency that extracts the user_id from the JWT is returning None.

**Note for FastAPI / async code:** pdb works in async code but you may need to use `asyncio.run()` wrappers or use the VS Code debugger instead (which handles async cleanly).

### logging instead of print()

For anything more than quick one-off debugging, use `logging`. It's the production-grade way to add observability to your code.

```python
import logging

# Get a logger for this module
logger = logging.getLogger(__name__)

# Use it
logger.debug(f"user_id={user_id}")
logger.info("User created successfully")
logger.warning("Rate limit approaching for user_id=%s", user_id)
logger.error("Failed to send email to %s: %s", email, str(e))
```

**Why logging is better than print:**
- You can turn it on/off by changing the log level without touching code
- Each log line automatically includes the module name, making it easy to trace
- In production, log messages go to a log aggregator (CloudWatch, Datadog, etc.)
- You can set different levels for different modules

**Setting log level to DEBUG temporarily:**

```python
# In your app's startup or in a test:
import logging
logging.basicConfig(level=logging.DEBUG)

# Or just for SQLAlchemy:
logging.getLogger("sqlalchemy.engine").setLevel(logging.DEBUG)
```

**Seeing the actual SQL SQLAlchemy generates:**

```python
# In your database.py, during debugging:
engine = create_async_engine(
    DATABASE_URL,
    echo=True,  # Prints every SQL statement to console
)
```

With `echo=True`, every SELECT, INSERT, UPDATE, DELETE that SQLAlchemy runs will be printed to your terminal. This is the fastest way to debug database issues. Turn it off before committing.

---

## Part 3 — VS Code Debugger

The VS Code debugger is a visual interface for pdb-style debugging. It's more comfortable than the terminal for complex sessions.

### Setting a breakpoint

Click in the gutter to the left of a line number (the thin strip between the line numbers and the code). A red dot appears — that's a breakpoint.

When you run the debugger and execution reaches that line, it will pause before running that line. You can then inspect all variables.

To remove a breakpoint, click the red dot again.

### Starting the debugger

Press **F5**. If you don't have a `launch.json`, VS Code will ask what kind of program to debug. Select "Python File" for a simple script.

For FastAPI, you need a `launch.json` (see below).

### The debug toolbar

When paused at a breakpoint, a toolbar appears at the top of the editor:

| Button | Keyboard | What it does |
|---|---|---|
| Continue | F5 | Run until the next breakpoint |
| Step Over | F10 | Run the current line, don't step into calls |
| Step Into | F11 | Step INTO the function being called on this line |
| Step Out | Shift+F11 | Finish the current function and pause at the caller |
| Restart | Ctrl+Shift+F5 | Restart the debug session |
| Stop | Shift+F5 | Stop debugging |

**Step Over vs Step Into:** If the current line calls `user_service.get_by_id(user_id)`:
- Step Over: runs that entire function and stops at the next line in THIS file
- Step Into: goes inside `get_by_id` and stops at its first line

### Inspecting variables

When paused, look at the **Variables** panel on the left sidebar. It shows:
- **Locals**: variables in the current function
- **Globals**: module-level variables
- **Special Variables**: Python built-ins and dunder values

Click the triangle next to an object to expand it and see its attributes. This is extremely useful for inspecting Pydantic models, SQLAlchemy models, and request objects.

### The Watch panel

In the Variables panel, find "Watch" and click the `+` icon. You can enter any Python expression, and it will be evaluated every time execution pauses.

Useful watch expressions:
- `user.is_active` — monitor a specific attribute
- `len(items)` — monitor a list length
- `token.split('.')[1]` — inspect part of a value
- `db.is_active` — check if a database session is still open

### The Debug Console

At the bottom of the screen, find the "Debug Console" tab (next to Terminal). When paused at a breakpoint, you can type any Python expression here and execute it.

This is powerful:
```python
# In Debug Console while paused:
user_id          # inspect variable
type(user_id)    # check type
user.model_dump()  # call a method on a Pydantic model
await db.execute(select(User).where(User.id == 1))  # run arbitrary queries
```

### Conditional breakpoints

Right-click on a red breakpoint dot → **Edit Breakpoint** → enter a condition.

Example: you have a loop processing 1000 users and you only want to pause when user_id is 42:
```
user_id == 42
```

The breakpoint will only trigger when that condition is true. This saves you from hitting Continue 999 times.

### Debugging a FastAPI application

You need a `launch.json` to tell VS Code how to start your FastAPI app in debug mode.

Create `.vscode/launch.json` in your project root:

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Debug FastAPI",
      "type": "python",
      "request": "launch",
      "module": "uvicorn",
      "args": ["app.main:app", "--reload", "--port", "8000"],
      "jinja": true,
      "env": {
        "PYTHONPATH": "${workspaceFolder}"
      },
      "console": "integratedTerminal"
    }
  ]
}
```

Adjust `"app.main:app"` to match where your FastAPI app instance is. If your file is `main.py` at the root and your FastAPI app is named `app`, use `"main:app"`.

**Workflow:**
1. Set a breakpoint inside a route handler
2. Press F5 to start the debug session — Uvicorn starts in the Debug Console
3. Send a request to that endpoint (with curl, Swagger UI, or REST Client)
4. VS Code pauses at your breakpoint
5. Inspect the `request` object, your parameters, anything you want
6. Step through the code
7. Press F5 to continue and let the response be sent

**What to inspect inside a route handler:**
```python
@router.post("/users/")
async def create_user(
    user_data: UserCreateSchema,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    breakpoint()  # Or set a VS Code breakpoint on the next line
    new_user = await user_service.create(db, user_data)
    return new_user
```

When paused here, inspect:
- `user_data` — what Pydantic parsed from the request body
- `user_data.model_dump()` — all fields as a dict
- `current_user` — the authenticated user from the JWT
- `db` — the database session object

---

## Part 4 — FastAPI-Specific Debugging

### Reading FastAPI validation errors (422 Unprocessable Entity)

A 422 response means Pydantic rejected your request body. FastAPI always returns a structured error that tells you exactly what's wrong.

```json
{
  "detail": [
    {
      "type": "missing",
      "loc": ["body", "email"],
      "msg": "Field required",
      "input": {"password": "secret"}
    }
  ]
}
```

Reading this:
- `"type": "missing"` — the field was not provided at all
- `"loc": ["body", "email"]` — the problem is in the **body**, field **email**
- `"msg": "Field required"` — it's required but not there
- `"input": {...}` — what was actually received (useful for checking what you sent)

**Reading `loc`:**
- `["body", "email"]` → missing/invalid field in the request body
- `["query", "page"]` → missing/invalid query parameter
- `["path", "user_id"]` → missing/invalid path parameter
- `["body", "address", "zip_code"]` → nested object validation failure

**Common validation error types:**

```json
// Wrong type (sent string, expected int)
{
  "type": "int_parsing",
  "loc": ["body", "age"],
  "msg": "Input should be a valid integer, unable to parse string as an integer",
  "input": "twenty"
}

// Custom validator failed
{
  "type": "value_error",
  "loc": ["body", "password"],
  "msg": "Value error, Password must be at least 8 characters",
  "input": "abc"
}

// Multiple errors at once (Pydantic validates all fields)
{
  "detail": [
    {"type": "missing", "loc": ["body", "email"], "msg": "Field required"},
    {"type": "missing", "loc": ["body", "username"], "msg": "Field required"}
  ]
}
```

**DO THIS FIRST:** When you get a 422, print the full response body. Don't just look at the status code.

```bash
# curl shows the response body automatically
curl -X POST http://localhost:8000/api/v1/users \
  -H "Content-Type: application/json" \
  -d '{"password": "secret"}'
```

**Swagger UI vs curl for testing:**
- Use **Swagger UI** (`/docs`) first — it shows you the exact schema, validates as you type, and formats the response nicely
- Use **curl** when you need to test exact raw payloads, scripted testing, or headers that Swagger UI doesn't easily support
- Use **REST Client** for saved test scenarios you want to reuse

### Debugging database issues

**Enable SQLAlchemy echo to see the actual SQL:**

```python
# database.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

engine = create_async_engine(
    DATABASE_URL,
    echo=True,       # Log all SQL statements
    echo_pool=True,  # Log connection pool events (optional)
)
```

With `echo=True`, every query prints to console:

```
2024-01-15 10:23:01 INFO sqlalchemy.engine.Engine BEGIN (implicit)
2024-01-15 10:23:01 INFO sqlalchemy.engine.Engine SELECT users.id, users.email, users.hashed_password, users.is_active FROM users WHERE users.email = $1
2024-01-15 10:23:01 INFO sqlalchemy.engine.Engine [cached since 0.002s ago] ('test@example.com',)
2024-01-15 10:23:01 INFO sqlalchemy.engine.Engine COMMIT
```

This shows you:
- The exact SQL (is it doing what you think?)
- The bind parameters (is the value correct?)
- Whether it's using a cached query plan
- When transactions are committed

**Common SQLAlchemy errors and what they mean:**

**`DetachedInstanceError`**
```
sqlalchemy.orm.exc.DetachedInstanceError: Instance <User at 0x...> is not bound to a Session
```
You are accessing a relationship (like `user.posts`) after the database session was closed.

Fix: either access all needed data within the session, or use `selectinload` / `joinedload` to eagerly load the relationship:
```python
from sqlalchemy.orm import selectinload

result = await session.execute(
    select(User).options(selectinload(User.posts)).where(User.id == user_id)
)
user = result.scalar_one_or_none()
# Now user.posts is available even after the session closes
```

**`IntegrityError`**
```
sqlalchemy.exc.IntegrityError: (asyncpg.exceptions.UniqueViolationError) 
duplicate key value violates unique constraint "users_email_key"
```
You tried to insert a record that violates a database constraint. Common causes:
- Duplicate value in a unique column (like email)
- Foreign key references a row that doesn't exist
- Not-null column has no value

Fix: check if the record exists before inserting, or handle the exception:
```python
from sqlalchemy.exc import IntegrityError

try:
    db.add(new_user)
    await db.commit()
except IntegrityError:
    await db.rollback()
    raise HTTPException(status_code=409, detail="Email already registered")
```

**`OperationalError` (connection)**
```
sqlalchemy.exc.OperationalError: (asyncpg.exceptions.ConnectionRefusedError)
could not connect to server: Connection refused
```
PostgreSQL is not running or is not accessible. Fix:
- On Windows: check Services → PostgreSQL is running
- With Docker: `docker ps` and `docker start <postgres_container>`
- Check your `DATABASE_URL` in `.env` — correct host, port, password?

**`ProgrammingError`**
```
sqlalchemy.exc.ProgrammingError: (asyncpg.exceptions.UndefinedTableError)
relation "users" does not exist
```
The table doesn't exist in the database. Fix: run your migrations: `alembic upgrade head`

### Debugging JWT errors

**Manually decoding a JWT:**

A JWT has three base64-encoded parts separated by dots: `header.payload.signature`. You can decode the payload without the secret key to inspect its contents.

```python
import base64
import json

def decode_jwt_payload(token: str) -> dict:
    """Decode JWT payload without verifying signature. For debugging only."""
    # Get the payload part (index 1)
    payload_part = token.split('.')[1]
    
    # Add padding if needed (base64 requires length divisible by 4)
    padding = 4 - len(payload_part) % 4
    if padding != 4:
        payload_part += '=' * padding
    
    decoded = base64.urlsafe_b64decode(payload_part)
    return json.loads(decoded)

# Usage:
token = "eyJhbGc..."
payload = decode_jwt_payload(token)
print(payload)
# {'sub': '42', 'exp': 1705312800, 'iat': 1705309200}
```

**Checking token expiry:**

```python
import time

payload = decode_jwt_payload(token)
exp = payload.get('exp')
now = int(time.time())

print(f"Token expires at: {exp}")
print(f"Current time:     {now}")
print(f"Expired: {now > exp}")
print(f"Seconds remaining: {exp - now}")
```

**Common JWT debugging scenarios:**

1. **`401 Unauthorized` — token is expired**
   - The `exp` claim is in the past
   - Fix: re-login to get a fresh token

2. **`401 Unauthorized` — invalid signature**
   - The token was signed with a different `SECRET_KEY` than the one being used to verify
   - This happens when you change `SECRET_KEY` in `.env` without re-logging in
   - It can also happen in tests if the test fixture uses a different key

3. **`401 Unauthorized` — token not found**
   - The `Authorization` header is missing entirely
   - **DO THIS FIRST:** Check if you're sending `Authorization: Bearer <token>` (note the space after "Bearer")
   - Common mistake: sending `Authorization: <token>` without the "Bearer " prefix
   - Another common mistake: the token has extra whitespace or newlines

4. **`403 Forbidden` after successful auth**
   - The token is valid but the user doesn't have the required role/permission
   - Check what role the user has in the database
   - Check what role the endpoint requires

**Debugging dependency injection:**

When a dependency isn't being called or isn't working, add a temporary raise inside it:

```python
async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    print(f"DEBUG get_current_user called, token={token[:20]}...")
    
    # Temporarily raise to confirm the dependency is being invoked
    # raise HTTPException(status_code=418, detail="DEBUG: dependency called")
    
    # ... rest of your logic
```

If you hit the 418 response, the dependency IS being called. If you don't, there's a problem with how it's wired up in your router.

---

## Part 5 — HTTP Request Debugging

### Using curl to test APIs

`curl` is a command-line tool that sends HTTP requests. It's on every system and is the fastest way to test an endpoint without a browser.

**Basic GET request:**
```bash
curl http://localhost:8000/api/v1/users
```

**POST with JSON body:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password123"}'
```

On Windows PowerShell, use double quotes and escape inner quotes:
```powershell
curl -X POST http://localhost:8000/api/v1/auth/login `
  -H "Content-Type: application/json" `
  -d '{"email":"test@example.com","password":"password123"}'
```

**Authenticated request with JWT:**
```bash
# Store the token in a variable first
TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."

# Then use it
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/users/me
```

**Verbose mode — shows headers:**
```bash
curl -v http://localhost:8000/api/v1/users
```

Verbose output shows:
```
* Connected to localhost (127.0.0.1) port 8000
> GET /api/v1/users HTTP/1.1      <- request line
> Host: localhost:8000             <- request headers
> User-Agent: curl/7.64.1
>
< HTTP/1.1 200 OK                  <- response status
< content-type: application/json   <- response headers
< content-length: 234
<
[{"id": 1, "email": "..."}]        <- response body
```

**Useful curl flags:**

| Flag | Purpose |
|---|---|
| `-X POST` | Set HTTP method |
| `-H "header: value"` | Add a header |
| `-d '{"key":"value"}'` | Request body |
| `-v` | Verbose — show headers |
| `-s` | Silent — suppress progress bar |
| `-o response.json` | Save response body to a file |
| `-w "%{http_code}"` | Print only the HTTP status code |
| `--fail` | Exit with error if HTTP >= 400 |

**Combining flags for clean debugging:**
```bash
curl -s -v -X GET http://localhost:8000/api/v1/users \
  -H "Authorization: Bearer $TOKEN" \
  -o response.json 2>&1 | head -50

# Then read the response:
cat response.json
```

### VS Code REST Client extension

The REST Client extension lets you create `.http` files with saved API requests. This is better than curl for regular testing because you can save your test requests and re-use them.

Install the extension: search "REST Client" by Huachao Mao in the Extensions panel.

Create a file called `test.http` (or `requests/auth.http`) in your project:

```http
@baseUrl = http://localhost:8000/api/v1

### Login
POST {{baseUrl}}/auth/login
Content-Type: application/json

{
  "email": "admin@example.com",
  "password": "password123"
}

### Get current user (replace with actual token from login response)
@token = eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

GET {{baseUrl}}/users/me
Authorization: Bearer {{token}}

### Create a new user (admin only)
POST {{baseUrl}}/users
Authorization: Bearer {{token}}
Content-Type: application/json

{
  "email": "newuser@example.com",
  "username": "newuser",
  "password": "securepassword123",
  "role": "employee"
}

### Get all users with pagination
GET {{baseUrl}}/users?page=1&page_size=10
Authorization: Bearer {{token}}

### Get specific user by ID
GET {{baseUrl}}/users/1
Authorization: Bearer {{token}}
```

Click "Send Request" that appears above each `###` block to run that request. The response appears in a pane to the right.

**Chaining requests with variables:**

REST Client can capture values from responses:

```http
### Login and save token
# @name loginRequest
POST http://localhost:8000/api/v1/auth/login
Content-Type: application/json

{
  "email": "admin@example.com",
  "password": "password123"
}

### Use token from login response
@authToken = {{loginRequest.response.body.access_token}}

GET http://localhost:8000/api/v1/users/me
Authorization: Bearer {{authToken}}
```

### Using Swagger UI (/docs)

FastAPI auto-generates Swagger UI at `http://localhost:8000/docs`. It's built from your Pydantic schemas, so it shows the exact shape of every request and response.

**When to use Swagger UI:**
- First time testing a new endpoint — you can see the schema without reading code
- Checking what fields are required vs optional
- Exploring an API you're unfamiliar with
- Quick one-off tests

**When to use curl/REST Client:**
- Automated or scripted testing
- Testing exact raw payloads (Swagger UI may modify your input)
- Testing error cases with malformed data
- Anything you want to save and repeat

**Authorizing in Swagger UI:**
1. Call the `/auth/login` endpoint through Swagger to get a token
2. Click the **Authorize** button (lock icon, top right)
3. In the "bearerAuth" field, paste your token (without "Bearer " prefix — Swagger adds it)
4. Click Authorize
5. Now all subsequent requests will include the Authorization header

### Chrome DevTools Network tab

When debugging a frontend application calling your FastAPI backend, the Network tab is essential.

**Open DevTools:** Press **F12** (or right-click → Inspect)

Click the **Network** tab. Every HTTP request the browser makes is logged here.

**Finding your API requests:**
- Filter by **Fetch/XHR** to show only API calls (not images, CSS, etc.)
- Or filter by typing your API path in the search box

**Click any request to inspect:**
- **Headers tab**: Request headers (including Authorization), response headers, HTTP method, URL, status code
- **Payload tab**: Request body (what was sent to the server)
- **Response tab**: What the server returned
- **Preview tab**: Formatted JSON response

**DO THIS FIRST when a frontend API call fails:** Check the Network tab. You'll immediately see:
- Was the request sent at all? (If not, it's a frontend bug)
- What URL did it go to? (Common mistake: wrong URL)
- What status code came back?
- What was in the response body?

**Copying a request as curl:**
Right-click any request in the Network tab → **Copy → Copy as cURL**

This copies the exact request with all headers, which you can paste into your terminal to reproduce the failing request outside the browser.

---

## Part 6 — Database Debugging

### psql command-line tool

`psql` is the official PostgreSQL command-line client. It connects directly to the database, which means you can inspect the actual data without going through your application.

**Connect to your database:**
```bash
# Basic connection
psql -U postgres -d hrms_dev

# With host and port (for Docker or remote)
psql -U postgres -h localhost -p 5432 -d hrms_dev
```

**Essential psql commands:**

```sql
-- List all tables in the current database
\dt

-- Describe a table structure (columns, types, constraints)
\d users

-- Detailed description including indexes
\d+ users

-- List all databases
\l

-- Switch to a different database
\c hrms_dev

-- Toggle expanded output (useful for tables with many columns)
\x

-- Show query execution time
\timing

-- Quit psql
\q
```

**Useful queries for debugging:**

```sql
-- Check what's in a table
SELECT * FROM users LIMIT 5;

-- Check if a specific record exists
SELECT id, email, is_active, created_at FROM users WHERE email = 'test@example.com';

-- Count records (is the table empty?)
SELECT COUNT(*) FROM users;

-- Check foreign key relationships
SELECT u.email, r.name AS role 
FROM users u 
JOIN roles r ON u.role_id = r.id 
LIMIT 10;

-- See recent records
SELECT * FROM users ORDER BY created_at DESC LIMIT 10;

-- Check if a migration ran (alembic_version table)
SELECT * FROM alembic_version;

-- See all indexes on a table
SELECT indexname, indexdef FROM pg_indexes WHERE tablename = 'users';
```

**Analyzing slow queries with EXPLAIN ANALYZE:**

```sql
EXPLAIN ANALYZE SELECT * FROM users WHERE email = 'test@example.com';
```

Output:
```
Seq Scan on users  (cost=0.00..25.00 rows=1 width=200) (actual time=0.043..0.045 rows=1 loops=1)
  Filter: ((email)::text = 'test@example.com'::text)
  Rows Removed by Filter: 999
Planning Time: 0.1 ms
Execution Time: 0.1 ms
```

`Seq Scan` means PostgreSQL is reading every row in the table to find the one you want. If your table has millions of rows, this is slow. An index would turn this into an `Index Scan` which is fast.

If you see `Seq Scan` on a column you search frequently (like `email`), you probably need an index:
```sql
CREATE INDEX idx_users_email ON users(email);
```

### pgAdmin 4

pgAdmin is a graphical interface for PostgreSQL. It's useful when you want to visually browse tables, run queries with syntax highlighting, and see query plans as diagrams.

**Connecting pgAdmin to your local PostgreSQL:**
1. Open pgAdmin 4
2. Right-click "Servers" → "Register" → "Server"
3. General tab: Name = "Local Dev"
4. Connection tab:
   - Host: `localhost`
   - Port: `5432`
   - Username: `postgres`
   - Password: your PostgreSQL password
5. Click Save

**Running a query:**
- Expand your server → Databases → your database → right-click → "Query Tool"
- Type your SQL and press F5 or click the Run button

**Viewing table data:**
- Expand Tables → right-click a table → "View/Edit Data" → "All Rows"

**Visual query plan:**
- In the Query Tool, after writing a query, click "Explain" → "Explain Analyze"
- Switch to the "Explain" tab for a visual diagram of how PostgreSQL is executing your query

### Common database problems and fixes

**"relation does not exist"**
```
asyncpg.exceptions.UndefinedTableError: relation "users" does not exist
```
The table hasn't been created. Run your Alembic migrations:
```bash
alembic upgrade head
```
If Alembic is not set up, check your `alembic.ini` and `env.py`.

**"column X of relation Y does not exist"**
Your SQLAlchemy model has a column that doesn't exist in the actual database. This happens when you add a column to your model but forget to create a migration.

Fix:
```bash
# Create a new migration for the change
alembic revision --autogenerate -m "add column x to table y"

# Apply it
alembic upgrade head
```

**"violates not-null constraint"**
You're inserting a row without providing a value for a required (NOT NULL) column. Either provide the value or change the column to allow NULL / have a default.

**"violates foreign key constraint"**
The value you're inserting in a foreign key column doesn't exist in the referenced table. For example, setting `role_id = 99` when there is no role with id 99.

Fix: insert the parent record first, or check that you're using the correct ID.

**"could not connect to server"**
PostgreSQL is not running. 
- On Windows: Win + R → `services.msc` → find PostgreSQL → Start
- With Docker: `docker ps` → find container → `docker start <container_id>`

---

## Part 7 — The Debugging Checklist

Work through this list in order. Most bugs are found within the first 5 steps.

### Step 1: Read the full error message from the bottom up

Open the terminal where your server is running. Scroll to the error. Read the last line first. What does it say, literally? Don't interpret — just read the exact words.

Is there a file path and line number? Go to that line in VS Code.

### Step 2: Google the exact error message in quotes

Copy the specific error (not the full traceback, just the error type and message). Put it in quotes in Google:

```
"sqlalchemy.exc.DetachedInstanceError" FastAPI
"asyncpg.exceptions.UniqueViolationError" SQLAlchemy
```

Putting it in quotes finds exact matches. Adding "FastAPI" or "SQLAlchemy" narrows to relevant results. Stack Overflow usually has your answer.

### Step 3: Confirm your assumptions with print()

Before doing anything complex, confirm that your assumptions about the data are correct.

"I think `user_id` is an integer at this point." → Add `print(f"DEBUG user_id={user_id!r} type={type(user_id)}")` and verify.

"I think this function is being called." → Add `print("DEBUG: function X was called")` and verify.

You will be surprised how often your assumptions are wrong. This is the fastest way to disprove a theory.

### Step 4: Check if the server is running

```bash
curl http://localhost:8000/health
```

If this fails, your server isn't running or is running on a different port. Start it:
```bash
uvicorn app.main:app --reload --port 8000
```

Check the terminal output when the server starts for any startup errors.

### Step 5: Check if the database is accessible

```bash
psql -U postgres -d hrms_dev -c "SELECT 1;"
```

If this fails:
- PostgreSQL isn't running → start it
- Wrong credentials → check `.env` file
- Wrong database name → check `.env` file, check `psql -U postgres -l` to list databases

### Step 6: Check if dependent services are running

```bash
# Check running Docker containers
docker ps

# Is Redis running?
docker ps | findstr redis   # Windows
docker ps | grep redis      # Unix

# Is PostgreSQL in Docker?
docker ps | findstr postgres
```

### Step 7: Check your .env file

Open `.env` and verify every variable is set correctly. Common problems:
- Variable is there but value is wrong (wrong password, wrong database name)
- Variable has a trailing space
- The `.env` file is not being loaded (check your `config.py`)
- You edited `.env` but didn't restart the server

```python
# Quick check — add this to your startup temporarily
import os
print(f"DATABASE_URL: {os.getenv('DATABASE_URL')}")
print(f"SECRET_KEY: {'set' if os.getenv('SECRET_KEY') else 'NOT SET'}")
```

### Step 8: Try the same request in Swagger UI

Open `http://localhost:8000/docs` and try the endpoint there. Swagger UI is a known-good client — if it works in Swagger but not in your frontend/curl, the problem is in how you're constructing the request (headers, body format, etc.).

If it fails in Swagger too, the problem is in your backend code.

### Step 9: Enable SQLAlchemy echo and look at the SQL

```python
# Temporarily in database.py:
engine = create_async_engine(DATABASE_URL, echo=True)
```

Restart the server, retry your request, and watch the terminal. You'll see every SQL statement. Ask: is this the SQL you expected? Are the bind parameters correct? Is the transaction being committed?

### Step 10: Set a breakpoint and inspect state

If all else fails, set a VS Code breakpoint at the beginning of the function that's failing. Send the request. When execution pauses, inspect every variable. Trace through the code step by step.

This is the most thorough approach and will always reveal the problem, but it's slower than the earlier steps. Try the earlier steps first.

---

## Part 8 — Common Error Messages Decoded

### Python / Environment Errors

---

**`ModuleNotFoundError: No module named 'fastapi'`**

What it means: Python can't find the `fastapi` package. Either it's not installed, or your virtual environment is not activated.

How to fix:
```bash
# 1. Activate your virtual environment (Windows)
.venv\Scripts\activate

# 2. Check if fastapi is installed
pip list | findstr fastapi

# 3. If not installed:
pip install fastapi
```

**DO THIS FIRST:** Always activate your venv before running anything. Check the terminal prompt — it should show `(.venv)` at the start.

---

**`Address already in use` / `[Errno 98] Address already in use`**

What it means: Something is already listening on port 8000. Usually a previous server process that wasn't properly stopped.

How to fix on Windows:
```powershell
# Find what's using port 8000
netstat -ano | findstr :8000

# The last column is the PID. Kill it:
taskkill /PID <pid_number> /F
```

How to fix on Unix/Mac:
```bash
lsof -ti :8000 | xargs kill -9
```

Or just use a different port: `uvicorn app.main:app --port 8001`

---

**`ImportError: cannot import name 'X' from 'Y'`**

What it means: The name you're trying to import doesn't exist in that module, or there's a circular import.

How to fix:
1. Check the spelling — is `X` spelled exactly right?
2. Is `X` actually defined in module `Y`? Open `Y` and search.
3. Check for circular imports: A imports from B, B imports from A.

---

**`RecursionError: maximum recursion depth exceeded`**

What it means: A function is calling itself (directly or indirectly) without a base case. Often happens with `__repr__` or `__str__` on models that reference each other.

---

### FastAPI / HTTP Errors

---

**`422 Unprocessable Entity`**

What it means: Pydantic validation failed. The request body, query params, or path params don't match the schema.

How to fix: Read the `detail` field in the response body. It tells you exactly which field failed and why. See [Part 4](#reading-fastapi-validation-errors-422-unprocessable-entity) for full details.

```bash
# See the full error:
curl -X POST http://localhost:8000/api/v1/users \
  -H "Content-Type: application/json" \
  -d '{"wrong_field": "value"}'
# Response: {"detail": [{"type": "missing", "loc": ["body", "email"], ...}]}
```

---

**`401 Unauthorized` with no detail**

What it means: The Authorization header is missing entirely.

How to fix: Make sure you're sending the header:
```bash
curl -H "Authorization: Bearer eyJhbGc..." http://localhost:8000/api/v1/users/me
```

Common mistake: `Authorization: eyJhbGc...` (missing "Bearer " prefix).

---

**`401 Unauthorized` with "Could not validate credentials"**

What it means: The token is present but invalid — expired, tampered, or signed with the wrong key.

How to fix:
1. Decode the token payload and check the `exp` claim (see [JWT debugging](#debugging-jwt-errors))
2. If expired: re-login
3. If not expired: check that `SECRET_KEY` in your `.env` is the same one used to sign the token

---

**`403 Forbidden`**

What it means: Authentication succeeded (valid token) but the user doesn't have permission to access this resource.

How to fix:
1. Check what role the user has in the database
2. Check what role the endpoint requires
3. Check your `rbac_dependencies.py` — is the role check correct?

---

**`404 Not Found` for a route you defined**

What it means: The URL doesn't match any route. Often a path mismatch.

How to fix:
1. Check the URL: is the path prefix correct? (e.g., `/api/v1/users` not `/users`)
2. Check your router is included in `main.py` with the correct prefix
3. Visit `/docs` to see all registered routes

---

**`500 Internal Server Error`**

What it means: An unhandled exception occurred in your code.

How to fix: Look at the server terminal output. The full traceback will be there. The 500 response to the client deliberately doesn't show the error (security), but your terminal always does.

---

### SQLAlchemy / Database Errors

---

**`sqlalchemy.exc.OperationalError: could not connect to server`**

What it means: Python can't reach PostgreSQL.

How to fix:
```bash
# Is PostgreSQL running?
pg_isready -U postgres

# If using Docker:
docker ps | findstr postgres
docker start <container_name>
```

Check `DATABASE_URL` in `.env`:
```
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/hrms_dev
```

---

**`sqlalchemy.orm.exc.DetachedInstanceError`**

What it means: You're trying to access a relationship (like `user.posts`) after the SQLAlchemy session that loaded the object was closed.

How to fix:
```python
# Option 1: Eagerly load the relationship
from sqlalchemy.orm import selectinload

result = await session.execute(
    select(User)
    .options(selectinload(User.posts))
    .where(User.id == user_id)
)

# Option 2: Access everything you need within the session
async with AsyncSession(engine) as session:
    user = await session.get(User, user_id)
    posts = user.posts  # Access HERE, while session is open
    return {"user": user, "posts": posts}  # Don't return the ORM object directly
```

---

**`asyncpg.exceptions.UniqueViolationError` / `IntegrityError`**

What it means: Duplicate value in a unique column, or foreign key violation.

How to fix: Handle the exception and return an appropriate HTTP error:
```python
from sqlalchemy.exc import IntegrityError

try:
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user
except IntegrityError as e:
    await db.rollback()
    if "users_email_key" in str(e):
        raise HTTPException(status_code=409, detail="Email already registered")
    raise HTTPException(status_code=409, detail="Integrity constraint violated")
```

---

**`asyncpg.exceptions.UndefinedTableError: relation "X" does not exist`**

What it means: The table doesn't exist in the database.

How to fix:
```bash
# Run all pending migrations
alembic upgrade head

# Check current migration version
alembic current

# Check what migrations exist
alembic history
```

---

**`alembic.util.exc.CommandError: Can't locate revision identified by '...'`**

What it means: The migration version in your database doesn't match any migration file. This happens when you delete migration files after they've been applied.

How to fix: This is tricky. Options:
1. Reset the database to a clean state (only in dev): drop and recreate the database
2. Manually update the `alembic_version` table to point to a valid revision

---

**`sqlalchemy.exc.MissingGreenlet`**

What it means: You're mixing sync and async SQLAlchemy. You're calling an async session operation without `await`, or using a sync session in async code.

How to fix:
```python
# Wrong (sync call in async context):
result = session.execute(select(User))

# Right:
result = await session.execute(select(User))
```

---

**`sqlalchemy.exc.ProgrammingError: column "X" of relation "Y" does not exist`**

What it means: Your SQLAlchemy model references a column that doesn't exist in the database. You probably added the column to the model but didn't create or run a migration.

How to fix:
```bash
alembic revision --autogenerate -m "add column x to users"
alembic upgrade head
```

---

### Docker / Environment Errors

---

**`docker: Error response from daemon: Ports are not available`**

What it means: The port you're trying to map is already in use on your host machine.

How to fix: Either stop the process using that port, or change the port mapping in `docker-compose.yml`:
```yaml
ports:
  - "5433:5432"  # Use 5433 on your machine instead of 5432
```

---

**`.env file not being loaded`**

What it means: Your `.env` file is either not in the right location, not being read, or the variable names don't match.

How to fix:
```python
# Check in your config.py / settings.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    secret_key: str
    
    class Config:
        env_file = ".env"        # Make sure this path is correct
        env_file_encoding = "utf-8"

# Debug: print what was loaded
settings = Settings()
print(f"DB URL: {settings.database_url}")
```

Run your app from the directory that contains the `.env` file, or provide an absolute path.

---

### Windows-Specific Issues

---

**`The term 'uvicorn' is not recognized`**

What it means: The virtual environment is not activated.

How to fix:
```powershell
# Activate the venv
.venv\Scripts\activate

# Verify it's activated (you should see (.venv) in the prompt)
# Then run:
uvicorn app.main:app --reload
```

---

**`[WinError 10061] No connection could be made because the target machine actively refused it`**

What it means: Nothing is listening on the port you're trying to connect to.

How to fix: Start the service. If it's PostgreSQL in Docker:
```bash
docker-compose up -d postgres
```

---

**`SSL SYSCALL error: EOF detected` in psql**

What it means: PostgreSQL closed the connection unexpectedly. Often a memory issue or PostgreSQL is configured to require SSL.

How to fix: Add `sslmode=disable` to your connection:
```
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/hrms_dev?ssl=false
```

---

## Appendix — Useful One-Liners

```bash
# Check Python version
python --version

# Check installed packages
pip list

# Check if a specific package is installed
pip show fastapi

# Run Python with one line
python -c "import fastapi; print(fastapi.__version__)"

# Watch server logs in real-time (Unix)
tail -f app.log

# Find which process is using a port (Windows)
netstat -ano | findstr :8000

# Kill a process by PID (Windows)
taskkill /PID 12345 /F

# Check Docker container logs
docker logs <container_name> --tail 50 -f

# Reset database and re-run all migrations
alembic downgrade base && alembic upgrade head

# Generate a secure random secret key
python -c "import secrets; print(secrets.token_hex(32))"

# Decode a JWT payload (base64) in Python
python -c "
import base64, json, sys
token = sys.argv[1]
p = token.split('.')[1]
p += '=' * (4 - len(p) % 4)
print(json.dumps(json.loads(base64.urlsafe_b64decode(p)), indent=2))
" "eyJhbGc..."
```

---

*End of debugging guide. When in doubt, read the error message again — slowly.*
