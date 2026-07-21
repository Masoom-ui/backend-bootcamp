# 🟢 Easy — Layered Architecture

## What Is Software Architecture?

Software architecture is the set of decisions about how to **organize code** so that it can be:
- Changed without fear of unintended consequences
- Tested in isolation without running external services
- Understood by a new engineer within minutes, not days
- Extended with new features without rewriting existing code

The most important outcome of good architecture is **changeability**. Requirements change. Your code must be able to change too.

---

## The Layered Architecture Pattern

The layered (or N-tier) architecture is the most widely used pattern in web applications. Every major framework — Django, Rails, Spring, Laravel — encourages it.

The rule: **each layer only communicates with the layer directly below it**. Data flows down; results flow up.

```
┌─────────────────────────────────────────────────────────────────────┐
│                    LAYERED ARCHITECTURE                             │
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │              PRESENTATION LAYER                             │   │
│  │  FastAPI routers, Pydantic schemas, HTTP request/response   │   │
│  │  "Translate HTTP ↔ domain objects"                          │   │
│  └───────────────────────────┬─────────────────────────────────┘   │
│                              │  calls                              │
│                              ▼                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │              SERVICE LAYER                                  │   │
│  │  Business logic, validation rules, orchestration            │   │
│  │  "What the app actually does"                               │   │
│  └───────────────────────────┬─────────────────────────────────┘   │
│                              │  calls                              │
│                              ▼                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │              REPOSITORY LAYER                               │   │
│  │  Database queries, ORM operations, SQL                      │   │
│  │  "How data is stored and retrieved"                         │   │
│  └───────────────────────────┬─────────────────────────────────┘   │
│                              │  queries                            │
│                              ▼                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                   DATABASE                                  │   │
│  │  PostgreSQL / MySQL / SQLite                                │   │
│  └─────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
```

**The most important rule**: The service layer must NOT know that FastAPI exists. The router must NOT know that PostgreSQL exists.

---

## Why We Separate Layers

### 1. Testability

With proper layers, you can test business logic **without a database**:

```python
# ✅ With layered architecture — no database needed
def test_cannot_register_duplicate_email():
    repo = MockUserRepository()  # In-memory fake, no DB
    repo.add_existing_user(email="alice@example.com")

    service = UserService(repo)

    with pytest.raises(DuplicateEmailError):
        await service.register(UserCreate(email="alice@example.com", password="..."))

# ❌ Without layered architecture — DB required for every test
def test_cannot_register_duplicate_email():
    # Must spin up test database, run migrations, seed data...
    # Tests take 10 seconds instead of 0.01 seconds
```

### 2. Maintainability — Single Responsibility

Each layer has exactly one reason to change:
- **Router changes** when the API contract changes (new endpoints, new fields)
- **Service changes** when business rules change (new validation, new workflow)
- **Repository changes** when the database changes (new tables, SQL optimization)

### 3. Replaceability

You can swap the database without touching business logic:

```python
# Switch from PostgreSQL to DynamoDB?
# Replace UserRepository — nothing else changes.

# Switch from FastAPI to Flask?
# Replace routers — nothing else changes.

# This is only possible because layers are separated.
```

---

## Concrete Example: User Registration

Trace the complete path of a `POST /users/register` request through all layers.

### Step 1: Router (Presentation Layer)

```python
# routers/users.py
from fastapi import APIRouter, Depends, status
from schemas.user_schemas import UserCreate, UserResponse
from services.user_service import UserService

router = APIRouter(prefix="/users", tags=["users"])

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    user_data: UserCreate,                    # Pydantic validates the request body
    service: UserService = Depends(get_user_service),
) -> UserResponse:
    """
    Router's job: receive request, call service, return response.
    NO business logic here. NO database calls here.
    """
    new_user = await service.register(user_data)
    return new_user
```

**What the router does**:
- Receives the HTTP request
- Pydantic automatically validates/parses the request body
- Calls the service method
- Returns the response (Pydantic serializes it)

**What the router does NOT do**:
- Validate email uniqueness (that is business logic → Service)
- Hash the password (that is business logic → Service)
- Write to the database (that is data access → Repository)

---

### Step 2: Service (Business Logic Layer)

```python
# services/user_service.py
from repositories.user_repository import UserRepository
from schemas.user_schemas import UserCreate, UserResponse
from models.user_model import User
from auth.hashing import hash_password
from exceptions import DuplicateEmailError

class UserService:
    def __init__(self, repo: UserRepository) -> None:
        self._repo = repo

    async def register(self, user_data: UserCreate) -> UserResponse:
        """
        Service's job: enforce business rules, orchestrate data operations.
        NO HTTP knowledge here. NO raw SQL here.
        """
        # Business rule 1: email must be unique
        existing = await self._repo.find_by_email(user_data.email)
        if existing:
            raise DuplicateEmailError(f"Email {user_data.email} is already registered.")

        # Business rule 2: password must be hashed before storage
        hashed = hash_password(user_data.password)

        # Business rule 3: new users start as inactive until email verified
        user = User(
            email=user_data.email,
            hashed_password=hashed,
            is_active=False,           # ← business rule
        )

        created = await self._repo.create(user)

        # Business rule 4: send verification email (orchestration)
        await self._send_verification_email(created.email)

        return UserResponse.model_validate(created)

    async def _send_verification_email(self, email: str) -> None:
        # Delegates to email service (another layer concern)
        ...
```

**What the service does**:
- Enforces all business rules (uniqueness, password hashing, initial state)
- Orchestrates multiple operations (create user, send email)
- Translates between domain objects and response schemas

**What the service does NOT do**:
- Know about HTTP status codes (that is the router's concern)
- Write raw SQL (that is the repository's concern)

---

### Step 3: Repository (Data Access Layer)

```python
# repositories/user_repository.py
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from models.user_model import User

class UserRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def find_by_email(self, email: str) -> User | None:
        """
        Repository's job: translate between the service's domain objects
        and the database. All SQL lives here.
        """
        stmt = select(User).where(User.email == email)
        result = await self._db.execute(stmt)
        return result.scalar_one_or_none()

    async def create(self, user: User) -> User:
        self._db.add(user)
        await self._db.commit()
        await self._db.refresh(user)
        return user

    async def find_by_id(self, user_id: int) -> User | None:
        return await self._db.get(User, user_id)
```

**What the repository does**:
- Executes SQL queries (via SQLAlchemy ORM)
- Translates database rows into domain objects (User model)
- Commits transactions

**What the repository does NOT do**:
- Validate business rules (that is the service's concern)
- Know about HTTP (that is the router's concern)

---

## What Goes In Each Layer

### Presentation Layer
- FastAPI router functions (`@router.get`, `@router.post`, etc.)
- Pydantic schemas (`UserCreate`, `UserResponse`)
- HTTP status codes and error responses
- Authentication dependencies (`Depends(get_current_user)`)
- Pagination parameters (`skip`, `limit`)

### Service Layer
- Business validation rules ("email must be unique", "user must be active")
- Password hashing
- Event triggering ("send welcome email on registration")
- Complex calculations and transformations
- Orchestrating multiple repository calls in one transaction

### Repository Layer
- All SQLAlchemy queries (`select`, `insert`, `update`, `delete`)
- Joins and aggregations
- Transactions (`commit`, `rollback`)
- All raw SQL via `text()`

---

## Folder Structure for Layered Architecture

```
project/
├── api/
│   └── v1/
│       └── routers/
│           ├── users.py         ← Presentation layer
│           ├── reports.py
│           └── __init__.py
├── services/
│   ├── user_service.py          ← Service layer
│   ├── report_service.py
│   └── __init__.py
├── repositories/
│   ├── user_repository.py       ← Repository layer
│   ├── report_repository.py
│   └── __init__.py
├── models/
│   ├── user_model.py            ← SQLAlchemy ORM models
│   └── __init__.py
├── schemas/
│   ├── user_schemas.py          ← Pydantic request/response schemas
│   └── __init__.py
├── core/
│   ├── database.py              ← DB connection/session
│   ├── config.py                ← Settings
│   └── exceptions.py            ← Custom exception classes
└── main.py                      ← App factory, router registration
```

---

## Anti-Patterns to Avoid

### Anti-Pattern 1: Business Logic in the Router

```python
# ❌ Router doing the service's job
@router.post("/users")
async def create_user(user_data: UserCreate, db: AsyncSession = Depends(get_db)):
    # This is SERVICE layer work — it does not belong here
    existing = await db.execute(select(User).where(User.email == user_data.email))
    if existing.scalar_one_or_none():
        raise HTTPException(400, "Email already exists")

    hashed = bcrypt.hash(user_data.password)  # business logic in router
    user = User(email=user_data.email, hashed_password=hashed)
    db.add(user)
    await db.commit()
    return user
```

**Why it is bad**: You cannot test this without an HTTP client and a database. If the registration flow changes, you have to find all routers that do registration.

### Anti-Pattern 2: Database Calls in the Service

```python
# ❌ Service knowing about SQLAlchemy
class UserService:
    def __init__(self, db: AsyncSession) -> None:  # depends on SQLAlchemy directly
        self._db = db

    async def register(self, user_data: UserCreate) -> User:
        # This is REPOSITORY layer work
        result = await self._db.execute(
            select(User).where(User.email == user_data.email)
        )
        ...
```

**Why it is bad**: To test the service, you must provide a real (or mocked) SQLAlchemy session. You cannot swap databases without modifying the service.

### Anti-Pattern 3: Importing a Router in Another Router

```python
# ❌ Creates circular imports and hidden dependencies
from routers.users import get_user_or_404

@router.get("/reports/{user_id}/report")
async def get_user_report(user = Depends(get_user_or_404)):
    ...
```

Share dependencies through the service layer, not through routers.

---

## Summary

The Layered Architecture gives you:
- **Testability**: mock repositories for fast unit tests
- **Single Responsibility**: each file has one job
- **Replaceability**: swap DB or web framework independently
- **Readability**: a new engineer knows exactly where to look

```
"Where does the email uniqueness check go?" → Service layer
"Where does the SQL SELECT go?" → Repository layer
"Where does the HTTP 201 status go?" → Router (Presentation layer)
```

**Next**: [02-intermediate.md](./02-intermediate.md) — Clean Architecture, SOLID principles, Repository pattern deep dive.
