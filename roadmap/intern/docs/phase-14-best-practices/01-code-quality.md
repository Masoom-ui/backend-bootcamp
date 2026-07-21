# Code Quality & Naming Conventions

## Table of Contents
- [Python Naming Conventions](#python-naming-conventions)
- [FastAPI and Backend-Specific Naming](#fastapi-and-backend-specific-naming)
- [Configuration Management](#configuration-management)
- [Error Handling Conventions](#error-handling-conventions)
- [Code Review Guidelines](#code-review-guidelines)
- [Git Commit Conventions](#git-commit-conventions)

---

## Python Naming Conventions

Naming is one of the most consequential decisions you make when writing code. Good names make code self-documenting; bad names require comments to explain what should be obvious.

Python's naming conventions are defined in PEP 8. They exist so that every Python developer reading any Python code has the same expectations.

### Variables and Functions: `snake_case`

```python
# GOOD
user_id = 123
max_retry_count = 3
current_timestamp = datetime.utcnow()

def get_user_by_email(email: str) -> User:
    ...

def calculate_order_total(line_items: list[LineItem]) -> Decimal:
    ...

# BAD
userId = 123           # camelCase — this is Java/JavaScript style
MaxRetryCount = 3      # PascalCase — reserved for classes
currenttimestamp = ... # no separator — unreadable
```

### Classes: `PascalCase`

```python
# GOOD
class UserRepository:
    ...

class EmailVerificationToken:
    ...

class HTTPStatusCode:           # acronyms: capitalise each letter
    ...

# BAD
class user_repository:          # snake_case — looks like a function
class emailverificationtoken:   # no separation — unreadable
class Emailverificationtoken:   # inconsistent capitalisation
```

### Constants: `SCREAMING_SNAKE_CASE`

Constants are values that never change during program execution. Define them at the module level.

```python
# GOOD
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024   # 10MB
DEFAULT_PAGE_SIZE = 20
JWT_ALGORITHM = "HS256"
ALLOWED_IMAGE_TYPES = frozenset({"image/jpeg", "image/png", "image/webp"})

# BAD
maxFileSizeBytes = 10 * 1024 * 1024     # camelCase — not a constant
max_file_size = 10 * 1024 * 1024        # snake_case — looks like a variable
```

### Private Members: `_single_underscore` and `__double_underscore`

```python
class UserService:
    def __init__(self, repo: UserRepository):
        self._repo = repo        # "private" by convention — accessible but signals "don't touch"
        self.__secret = "abc"    # name-mangled — becomes _UserService__secret

    def get_user(self, user_id: int) -> User:
        return self._repo.get(user_id)  # public method

    def _validate_email(self, email: str) -> bool:  # "private" helper
        ...

# Single underscore: "I am internal, avoid direct access, but I trust you"
# Double underscore: "I actively prevent subclass access"

# In practice: use _single_underscore for private, almost never need __double
```

### Naming Rules: Be Descriptive, Avoid Abbreviations

The purpose of a name is to communicate intent. Abbreviations save keystrokes but cost comprehension.

```python
# BAD — what is uid? Is it user_id, unique_id, something else?
def get_usr_by_uid(uid: int) -> Usr:
    ...

# GOOD — no ambiguity
def get_user_by_id(user_id: int) -> User:
    ...

# BAD — what does this function return?
def proc_ord(o: dict) -> dict:
    ...

# GOOD — self-documenting
def process_order(order_data: dict) -> OrderResponse:
    ...

# BAD — which count? Of what?
cnt = db.query(User).count()

# GOOD
total_user_count = db.query(User).count()
active_user_count = db.query(User).filter(User.is_active == True).count()
```

**Acceptable abbreviations** (universally understood):
- `db` for database session
- `id` for identifier
- `url` for URL
- `cfg` for config (in very tight scopes)
- `i`, `j` for loop counters (only in very small loops)

**Unacceptable abbreviations** in production code:
- `usr` for user
- `ord` for order
- `p` for product or product_id
- `tmp` unless it literally is temporary

### Loop Variable Names

```python
# BAD — 'i' is fine in trivial loops, but never in business logic
for i in users:
    send_welcome_email(i)

# GOOD — the variable name tells you what the object represents
for user in users:
    send_welcome_email(user)

# BAD — nested loops with meaningless names
for i in orders:
    for j in i.items:
        ...

# GOOD
for order in orders:
    for line_item in order.line_items:
        ...
```

### Boolean Variable Names: Use `is_`, `has_`, `can_`, `should_`

```python
# BAD — boolean meaning is ambiguous
active = True
verified = True
admin = False

# GOOD — unambiguously boolean
is_active = True
is_verified = True
is_admin = False
has_subscription = True
can_delete = False
should_send_notification = True
```

---

## FastAPI and Backend-Specific Naming

### Endpoint Naming: Nouns, Not Verbs

REST uses HTTP verbs (GET, POST, PUT, DELETE). Your URL should identify the **resource**, not the action.

```python
# BAD — verbs in URLs
@router.post("/create-user")
@router.get("/get-user/{id}")
@router.post("/delete-user/{id}")

# GOOD — nouns + HTTP verbs
@router.post("/users")          # POST = create
@router.get("/users/{user_id}") # GET = read
@router.patch("/users/{user_id}") # PATCH = partial update
@router.delete("/users/{user_id}") # DELETE = remove
```

```python
# BAD — endpoint naming anti-patterns
/api/processOrder       # verb, camelCase
/api/order_processing   # verb
/api/getActiveUsers     # verb

# GOOD
/api/orders             # collection
/api/orders/{order_id}  # individual resource
/api/users?is_active=true  # filtering via query params
```

### Schema Naming: Action + Resource

Pydantic schemas should encode both the resource type and the intended action:

```python
# GOOD — clear intent at every usage site
class UserCreate(BaseModel):    # For POST /users
    email: str
    password: str
    name: str

class UserUpdate(BaseModel):    # For PATCH /users/{id}
    name: str | None = None
    avatar_url: str | None = None

class UserResponse(BaseModel):  # Returned to clients
    id: int
    email: str
    name: str
    created_at: datetime

class UserInDB(BaseModel):      # Internal, includes sensitive fields
    id: int
    email: str
    hashed_password: str        # Never in UserResponse

# BAD — unclear what context these are used in
class User(BaseModel):
    ...

class UserSchema(BaseModel):
    ...

class UserDTO(BaseModel):  # DTO is a Java-ism, not idiomatic Python
    ...
```

### Service Naming

Services contain business logic. Name them `{Resource}Service`:

```python
# GOOD
class UserService:
    async def create_user(self, data: UserCreate) -> User: ...
    async def verify_email(self, token: str) -> bool: ...
    async def deactivate_user(self, user_id: int) -> None: ...

class AuthService:
    async def login(self, credentials: LoginCredentials) -> TokenPair: ...
    async def refresh_token(self, refresh_token: str) -> TokenPair: ...
    async def logout(self, token: str) -> None: ...

class OrderService:
    async def place_order(self, cart: Cart, user_id: int) -> Order: ...
    async def cancel_order(self, order_id: int, reason: str) -> None: ...

# BAD
class Users:           # Ambiguous — is this a service or a collection?
    ...

class Helpers:         # Too generic — what does this help with?
    ...

class Manager:         # "Manager" should be reserved for connection managers, etc.
    ...
```

### Repository Naming

Repositories handle data access. Name them `{Resource}Repository`:

```python
# GOOD
class UserRepository:
    async def get_by_id(self, user_id: int) -> User | None: ...
    async def get_by_email(self, email: str) -> User | None: ...
    async def create(self, data: UserCreate) -> User: ...
    async def update(self, user_id: int, data: UserUpdate) -> User: ...
    async def delete(self, user_id: int) -> None: ...
    async def list(self, limit: int, offset: int) -> list[User]: ...

# BAD
class UserDB:          # "DB" is an implementation detail, not a contract
    ...

class UserDataAccess:  # Verbose without adding clarity
    ...
```

### Dependency Naming

FastAPI dependencies should describe what they provide:

```python
# GOOD — names describe what you get from the dependency
async def get_db() -> AsyncSession: ...
async def get_current_user(token: str = Depends(oauth2_scheme)) -> User: ...
async def get_current_active_user(user: User = Depends(get_current_user)) -> User: ...
async def require_admin(user: User = Depends(get_current_user)) -> User: ...
async def require_permission(permission: str) -> Callable: ...
async def get_redis() -> aioredis.Redis: ...
async def get_storage() -> StorageProtocol: ...

# BAD — names do not describe what you get
async def auth() -> User: ...          # what kind of auth?
async def check() -> User: ...         # check what?
async def dep_user() -> User: ...      # "dep_" prefix adds nothing
```

---

## Configuration Management

### The Problem with Raw `os.getenv()`

```python
# BAD — scattered, no validation, no type safety, no defaults
DATABASE_URL = os.getenv("DATABASE_URL")  # Could be None! Crashes at runtime
MAX_CONNECTIONS = int(os.getenv("MAX_CONNECTIONS", "10"))  # Manual parsing
DEBUG = os.getenv("DEBUG", "false").lower() == "true"  # Error-prone parsing
```

What happens when someone sets `MAX_CONNECTIONS=ten` in the environment? Your app crashes with a confusing `ValueError`. What if `DATABASE_URL` is not set? Your app crashes when it first tries to connect to the database, not at startup.

### pydantic-settings: The Right Way

```python
# config.py
from pydantic import AnyUrl, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",           # Load .env file
        env_file_encoding="utf-8",
        case_sensitive=False,      # DATABASE_URL or database_url both work
        extra="ignore",            # Ignore unknown env vars
    )

    # Application
    APP_NAME: str = "MyAPI"
    DEBUG: bool = False
    ENVIRONMENT: str = Field(default="production", pattern="^(development|staging|production)$")

    # Database
    DATABASE_URL: str  # Required — no default, fails at startup if missing
    DB_POOL_SIZE: int = Field(default=10, ge=1, le=100)
    DB_MAX_OVERFLOW: int = Field(default=20, ge=0)

    # Redis
    REDIS_URL: str = "redis://localhost:6379"

    # Security
    SECRET_KEY: str  # Required
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRY_MINUTES: int = Field(default=30, ge=1)
    ALLOWED_ORIGINS: list[str] = ["http://localhost:3000"]

    # AWS S3
    AWS_ACCESS_KEY_ID: str | None = None
    AWS_SECRET_ACCESS_KEY: str | None = None
    S3_BUCKET: str | None = None
    S3_ENDPOINT_URL: str | None = None  # None for real AWS; set for MinIO

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters")
        return v

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        if not v.startswith(("postgresql", "sqlite")):
            raise ValueError("DATABASE_URL must be a PostgreSQL or SQLite URL")
        return v


# Singleton instance — import this everywhere
settings = Settings()
```

Usage throughout the app:
```python
from app.core.config import settings

# In database setup
engine = create_async_engine(settings.DATABASE_URL, pool_size=settings.DB_POOL_SIZE)

# In JWT auth
token = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

# In conditional behaviour
if settings.DEBUG:
    logger.setLevel(logging.DEBUG)
```

### Environment-Specific Settings

```python
class DevelopmentSettings(Settings):
    DEBUG: bool = True
    ENVIRONMENT: str = "development"

class StagingSettings(Settings):
    DEBUG: bool = False
    ENVIRONMENT: str = "staging"

class ProductionSettings(Settings):
    DEBUG: bool = False
    ENVIRONMENT: str = "production"

    @field_validator("ALLOWED_ORIGINS")
    @classmethod
    def require_real_origins(cls, v: list[str]) -> list[str]:
        if any("localhost" in origin for origin in v):
            raise ValueError("Production ALLOWED_ORIGINS must not include localhost")
        return v


def get_settings() -> Settings:
    env = os.getenv("ENVIRONMENT", "production").lower()
    mapping = {
        "development": DevelopmentSettings,
        "staging": StagingSettings,
        "production": ProductionSettings,
    }
    return mapping.get(env, ProductionSettings)()

settings = get_settings()
```

### Feature Flags

```python
class Settings(BaseSettings):
    # Feature flags — enable/disable without deploys
    FEATURE_NEW_CHECKOUT: bool = False
    FEATURE_AI_RECOMMENDATIONS: bool = False
    FEATURE_DARK_MODE: bool = True
```

Usage:
```python
@router.post("/checkout")
async def checkout(...):
    if settings.FEATURE_NEW_CHECKOUT:
        return await new_checkout_flow(...)
    return await legacy_checkout_flow(...)
```

---

## Error Handling Conventions

### The Golden Rule: Never Return 200 with an Error in the Body

```python
# BAD — this is an anti-pattern seen in many old APIs
@router.post("/login")
async def login(credentials: LoginCredentials):
    user = await auth_service.login(credentials)
    if user is None:
        return {"success": False, "error": "Invalid credentials"}  # 200 with error!
    return {"success": True, "token": create_token(user)}

# GOOD — use correct HTTP status codes
@router.post("/login")
async def login(credentials: LoginCredentials):
    user = await auth_service.login(credentials)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return {"token": create_token(user)}
```

The HTTP status code IS the error signal. Clients check status codes; parsing response bodies for `{"success": false}` is fragile and inconsistent.

### Structured Error Responses

All errors should have the same shape:

```python
# Define a standard error response model
class ErrorDetail(BaseModel):
    code: str        # Machine-readable error code
    message: str     # Human-readable message
    field: str | None = None  # For validation errors

class ErrorResponse(BaseModel):
    error: ErrorDetail
    request_id: str  # For correlating logs

# Example responses:
# 400: {"error": {"code": "VALIDATION_ERROR", "message": "email is invalid", "field": "email"}}
# 401: {"error": {"code": "UNAUTHORIZED", "message": "Token expired"}}
# 404: {"error": {"code": "NOT_FOUND", "message": "User 123 not found"}}
# 429: {"error": {"code": "RATE_LIMITED", "message": "Too many requests"}}
```

### Custom Exception Hierarchy

See `code-refs/phase-14-best-practices/exceptions.py` for a full implementation. The pattern:

```python
class AppError(Exception):
    """Base for all application exceptions."""
    status_code: int = 500
    error_code: str = "INTERNAL_ERROR"

class NotFoundError(AppError):
    status_code = 404
    error_code = "NOT_FOUND"

class ValidationError(AppError):
    status_code = 400
    error_code = "VALIDATION_ERROR"

class AuthenticationError(AppError):
    status_code = 401
    error_code = "UNAUTHORIZED"

class AuthorizationError(AppError):
    status_code = 403
    error_code = "FORBIDDEN"
```

---

## Code Review Guidelines

### PR Size

Ideal PR size: **under 400 lines changed**. Research shows that reviewers lose effectiveness above 200–400 lines. Very large PRs:
- Receive fewer comments (reviewers get fatigued)
- Contain more bugs that slip through
- Take longer to merge (blocking the author)
- Are harder to roll back

If your feature requires more than 400 lines, split it:
- First PR: data model changes + migrations
- Second PR: service layer
- Third PR: API routes and schemas

### PR Description Template

```markdown
## What
Brief description of the change.

## Why
Why this change is needed (link to ticket/issue).

## How
Key implementation decisions and alternatives considered.

## Testing
How to manually test this, and which automated tests cover it.

## Checklist
- [ ] Tests added/updated
- [ ] Documentation updated (if API changes)
- [ ] No secrets or credentials in code
- [ ] Migrations are reversible
- [ ] Breaking change? (requires version bump)
```

### What Reviewers Should Check

**Correctness:**
- Does the code do what the PR description says?
- Are edge cases handled? (empty inputs, None, zero, max values)
- Are error cases handled?

**Security:**
- Are inputs validated/sanitized?
- Are authorisation checks in place?
- Could this expose sensitive data?
- SQL injection, XSS, IDOR risks?

**Performance:**
- N+1 query patterns?
- Missing database indexes?
- Unbounded queries (no LIMIT)?
- Blocking operations in async context?

**Maintainability:**
- Is the code understandable without extensive comments?
- Are names descriptive?
- Is logic appropriately broken into functions?

**Tests:**
- Do tests cover the happy path?
- Do tests cover error cases?
- Are tests testing behaviour, not implementation?

---

## Git Commit Conventions

### Conventional Commits

The Conventional Commits specification creates a structured format for commit messages that makes the history readable and enables automated tooling (changelog generation, semantic versioning automation).

Format:
```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

Types:
| Type | When to use |
|---|---|
| `feat` | A new feature |
| `fix` | A bug fix |
| `docs` | Documentation changes only |
| `style` | Formatting, no logic changes |
| `refactor` | Code restructure without feature/fix |
| `test` | Adding or modifying tests |
| `perf` | Performance improvement |
| `chore` | Build process, dependency updates |
| `ci` | CI/CD configuration changes |

Examples:
```
feat(auth): add email verification flow

fix(users): prevent duplicate user creation on race condition

Adds a unique constraint on email + handles UniqueViolation exception
gracefully, returning 409 Conflict instead of 500.

Closes #142

---

docs(api): update /users endpoint documentation with examples

---

perf(queries): add index on users.email for faster lookups

Reduces login query time from 45ms to 2ms at 100K users.

---

chore: upgrade SQLAlchemy from 2.0.15 to 2.0.22
```

### Atomic Commits

Each commit should represent one logical change. It should be possible to revert any commit without breaking unrelated things.

```
# BAD — one giant commit
feat: add user profiles, email verification, password reset, and admin dashboard

# GOOD — atomic commits
feat(users): add user profile model and migration
feat(users): implement profile CRUD API
feat(auth): add email verification token generation
feat(auth): add email verification endpoint and Celery task
feat(auth): add password reset flow
feat(admin): add admin user listing endpoint
```

### When to Squash

Squash commits when you have "work in progress" commits that do not add value to the history:
```
# Squash these WIP commits before merging
feat: add user profiles
fix: forgot to add test
fix: typo
fix: actually fix the test
fix: linter errors

# Into this clean history
feat(users): add user profile endpoint with tests
```

---

## Summary: The Standard to Hold Yourself To

When you write code, ask:
1. If a new team member read this tomorrow, would they understand it without asking me?
2. Is every name the most accurate name I could give?
3. If this fails, will the error message tell the responder what happened?
4. If I need to change this six months from now, will the tests catch regressions?

If the answer to any of these is "no," the code is not done yet.

---

*Next: [Documentation, OpenAPI & Semantic Versioning](./02-documentation-and-versioning.md)*
