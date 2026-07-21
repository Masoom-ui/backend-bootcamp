# 🔴 Advanced — Design Patterns

## Overview

Design patterns are **proven solutions to recurring problems**. They are not code you copy-paste — they are vocabulary and thinking frameworks. When a senior engineer says "use a Strategy pattern here", they mean a specific structural solution to a specific class of problem.

This document covers the most important patterns for backend/FastAPI development, each with a real use case.

---

## Creational Patterns

Creational patterns deal with how objects are created.

---

### Factory Pattern

**Problem**: You need to create one of several related objects based on a condition, without the caller knowing which concrete class is used.

**When to use**: Notification senders, storage backends, payment providers, export formats.

```python
# ── Without Factory (the problem) ────────────────────────────────────────────
# The caller must know about every concrete class — a violation of OCP
def send_notification(type: str, message: str) -> None:
    if type == "email":
        EmailSender().send(message)
    elif type == "sms":
        SMSSender().send(message)
    elif type == "slack":
        SlackSender().send(message)    # add more? must edit this function
    else:
        raise ValueError(f"Unknown type: {type}")


# ── With Factory ──────────────────────────────────────────────────────────────
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import ClassVar


class NotificationSender(ABC):
    @abstractmethod
    async def send(self, recipient: str, message: str) -> bool:
        """Send a notification. Returns True on success."""
        ...


class EmailNotificationSender(NotificationSender):
    async def send(self, recipient: str, message: str) -> bool:
        print(f"[EMAIL] To: {recipient} | Message: {message}")
        # In production: await sendgrid_client.send_email(recipient, message)
        return True


class SMSNotificationSender(NotificationSender):
    async def send(self, recipient: str, message: str) -> bool:
        print(f"[SMS] To: {recipient} | Message: {message}")
        # In production: await twilio_client.send_sms(recipient, message)
        return True


class SlackNotificationSender(NotificationSender):
    async def send(self, recipient: str, message: str) -> bool:
        print(f"[SLACK] Channel: {recipient} | Message: {message}")
        # In production: await slack_client.post_message(recipient, message)
        return True


class PushNotificationSender(NotificationSender):
    async def send(self, recipient: str, message: str) -> bool:
        print(f"[PUSH] Token: {recipient} | Message: {message}")
        return True


class NotificationSenderFactory:
    """
    Creates the appropriate sender based on the notification type.
    Adding a new type only requires registering it here — no other code changes.
    """

    _registry: ClassVar[dict[str, type[NotificationSender]]] = {
        "email": EmailNotificationSender,
        "sms":   SMSNotificationSender,
        "slack": SlackNotificationSender,
        "push":  PushNotificationSender,
    }

    @classmethod
    def create(cls, notification_type: str) -> NotificationSender:
        sender_class = cls._registry.get(notification_type)
        if sender_class is None:
            raise ValueError(
                f"Unknown notification type: {notification_type!r}. "
                f"Valid types: {list(cls._registry)}"
            )
        return sender_class()

    @classmethod
    def register(cls, type_name: str, sender_class: type[NotificationSender]) -> None:
        """Allows external code to register new notification types without modifying this class."""
        cls._registry[type_name] = sender_class


# FastAPI usage
from fastapi import APIRouter, Depends
from pydantic import BaseModel

router = APIRouter()


class SendNotificationRequest(BaseModel):
    type: str           # "email", "sms", "slack", "push"
    recipient: str
    message: str


@router.post("/notifications/send")
async def send_notification(payload: SendNotificationRequest) -> dict:
    sender = NotificationSenderFactory.create(payload.type)
    success = await sender.send(payload.recipient, payload.message)
    return {"success": success, "type": payload.type}
```

> **Why This Matters**: When you add WhatsApp notifications in Q4, you write one new class and one `register()` call. You do not touch the router, the existing senders, or any other code.

---

### Singleton Pattern

**Problem**: Some resources must have exactly one instance per process — a database connection pool, a configuration reader, a Redis client.

```python
# ── Thread-safe Singleton for a database connection pool ─────────────────────
import asyncio
from typing import ClassVar, Self


class DatabaseConnectionPool:
    """
    Singleton connection pool.

    Note: In FastAPI, this is typically managed via lifespan events (app startup/shutdown).
    The Singleton pattern here prevents multiple pools from being created accidentally.
    """

    _instance: ClassVar["DatabaseConnectionPool | None"] = None
    _lock: ClassVar[asyncio.Lock] = asyncio.Lock()

    def __init__(self, dsn: str, pool_size: int = 10) -> None:
        self._dsn = dsn
        self._pool_size = pool_size
        self._pool = None  # In production: asyncpg.create_pool(dsn)

    @classmethod
    async def get_instance(cls, dsn: str = "", pool_size: int = 10) -> Self:
        if cls._instance is not None:
            return cls._instance

        async with cls._lock:
            # Double-check inside the lock (another coroutine might have created it)
            if cls._instance is None:
                cls._instance = cls(dsn, pool_size)
                await cls._instance._initialize()

        return cls._instance

    async def _initialize(self) -> None:
        print(f"Initializing connection pool (size={self._pool_size})")
        # self._pool = await asyncpg.create_pool(self._dsn, max_size=self._pool_size)

    async def execute(self, query: str, *args) -> list:
        # return await self._pool.fetch(query, *args)
        return []

    @classmethod
    def reset(cls) -> None:
        """For testing — resets the singleton so tests can create a fresh one."""
        cls._instance = None


# FastAPI lifespan (preferred modern approach over Singleton for FastAPI apps)
from contextlib import asynccontextmanager
from fastapi import FastAPI

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: initialize shared resources
    pool = await DatabaseConnectionPool.get_instance(dsn="postgresql://...")
    app.state.db_pool = pool
    yield
    # Shutdown: cleanup
    # await pool.close()

app = FastAPI(lifespan=lifespan)
```

---

### Builder Pattern

**Problem**: Constructing a complex object step-by-step with many optional parameters. Avoids constructors with 15 parameters.

```python
# ── Builder for complex database queries ────────────────────────────────────
from dataclasses import dataclass, field
from typing import Self


@dataclass
class QuerySpec:
    """Represents a fully-built query specification."""
    table: str
    filters: list[str] = field(default_factory=list)
    order_by: str | None = None
    order_dir: str = "ASC"
    limit: int = 100
    offset: int = 0
    joins: list[str] = field(default_factory=list)
    select_fields: list[str] = field(default_factory=list)


class UserQueryBuilder:
    """
    Fluent builder for user queries.
    Each method returns self — allows method chaining.
    """

    def __init__(self) -> None:
        self._spec = QuerySpec(table="users")

    def active_only(self) -> Self:
        self._spec.filters.append("is_active = TRUE")
        return self

    def with_role(self, role_name: str) -> Self:
        self._spec.joins.append(
            "JOIN user_roles ur ON users.id = ur.user_id "
            "JOIN roles r ON ur.role_id = r.id"
        )
        self._spec.filters.append(f"r.name = '{role_name}'")
        return self

    def created_after(self, date_str: str) -> Self:
        self._spec.filters.append(f"users.created_at > '{date_str}'")
        return self

    def order_by_email(self, ascending: bool = True) -> Self:
        self._spec.order_by = "email"
        self._spec.order_dir = "ASC" if ascending else "DESC"
        return self

    def paginate(self, page: int, page_size: int) -> Self:
        self._spec.limit = page_size
        self._spec.offset = (page - 1) * page_size
        return self

    def select(self, *fields: str) -> Self:
        self._spec.select_fields = list(fields)
        return self

    def build(self) -> QuerySpec:
        return self._spec

    def to_sql(self) -> str:
        """Convert the spec to a SQL string."""
        fields = ", ".join(self._spec.select_fields) if self._spec.select_fields else "*"
        sql = f"SELECT {fields} FROM {self._spec.table}"
        if self._spec.joins:
            sql += " " + " ".join(self._spec.joins)
        if self._spec.filters:
            sql += " WHERE " + " AND ".join(self._spec.filters)
        if self._spec.order_by:
            sql += f" ORDER BY {self._spec.order_by} {self._spec.order_dir}"
        sql += f" LIMIT {self._spec.limit} OFFSET {self._spec.offset}"
        return sql


# Usage — fluent, readable, no 15-argument constructor
query = (
    UserQueryBuilder()
    .active_only()
    .with_role("manager")
    .created_after("2024-01-01")
    .order_by_email()
    .paginate(page=2, page_size=25)
    .select("id", "email", "created_at")
    .to_sql()
)
print(query)
```

---

## Structural Patterns

Structural patterns deal with how classes and objects are composed.

---

### Adapter Pattern

**Problem**: You need to use a third-party library with an incompatible interface, without coupling your code to that library.

```python
# ── Adapting different storage backends behind one interface ────────────────
from typing import Protocol


class StorageBackend(Protocol):
    """Your application's interface — stable regardless of which cloud you use."""
    async def upload(self, key: str, data: bytes, content_type: str) -> str: ...
    async def download(self, key: str) -> bytes: ...
    async def delete(self, key: str) -> None: ...
    async def get_url(self, key: str) -> str: ...


# Adapter wrapping the boto3 S3 client
class S3StorageAdapter:
    """Adapts boto3 S3 API to your StorageBackend interface."""

    def __init__(self, bucket_name: str, region: str = "us-east-1") -> None:
        self._bucket = bucket_name
        self._region = region
        # import boto3; self._client = boto3.client("s3", region_name=region)

    async def upload(self, key: str, data: bytes, content_type: str) -> str:
        print(f"[S3] Uploading {key} to {self._bucket}")
        # await asyncio.get_event_loop().run_in_executor(
        #     None, self._client.put_object,
        #     {"Bucket": self._bucket, "Key": key, "Body": data, "ContentType": content_type}
        # )
        return key

    async def download(self, key: str) -> bytes:
        print(f"[S3] Downloading {key} from {self._bucket}")
        return b""

    async def delete(self, key: str) -> None:
        print(f"[S3] Deleting {key} from {self._bucket}")

    async def get_url(self, key: str) -> str:
        return f"https://{self._bucket}.s3.{self._region}.amazonaws.com/{key}"


# Adapter for local filesystem (useful for development)
class LocalFileStorageAdapter:
    """Adapts local filesystem to StorageBackend interface — for dev/testing."""

    def __init__(self, base_path: str = "/tmp/uploads") -> None:
        import pathlib
        self._base = pathlib.Path(base_path)
        self._base.mkdir(parents=True, exist_ok=True)

    async def upload(self, key: str, data: bytes, content_type: str) -> str:
        (self._base / key).write_bytes(data)
        return key

    async def download(self, key: str) -> bytes:
        return (self._base / key).read_bytes()

    async def delete(self, key: str) -> None:
        (self._base / key).unlink(missing_ok=True)

    async def get_url(self, key: str) -> str:
        return f"file://{self._base}/{key}"


# Your service uses the interface, not the concrete adapter
class FileUploadService:
    def __init__(self, storage: StorageBackend) -> None:
        self._storage = storage

    async def upload_avatar(self, user_id: int, image_data: bytes) -> str:
        key = f"avatars/{user_id}/avatar.jpg"
        url = await self._storage.upload(key, image_data, "image/jpeg")
        return await self._storage.get_url(key)
```

---

### Facade Pattern

**Problem**: A subsystem has many classes and complex interactions. Simplify it with a single entry point.

```python
# ── Facade over a complex user onboarding workflow ────────────────────────────
class UserOnboardingFacade:
    """
    Provides a simple interface to the complex user onboarding subsystem.

    Internally coordinates: UserService, EmailService, ProfileService,
    AnalyticsService, SubscriptionService. The caller only needs to call
    one method.
    """

    def __init__(
        self,
        user_service: "UserService",
        email_service: "EmailService",
        profile_service: "ProfileService",
        analytics: "AnalyticsService",
        subscription_service: "SubscriptionService",
    ) -> None:
        self._users = user_service
        self._email = email_service
        self._profiles = profile_service
        self._analytics = analytics
        self._subscriptions = subscription_service

    async def onboard_new_user(
        self,
        email: str,
        password: str,
        plan: str = "free",
    ) -> dict:
        """
        Complete user onboarding in one call.
        Internally: creates user → creates profile → subscribes to plan
                    → sends welcome email → tracks analytics event.
        """
        # 1. Create user account
        user = await self._users.create(email=email, password=password)

        # 2. Create initial profile
        profile = await self._profiles.create_default(user_id=user.id)

        # 3. Subscribe to plan
        subscription = await self._subscriptions.subscribe(
            user_id=user.id, plan=plan
        )

        # 4. Send welcome email
        await self._email.send_welcome(
            to=email,
            user_name=profile.display_name,
            plan=plan,
        )

        # 5. Track analytics event
        await self._analytics.track(
            "user_onboarded",
            {"user_id": user.id, "plan": plan, "email": email},
        )

        return {
            "user_id": user.id,
            "profile_id": profile.id,
            "subscription_id": subscription.id,
        }


# The router is beautifully simple now
@router.post("/onboard")
async def onboard_user(
    data: OnboardingRequest,
    facade: UserOnboardingFacade = Depends(get_onboarding_facade),
) -> dict:
    return await facade.onboard_new_user(data.email, data.password, data.plan)
```

---

## Behavioral Patterns

Behavioral patterns deal with how objects communicate and delegate responsibilities.

---

### Strategy Pattern

**Problem**: You need interchangeable algorithms that do the same thing differently. Switch the algorithm at runtime without changing the code that uses it.

```python
# ── Strategy: different file export formats ──────────────────────────────────
from abc import ABC, abstractmethod
from typing import Protocol


class ExportStrategy(Protocol):
    async def export(self, data: list[dict]) -> bytes: ...
    def content_type(self) -> str: ...
    def file_extension(self) -> str: ...


class CSVExportStrategy:
    async def export(self, data: list[dict]) -> bytes:
        if not data:
            return b""
        import csv, io
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
        return output.getvalue().encode("utf-8")

    def content_type(self) -> str:
        return "text/csv"

    def file_extension(self) -> str:
        return "csv"


class JSONExportStrategy:
    async def export(self, data: list[dict]) -> bytes:
        import json
        return json.dumps(data, default=str).encode("utf-8")

    def content_type(self) -> str:
        return "application/json"

    def file_extension(self) -> str:
        return "json"


class ExcelExportStrategy:
    async def export(self, data: list[dict]) -> bytes:
        # openpyxl implementation
        print(f"Exporting {len(data)} rows to Excel")
        return b"excel-binary-content"

    def content_type(self) -> str:
        return "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    def file_extension(self) -> str:
        return "xlsx"


# Report exporter uses whichever strategy is injected
class ReportExporter:
    def __init__(self, strategy: ExportStrategy) -> None:
        self._strategy = strategy

    async def export_users(self, users: list[dict]) -> tuple[bytes, str, str]:
        data = await self._strategy.export(users)
        return data, self._strategy.content_type(), self._strategy.file_extension()


# FastAPI — select strategy based on query parameter
from fastapi import Query
from fastapi.responses import Response

EXPORT_STRATEGIES: dict[str, ExportStrategy] = {
    "csv":   CSVExportStrategy(),
    "json":  JSONExportStrategy(),
    "excel": ExcelExportStrategy(),
}

@router.get("/users/export")
async def export_users(
    format: str = Query(default="csv", enum=["csv", "json", "excel"]),
) -> Response:
    strategy = EXPORT_STRATEGIES[format]
    exporter = ReportExporter(strategy)
    users = [{"id": 1, "email": "alice@example.com"}]  # from service
    data, content_type, ext = await exporter.export_users(users)
    return Response(
        content=data,
        media_type=content_type,
        headers={"Content-Disposition": f'attachment; filename="users.{ext}"'},
    )
```

---

### Observer Pattern

**Problem**: When an event happens, notify multiple subscribers without the publisher knowing who they are.

```python
# ── Observer: event system for user lifecycle events ─────────────────────────
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Awaitable
from datetime import datetime


@dataclass
class UserRegisteredEvent:
    user_id: int
    email: str
    occurred_at: datetime


@dataclass
class UserDeletedEvent:
    user_id: int
    email: str
    occurred_at: datetime


EventHandler = Callable[[object], Awaitable[None]]


class EventBus:
    """
    Simple in-process event bus.
    For production multi-service systems, replace with Celery tasks or
    a message queue (RabbitMQ, AWS SQS) — same Observer pattern, distributed.
    """

    def __init__(self) -> None:
        self._handlers: dict[type, list[EventHandler]] = {}

    def subscribe(self, event_type: type, handler: EventHandler) -> None:
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

    async def publish(self, event: object) -> None:
        handlers = self._handlers.get(type(event), [])
        for handler in handlers:
            try:
                await handler(event)
            except Exception as exc:
                # In production: log but don't let one handler failure block others
                print(f"Handler {handler.__name__} failed for {event}: {exc}")


# Concrete handlers (observers)
async def send_welcome_email(event: UserRegisteredEvent) -> None:
    print(f"[EMAIL] Sending welcome email to {event.email}")
    # await email_service.send_welcome(event.email)


async def provision_free_trial(event: UserRegisteredEvent) -> None:
    print(f"[BILLING] Starting free trial for user {event.user_id}")
    # await billing_service.start_trial(event.user_id)


async def track_registration_analytics(event: UserRegisteredEvent) -> None:
    print(f"[ANALYTICS] Tracking registration for {event.email}")
    # await analytics.track("user_registered", {...})


async def cleanup_user_data(event: UserDeletedEvent) -> None:
    print(f"[CLEANUP] Removing data for user {event.user_id}")


# Wire up the event bus (typically in app startup)
event_bus = EventBus()
event_bus.subscribe(UserRegisteredEvent, send_welcome_email)
event_bus.subscribe(UserRegisteredEvent, provision_free_trial)
event_bus.subscribe(UserRegisteredEvent, track_registration_analytics)
event_bus.subscribe(UserDeletedEvent, cleanup_user_data)


# UserService publishes events; it does NOT know about email/billing/analytics
class UserService:
    def __init__(self, repo, bus: EventBus) -> None:
        self._repo = repo
        self._bus = bus

    async def register(self, email: str, password: str):
        user = await self._repo.create(email=email, password=password)
        # Publish event — all subscribers are notified
        await self._bus.publish(UserRegisteredEvent(
            user_id=user.id,
            email=user.email,
            occurred_at=datetime.utcnow(),
        ))
        return user
```

> **Why This Matters**: When the product team asks "can we also trigger a Slack message on registration?", you add one new handler and one `subscribe()` call. You do not touch `UserService`, `EmailService`, or `BillingService`.

---

### Command Pattern

**Problem**: Encapsulate a request as an object — enables queuing, logging, and undo/redo.

```python
# ── Command: background job queue ────────────────────────────────────────────
from abc import ABC, abstractmethod
from dataclasses import dataclass
import asyncio
from collections import deque


class Command(ABC):
    @abstractmethod
    async def execute(self) -> None: ...

    @abstractmethod
    async def undo(self) -> None:
        """Not all commands need undo — raise NotImplementedError if not supported."""
        ...


@dataclass
class SendEmailCommand(Command):
    to: str
    subject: str
    body: str

    async def execute(self) -> None:
        print(f"[CMD] Sending email to {self.to}: {self.subject}")
        # await email_client.send(self.to, self.subject, self.body)

    async def undo(self) -> None:
        raise NotImplementedError("Cannot unsend an email")


@dataclass
class AssignRoleCommand(Command):
    user_id: int
    role_id: int
    assigned_by: int
    _previously_had_role: bool = False

    async def execute(self) -> None:
        print(f"[CMD] Assigning role {self.role_id} to user {self.user_id}")
        # await permission_service.assign_role(self.user_id, self.role_id, self.assigned_by)
        self._previously_had_role = False  # track for undo

    async def undo(self) -> None:
        if not self._previously_had_role:
            print(f"[CMD UNDO] Revoking role {self.role_id} from user {self.user_id}")
            # await permission_service.revoke_role(self.user_id, self.role_id)


class CommandQueue:
    """Execute commands with history for undo support."""

    def __init__(self) -> None:
        self._pending: deque[Command] = deque()
        self._history: list[Command] = []

    def enqueue(self, command: Command) -> None:
        self._pending.append(command)

    async def process_all(self) -> None:
        while self._pending:
            command = self._pending.popleft()
            await command.execute()
            self._history.append(command)

    async def undo_last(self) -> None:
        if not self._history:
            print("Nothing to undo")
            return
        last = self._history.pop()
        await last.undo()
```

---

## Domain-Driven Design (DDD) — Overview

DDD is a philosophy for modeling complex business domains. You do not need full DDD for most apps, but these building blocks clarify how to think about your domain.

```
┌─────────────────────────────────────────────────────────────────────┐
│                       DDD BUILDING BLOCKS                           │
│                                                                     │
│  Entity          Has identity (ID). Can change over time.           │
│  ─────────       User(id=42) is always the same user even if       │
│                  their email changes.                               │
│                                                                     │
│  Value Object    No identity. Defined by its attributes.            │
│  ────────────    Money(amount=100, currency="USD")                  │
│                  Two Money objects with same values ARE equal.      │
│                  Immutable — never mutate, create a new one.        │
│                                                                     │
│  Aggregate       Cluster of entities with one root.                 │
│  ─────────       Order (root) → [OrderLine, OrderLine, ...]        │
│                  You can only modify OrderLines through Order.      │
│                                                                     │
│  Repository      Persistence abstraction for aggregates.            │
│  ──────────      OrderRepository — loads/saves whole Order          │
│                  aggregate atomically.                              │
│                                                                     │
│  Domain Service  Logic that doesn't belong to one entity.           │
│  ──────────────  TransferFunds(from_account, to_account, amount)   │
│                  Needs two Account entities — not in either one.   │
│                                                                     │
│  Application     Orchestrates use cases. Calls domain services.    │
│  Service         Does NOT contain business rules itself.            │
└─────────────────────────────────────────────────────────────────────┘
```

### Value Object Example

```python
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)   # frozen = immutable = Value Object
class Money:
    amount: Decimal
    currency: str

    def __post_init__(self) -> None:
        if self.amount < 0:
            raise ValueError("Money amount cannot be negative")
        if len(self.currency) != 3:
            raise ValueError("Currency must be a 3-letter ISO code")

    def add(self, other: "Money") -> "Money":
        if self.currency != other.currency:
            raise ValueError(f"Cannot add {self.currency} and {other.currency}")
        return Money(self.amount + other.amount, self.currency)

    def __str__(self) -> str:
        return f"{self.amount:.2f} {self.currency}"


@dataclass(frozen=True)
class EmailAddress:
    value: str

    def __post_init__(self) -> None:
        if "@" not in self.value or "." not in self.value:
            raise ValueError(f"Invalid email: {self.value!r}")

    def domain(self) -> str:
        return self.value.split("@")[1]


# Using Value Objects in an Entity
@dataclass
class User:
    id: int
    email: EmailAddress     # Value Object — enforces validity at construction
    balance: Money          # Value Object — enforces non-negative at construction

    def add_funds(self, amount: Money) -> None:
        self.balance = self.balance.add(amount)   # creates a new Money (immutable)
```

---

## Summary

| Pattern | Category | Use When |
|---------|----------|---------|
| Factory | Creational | Creating one of several related objects |
| Singleton | Creational | One instance per process (DB pool, config) |
| Builder | Creational | Complex objects with many optional params |
| Adapter | Structural | Wrapping incompatible third-party interfaces |
| Facade | Structural | Simplifying a complex multi-class subsystem |
| Strategy | Behavioral | Interchangeable algorithms (export formats, payment) |
| Observer | Behavioral | Publish events to multiple independent handlers |
| Command | Behavioral | Encapsulate requests for queueing/undo |
| Repository | Behavioral | Abstract persistence behind a stable interface |

See [design_patterns.py](../../code-refs/phase-08-architecture/design_patterns.py) for all patterns with complete, runnable Python code.
