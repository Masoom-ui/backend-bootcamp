# 🟡 Intermediate — Clean Architecture & SOLID

## Part 1: Clean Architecture

Robert C. Martin ("Uncle Bob") published Clean Architecture in 2017. It formalizes the layered idea into a strict dependency rule that makes code truly framework-agnostic.

### The Four Circles

```
┌─────────────────────────────────────────────────────────────────────────┐
│                                                                         │
│    ┌─────────────────────────────────────────────────────────────┐     │
│    │  FRAMEWORKS & DRIVERS                                        │     │
│    │  FastAPI, SQLAlchemy, Redis, S3, Celery                     │     │
│    │  ┌─────────────────────────────────────────────────────┐   │     │
│    │  │  INTERFACE ADAPTERS                                  │   │     │
│    │  │  Routers, Repositories, Presenters, Controllers     │   │     │
│    │  │  ┌─────────────────────────────────────────────┐   │   │     │
│    │  │  │  USE CASES (Application Business Rules)      │   │   │     │
│    │  │  │  UserService, ReportService, AuthService     │   │   │     │
│    │  │  │  ┌─────────────────────────────────────┐   │   │   │     │
│    │  │  │  │  ENTITIES (Enterprise Business Rules) │   │   │   │     │
│    │  │  │  │  User, Report, Role, Permission       │   │   │   │     │
│    │  │  │  └─────────────────────────────────────┘   │   │   │     │
│    │  │  └─────────────────────────────────────────────┘   │   │     │
│    │  └─────────────────────────────────────────────────────┘   │     │
│    └─────────────────────────────────────────────────────────────┘     │
│                                                                         │
│    ◄── Dependencies only point INWARD (inner circles know nothing      │
│         about outer circles)                                            │
└─────────────────────────────────────────────────────────────────────────┘
```

### The Dependency Rule

**Dependencies only point inward.** An inner circle never imports from an outer circle.

| Layer | Knows About | Does NOT Know About |
|-------|------------|---------------------|
| Entities | Nothing external | FastAPI, SQLAlchemy, Redis |
| Use Cases | Entities | FastAPI, SQLAlchemy, HTTP |
| Interface Adapters | Use Cases, Entities | FastAPI internals, SQL |
| Frameworks | Everything | — |

### How FastAPI Maps to Clean Architecture

```
Clean Architecture Layer      →   FastAPI Project Equivalent
─────────────────────────────     ─────────────────────────────
Entities                      →   models/ (pure Python dataclasses or SQLAlchemy models)
Use Cases                     →   services/ (business logic, no framework imports)
Interface Adapters            →   routers/, repositories/, schemas/
Frameworks & Drivers          →   FastAPI, SQLAlchemy, Redis, JWT library
```

### Practical Clean Architecture Example

The key is the **dependency inversion** at the boundary between Use Cases and Interface Adapters. The service defines an **interface** (Protocol); the repository implements it.

```python
# entities/user.py — innermost circle, no framework imports
from dataclasses import dataclass
from datetime import datetime

@dataclass
class UserEntity:
    """Pure Python — no SQLAlchemy, no Pydantic, no FastAPI."""
    id: int | None
    email: str
    hashed_password: str
    is_active: bool
    created_at: datetime | None = None

    def is_valid_for_login(self) -> bool:
        """Business rule: only active users can log in."""
        return self.is_active


# use_cases/user_repository_protocol.py — defines the interface
from typing import Protocol
from entities.user import UserEntity

class UserRepositoryProtocol(Protocol):
    """
    The Use Case layer defines what operations it needs.
    It does NOT know HOW they are implemented.
    This is the Dependency Inversion Principle in action.
    """
    async def find_by_email(self, email: str) -> UserEntity | None: ...
    async def create(self, user: UserEntity) -> UserEntity: ...
    async def find_by_id(self, user_id: int) -> UserEntity | None: ...


# use_cases/register_user.py — pure business logic
from entities.user import UserEntity
from use_cases.user_repository_protocol import UserRepositoryProtocol

class RegisterUserUseCase:
    def __init__(self, repo: UserRepositoryProtocol) -> None:
        self._repo = repo  # Depends on the Protocol, not the concrete class

    async def execute(self, email: str, hashed_password: str) -> UserEntity:
        existing = await self._repo.find_by_email(email)
        if existing:
            raise ValueError(f"Email {email} is already registered.")

        user = UserEntity(
            id=None,
            email=email,
            hashed_password=hashed_password,
            is_active=False,
        )
        return await self._repo.create(user)


# interface_adapters/repositories/sqlalchemy_user_repository.py
# Outer circle — imports SQLAlchemy (framework detail)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from entities.user import UserEntity
from models.user_model import UserORM  # SQLAlchemy model

class SQLAlchemyUserRepository:
    """Implements UserRepositoryProtocol using SQLAlchemy."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def find_by_email(self, email: str) -> UserEntity | None:
        result = await self._db.execute(
            select(UserORM).where(UserORM.email == email)
        )
        orm_user = result.scalar_one_or_none()
        if orm_user is None:
            return None
        return self._to_entity(orm_user)

    async def create(self, user: UserEntity) -> UserEntity:
        orm_user = UserORM(
            email=user.email,
            hashed_password=user.hashed_password,
            is_active=user.is_active,
        )
        self._db.add(orm_user)
        await self._db.commit()
        await self._db.refresh(orm_user)
        return self._to_entity(orm_user)

    def _to_entity(self, orm: UserORM) -> UserEntity:
        """Map ORM model → domain entity."""
        return UserEntity(
            id=orm.id,
            email=orm.email,
            hashed_password=orm.hashed_password,
            is_active=orm.is_active,
            created_at=orm.created_at,
        )
```

> **Why This Matters**: With this structure, you can test `RegisterUserUseCase` with a plain Python dict-based mock — no SQLAlchemy, no database, no Docker required.

---

## Part 2: SOLID Principles

SOLID is an acronym for five design principles. They are not rules but guidelines for writing code that is easy to change.

---

### S — Single Responsibility Principle (SRP)

> "A class should have only one reason to change."

#### Violation

```python
# ❌ UserService doing too many unrelated things
class UserService:
    def register(self, email: str, password: str) -> User:
        # Responsibility 1: user management
        user = User(email=email, hashed_password=hash_password(password))
        self.db.add(user)

        # Responsibility 2: email sending (totally unrelated!)
        smtp_server = smtplib.SMTP("smtp.gmail.com", 587)
        smtp_server.sendmail("noreply@app.com", email, "Welcome!")

        # Responsibility 3: analytics (also unrelated!)
        self.analytics_client.track("user_registered", {"email": email})

        return user
```

If the email server changes, you modify `UserService`. If the analytics provider changes, you modify `UserService`. `UserService` has three reasons to change — a SRP violation.

#### Fix

```python
# ✅ Each class has one responsibility
class UserService:
    def __init__(
        self,
        repo: UserRepository,
        email_service: EmailService,     # inject dependency
        analytics: AnalyticsService,     # inject dependency
    ) -> None:
        self._repo = repo
        self._email = email_service
        self._analytics = analytics

    async def register(self, email: str, password: str) -> User:
        user = await self._repo.create(
            User(email=email, hashed_password=hash_password(password))
        )
        # Delegate to specialized services — UserService orchestrates, not implements
        await self._email.send_welcome(email)
        await self._analytics.track("user_registered", {"email": email})
        return user


class EmailService:
    """Single responsibility: send emails."""
    async def send_welcome(self, to_email: str) -> None: ...
    async def send_password_reset(self, to_email: str, token: str) -> None: ...


class AnalyticsService:
    """Single responsibility: track events."""
    async def track(self, event: str, properties: dict) -> None: ...
```

---

### O — Open/Closed Principle (OCP)

> "Open for extension, closed for modification."

You should be able to add new behavior without changing existing code.

#### Violation

```python
# ❌ Adding a new payment type requires modifying existing code
class PaymentProcessor:
    def process(self, payment_type: str, amount: float) -> bool:
        if payment_type == "stripe":
            return self._charge_stripe(amount)
        elif payment_type == "paypal":
            return self._charge_paypal(amount)
        elif payment_type == "square":           # ← must modify this class every time
            return self._charge_square(amount)
        else:
            raise ValueError(f"Unknown payment type: {payment_type}")
```

Every new payment provider requires modifying `PaymentProcessor` — the class is not closed for modification.

#### Fix — Strategy Pattern

```python
# ✅ New providers extend, not modify
from abc import ABC, abstractmethod

class PaymentStrategy(ABC):
    @abstractmethod
    async def charge(self, amount: float) -> bool: ...


class StripePaymentStrategy(PaymentStrategy):
    async def charge(self, amount: float) -> bool:
        # Stripe SDK call
        return True


class PayPalPaymentStrategy(PaymentStrategy):
    async def charge(self, amount: float) -> bool:
        # PayPal SDK call
        return True


# Adding a new provider: create a new class, touch NOTHING else
class SquarePaymentStrategy(PaymentStrategy):
    async def charge(self, amount: float) -> bool:
        # Square SDK call
        return True


class PaymentProcessor:
    """Now closed for modification — extend by adding new Strategy classes."""

    def __init__(self, strategy: PaymentStrategy) -> None:
        self._strategy = strategy

    async def process(self, amount: float) -> bool:
        return await self._strategy.charge(amount)
```

---

### L — Liskov Substitution Principle (LSP)

> "Subclasses must be substitutable for their base class."

If you replace an object with one of its subtypes, the program must still work correctly.

#### Violation

```python
# ❌ ReadOnlyUserRepository breaks LSP
class UserRepository:
    async def create(self, user: User) -> User: ...
    async def update(self, user: User) -> User: ...
    async def delete(self, user_id: int) -> None: ...


class ReadOnlyUserRepository(UserRepository):
    async def create(self, user: User) -> User:
        raise NotImplementedError("Read-only repository cannot create!")  # LSP violation

    async def update(self, user: User) -> User:
        raise NotImplementedError("Read-only repository cannot update!")  # LSP violation
```

If you substitute `ReadOnlyUserRepository` for `UserRepository`, code that calls `.create()` will raise unexpectedly. The contract is broken.

#### Fix — Segregate Interfaces

```python
# ✅ Separate read and write interfaces
class ReadableUserRepository(Protocol):
    async def find_by_id(self, user_id: int) -> User | None: ...
    async def find_by_email(self, email: str) -> User | None: ...
    async def list_all(self) -> list[User]: ...


class WritableUserRepository(Protocol):
    async def create(self, user: User) -> User: ...
    async def update(self, user: User) -> User: ...
    async def delete(self, user_id: int) -> None: ...


# Full implementation implements both
class PostgresUserRepository(ReadableUserRepository, WritableUserRepository):
    ...

# Read-only implementation only implements what it can honour
class ReadOnlyReplicaRepository(ReadableUserRepository):
    ...
```

---

### I — Interface Segregation Principle (ISP)

> "No client should be forced to depend on methods it does not use."

#### Violation

```python
# ❌ One giant interface — every implementor must implement everything
class NotificationService(ABC):
    @abstractmethod
    def send_email(self, to: str, subject: str, body: str) -> None: ...

    @abstractmethod
    def send_sms(self, to: str, message: str) -> None: ...

    @abstractmethod
    def send_push(self, device_token: str, payload: dict) -> None: ...

    @abstractmethod
    def send_slack(self, channel: str, message: str) -> None: ...


# SMS provider that can't send email is forced to implement it anyway
class TwilioSMSService(NotificationService):
    def send_sms(self, to: str, message: str) -> None: ...
    def send_email(self, ...):
        raise NotImplementedError("Twilio doesn't send email!")   # forced interface
    def send_push(self, ...):
        raise NotImplementedError()
    def send_slack(self, ...):
        raise NotImplementedError()
```

#### Fix — Small Focused Protocols

```python
# ✅ Segregated interfaces — each provider implements only what it supports
from typing import Protocol

class EmailSender(Protocol):
    async def send_email(self, to: str, subject: str, body: str) -> None: ...

class SmsSender(Protocol):
    async def send_sms(self, to: str, message: str) -> None: ...

class PushSender(Protocol):
    async def send_push(self, device_token: str, payload: dict) -> None: ...


class SendGridEmailService:
    """Only implements what SendGrid can do."""
    async def send_email(self, to: str, subject: str, body: str) -> None: ...


class TwilioSMSService:
    """Only implements what Twilio can do."""
    async def send_sms(self, to: str, message: str) -> None: ...


class NotificationOrchestrator:
    """Uses only the interfaces it needs."""
    def __init__(
        self,
        email: EmailSender,
        sms: SmsSender,
    ) -> None:
        self._email = email
        self._sms = sms
```

---

### D — Dependency Inversion Principle (DIP)

> "Depend on abstractions, not on concretions."

High-level modules (services) should not depend on low-level modules (specific database drivers). Both should depend on abstractions (Protocols).

#### Violation

```python
# ❌ Service depends on the concrete SQLAlchemy implementation
from repositories.sqlalchemy_user_repository import SQLAlchemyUserRepository

class UserService:
    def __init__(self) -> None:
        # Hardcoded dependency — cannot swap for testing or different DB
        self._repo = SQLAlchemyUserRepository()
```

#### Fix — Inject Abstractions

```python
# ✅ Service depends on a Protocol (abstraction), not the concrete class
from typing import Protocol

class UserRepositoryProtocol(Protocol):
    async def find_by_email(self, email: str) -> User | None: ...
    async def create(self, user: User) -> User: ...


class UserService:
    def __init__(self, repo: UserRepositoryProtocol) -> None:
        # Depends on the Protocol — can be injected with any implementation
        self._repo = repo


# In production (FastAPI dependency injection):
async def get_user_service(db: AsyncSession = Depends(get_db)) -> UserService:
    repo = SQLAlchemyUserRepository(db)   # concrete class used only at the boundary
    return UserService(repo)

# In tests:
def test_register_duplicate_email():
    mock_repo = InMemoryUserRepository()   # no database needed
    mock_repo.seed(User(email="alice@example.com", ...))
    service = UserService(mock_repo)
    ...
```

---

## Part 3: Repository Pattern Deep Dive

### Why Use the Repository Pattern?

```
Without Repository:                    With Repository:
────────────────────                   ────────────────
Service → SQLAlchemy → PostgreSQL      Service → Interface ← SQLAlchemy implementation
                                                           ← InMemory implementation (tests)
                                                           ← DynamoDB implementation (future)
```

The Repository pattern is the boundary between your business logic and your data storage technology. Cross that boundary only in repositories.

### Generic Base Repository

```python
from typing import Generic, TypeVar, Type
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):
    """
    Generic repository with common CRUD operations.
    Concrete repositories inherit from this and add domain-specific queries.
    """

    def __init__(self, model: Type[ModelT], db: AsyncSession) -> None:
        self._model = model
        self._db = db

    async def get_by_id(self, record_id: int) -> ModelT | None:
        return await self._db.get(self._model, record_id)

    async def get_all(self, skip: int = 0, limit: int = 100) -> list[ModelT]:
        result = await self._db.execute(
            select(self._model).offset(skip).limit(limit)
        )
        return list(result.scalars().all())

    async def create(self, instance: ModelT) -> ModelT:
        self._db.add(instance)
        await self._db.flush()      # Get the DB-generated ID without committing
        await self._db.refresh(instance)
        return instance

    async def delete(self, instance: ModelT) -> None:
        await self._db.delete(instance)
        await self._db.flush()


# Domain-specific repository extends the generic one
class UserRepository(BaseRepository[User]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(User, db)

    # Add domain-specific queries beyond basic CRUD
    async def find_by_email(self, email: str) -> User | None:
        result = await self._db.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def find_active_users(self) -> list[User]:
        result = await self._db.execute(
            select(User).where(User.is_active == True)
        )
        return list(result.scalars().all())
```

### Unit of Work Pattern

The Unit of Work groups multiple repository operations into a single transaction:

```python
class UnitOfWork:
    """
    Manages a single database transaction across multiple repositories.

    Usage:
        async with UnitOfWork(db) as uow:
            user = await uow.users.create(new_user)
            profile = await uow.profiles.create(UserProfile(user_id=user.id))
            # Both are committed together, or neither is (atomicity)
    """

    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self.users = UserRepository(db)
        self.roles = RoleRepository(db)
        self.profiles = ProfileRepository(db)

    async def __aenter__(self) -> "UnitOfWork":
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        if exc_type is not None:
            await self._db.rollback()   # Any exception → rollback everything
        else:
            await self._db.commit()     # Success → commit everything atomically

    async def commit(self) -> None:
        await self._db.commit()

    async def rollback(self) -> None:
        await self._db.rollback()


# Usage in a service
class UserService:
    async def register_with_profile(
        self,
        user_data: UserCreate,
        profile_data: ProfileCreate,
    ) -> User:
        async with UnitOfWork(self._db) as uow:
            user = await uow.users.create(User(...))
            await uow.profiles.create(UserProfile(user_id=user.id, ...))
            # If profile creation fails, the user creation is ALSO rolled back
            return user
```

---

## Summary

- **Clean Architecture** enforces the Dependency Rule: inner circles never import outer circles
- **SOLID** gives you five concrete guidelines for each class and interface
- **Repository Pattern** isolates data storage details behind an interface
- **Unit of Work** groups operations into atomic transactions

**Next**: [03-advanced.md](./03-advanced.md) — Design Patterns: Factory, Strategy, Observer, Command, Facade, Adapter, DDD.
