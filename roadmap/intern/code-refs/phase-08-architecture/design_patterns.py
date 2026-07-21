"""
Design Patterns — Complete Reference
=====================================
All major design patterns demonstrated with realistic FastAPI/backend use cases.
Python 3.10+ syntax with full type hints.

Patterns covered:
  Creational:  Factory, Singleton, Builder
  Structural:  Adapter, Facade, Decorator
  Behavioral:  Strategy, Observer, Command, Repository
"""

from __future__ import annotations

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Awaitable, Callable, ClassVar, Optional, Protocol, Self, Type

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════════════════════
# CREATIONAL PATTERNS
# ═══════════════════════════════════════════════════════════════════════════════


# ── 1. Factory Pattern ────────────────────────────────────────────────────────
# Use when: creating one of several related objects based on a runtime condition

class StorageBackend(Protocol):
    """Stable interface that the rest of the app depends on."""
    async def upload(self, key: str, data: bytes) -> str: ...
    async def download(self, key: str) -> bytes: ...
    async def delete(self, key: str) -> None: ...


class S3StorageBackend:
    def __init__(self, bucket: str) -> None:
        self._bucket = bucket

    async def upload(self, key: str, data: bytes) -> str:
        logger.info("[S3] upload key=%s size=%d", key, len(data))
        return f"s3://{self._bucket}/{key}"

    async def download(self, key: str) -> bytes:
        logger.info("[S3] download key=%s", key)
        return b""

    async def delete(self, key: str) -> None:
        logger.info("[S3] delete key=%s", key)


class AzureBlobStorageBackend:
    def __init__(self, container: str) -> None:
        self._container = container

    async def upload(self, key: str, data: bytes) -> str:
        logger.info("[Azure] upload key=%s size=%d", key, len(data))
        return f"https://storage.blob.core.windows.net/{self._container}/{key}"

    async def download(self, key: str) -> bytes:
        return b""

    async def delete(self, key: str) -> None:
        logger.info("[Azure] delete key=%s", key)


class LocalDiskStorageBackend:
    """Development / test backend — no cloud needed."""
    def __init__(self, base_dir: str = "/tmp/uploads") -> None:
        self._base = base_dir

    async def upload(self, key: str, data: bytes) -> str:
        path = f"{self._base}/{key}"
        logger.info("[Local] upload path=%s", path)
        return f"file://{path}"

    async def download(self, key: str) -> bytes:
        return b""

    async def delete(self, key: str) -> None:
        logger.info("[Local] delete key=%s", key)


class StorageBackendFactory:
    """
    Creates storage backends based on provider name.
    Registering a new backend does not require modifying existing code (OCP).
    """
    _registry: ClassVar[dict[str, Type]] = {
        "s3":    S3StorageBackend,
        "azure": AzureBlobStorageBackend,
        "local": LocalDiskStorageBackend,
    }

    @classmethod
    def create(cls, provider: str, **kwargs: Any) -> StorageBackend:
        backend_cls = cls._registry.get(provider)
        if backend_cls is None:
            raise ValueError(
                f"Unknown storage provider: {provider!r}. "
                f"Available: {list(cls._registry)}"
            )
        return backend_cls(**kwargs)

    @classmethod
    def register(cls, name: str, backend_cls: Type) -> None:
        """Plugin mechanism — external code can add new backends."""
        cls._registry[name] = backend_cls


# Example: switch storage provider via environment variable
import os
def get_storage() -> StorageBackend:
    provider = os.getenv("STORAGE_BACKEND", "local")
    if provider == "s3":
        return StorageBackendFactory.create("s3", bucket=os.getenv("S3_BUCKET", "my-bucket"))
    elif provider == "azure":
        return StorageBackendFactory.create("azure", container=os.getenv("AZURE_CONTAINER", "uploads"))
    return StorageBackendFactory.create("local", base_dir="/tmp/uploads")


# ── 2. Singleton Pattern ──────────────────────────────────────────────────────
# Use when: one instance per process is required (connection pools, config)

class AppConfig:
    """
    Application configuration singleton.
    Loads from environment once; all code shares the same instance.
    """
    _instance: ClassVar[Optional["AppConfig"]] = None

    def __init__(self) -> None:
        self.database_url: str = os.getenv("DATABASE_URL", "postgresql://localhost/app")
        self.redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379")
        self.secret_key: str = os.getenv("SECRET_KEY", "dev-secret-change-in-production")
        self.debug: bool = os.getenv("DEBUG", "false").lower() == "true"
        self.max_upload_size_mb: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))

    @classmethod
    def get(cls) -> "AppConfig":
        if cls._instance is None:
            cls._instance = cls()
            logger.info("AppConfig initialized")
        return cls._instance

    @classmethod
    def reset_for_testing(cls) -> None:
        """Allow test fixtures to reset the singleton with test environment variables."""
        cls._instance = None


# ── 3. Builder Pattern ────────────────────────────────────────────────────────
# Use when: constructing complex objects with many optional parameters

@dataclass
class EmailMessage:
    to: list[str]
    subject: str
    html_body: str
    text_body: str = ""
    cc: list[str] = field(default_factory=list)
    bcc: list[str] = field(default_factory=list)
    reply_to: str = ""
    attachments: list[dict] = field(default_factory=list)
    headers: dict[str, str] = field(default_factory=dict)


class EmailMessageBuilder:
    """Fluent builder for EmailMessage. Avoids a 10-argument constructor."""

    def __init__(self, to: str | list[str]) -> None:
        self._to = [to] if isinstance(to, str) else to
        self._subject = ""
        self._html = ""
        self._text = ""
        self._cc: list[str] = []
        self._bcc: list[str] = []
        self._reply_to = ""
        self._attachments: list[dict] = []
        self._headers: dict[str, str] = {}

    def subject(self, subject: str) -> Self:
        self._subject = subject
        return self

    def html(self, html_content: str) -> Self:
        self._html = html_content
        return self

    def text(self, text_content: str) -> Self:
        self._text = text_content
        return self

    def cc(self, *emails: str) -> Self:
        self._cc.extend(emails)
        return self

    def bcc(self, *emails: str) -> Self:
        self._bcc.extend(emails)
        return self

    def reply_to(self, email: str) -> Self:
        self._reply_to = email
        return self

    def attach(self, filename: str, data: bytes, mime_type: str) -> Self:
        self._attachments.append({
            "filename": filename,
            "data": data,
            "mime_type": mime_type,
        })
        return self

    def header(self, name: str, value: str) -> Self:
        self._headers[name] = value
        return self

    def build(self) -> EmailMessage:
        if not self._subject:
            raise ValueError("Email subject is required.")
        if not self._html and not self._text:
            raise ValueError("Email must have HTML or plain-text body.")
        return EmailMessage(
            to=self._to,
            subject=self._subject,
            html_body=self._html,
            text_body=self._text,
            cc=self._cc,
            bcc=self._bcc,
            reply_to=self._reply_to,
            attachments=self._attachments,
            headers=self._headers,
        )


# Usage — readable, no positional argument confusion
welcome_email = (
    EmailMessageBuilder(to="alice@example.com")
    .subject("Welcome to Our Platform!")
    .html("<h1>Welcome Alice!</h1><p>Thanks for signing up.</p>")
    .text("Welcome Alice! Thanks for signing up.")
    .reply_to("support@platform.com")
    .header("X-Campaign-ID", "welcome-2024")
    .build()
)


# ═══════════════════════════════════════════════════════════════════════════════
# STRUCTURAL PATTERNS
# ═══════════════════════════════════════════════════════════════════════════════


# ── 4. Adapter Pattern ────────────────────────────────────────────────────────
# Use when: wrapping a third-party library behind your own stable interface

class SMSSender(Protocol):
    """Your app's SMS interface — stable regardless of which provider you use."""
    async def send(self, to: str, message: str) -> bool: ...


class TwilioSMSAdapter:
    """Adapts the Twilio SDK to your SMSSender interface."""

    def __init__(self, account_sid: str, auth_token: str, from_number: str) -> None:
        self._sid = account_sid
        self._token = auth_token
        self._from = from_number
        # In production: self._client = Client(account_sid, auth_token)

    async def send(self, to: str, message: str) -> bool:
        logger.info("[Twilio] Sending SMS to %s", to)
        # In production:
        # await asyncio.get_event_loop().run_in_executor(
        #     None,
        #     self._client.messages.create,
        #     body=message, from_=self._from, to=to
        # )
        return True


class VonageSMSAdapter:
    """Adapts Vonage (formerly Nexmo) to the same SMSSender interface."""

    def __init__(self, api_key: str, api_secret: str, from_number: str) -> None:
        self._key = api_key
        self._secret = api_secret
        self._from = from_number

    async def send(self, to: str, message: str) -> bool:
        logger.info("[Vonage] Sending SMS to %s", to)
        return True


class FakeSMSAdapter:
    """
    Test adapter — no real SMS sent. Records calls for test assertions.
    Same interface as production adapters.
    """

    def __init__(self) -> None:
        self.sent_messages: list[dict] = []

    async def send(self, to: str, message: str) -> bool:
        self.sent_messages.append({"to": to, "message": message})
        logger.info("[FakeSMS] Would send to %s: %s", to, message)
        return True


# ── 5. Facade Pattern ─────────────────────────────────────────────────────────
# Use when: a subsystem has too many moving parts; simplify with one entry point

class ReportingFacade:
    """
    Simplifies the complex report generation subsystem.
    Internally coordinates data fetching, formatting, storage, and notification.
    """

    def __init__(
        self,
        data_service: "DataService",
        export_service: "ExportService",
        storage: StorageBackend,
        notifier: SMSSender,
    ) -> None:
        self._data = data_service
        self._export = export_service
        self._storage = storage
        self._notifier = notifier

    async def generate_monthly_report(
        self,
        tenant_id: int,
        month: str,
        notify_phone: str | None = None,
    ) -> str:
        """
        Generate a monthly report in one call.
        Internally: fetch data → generate Excel → upload to S3 → notify.
        Returns the download URL.
        """
        # 1. Fetch raw data
        raw_data = await self._data.fetch_monthly_summary(tenant_id, month)

        # 2. Generate Excel report
        excel_bytes = await self._export.to_excel(raw_data)

        # 3. Upload to cloud storage
        key = f"reports/{tenant_id}/{month}/summary.xlsx"
        url = await self._storage.upload(key, excel_bytes)

        # 4. Optionally notify via SMS
        if notify_phone:
            await self._notifier.send(
                to=notify_phone,
                message=f"Your {month} report is ready. Download: {url}",
            )

        return url


# Stub classes for the facade example
class DataService:
    async def fetch_monthly_summary(self, tenant_id: int, month: str) -> list[dict]:
        return [{"metric": "signups", "value": 142}]

class ExportService:
    async def to_excel(self, data: list[dict]) -> bytes:
        return b"excel-binary-content"


# ── 6. Decorator Pattern ──────────────────────────────────────────────────────
# Use when: adding cross-cutting behavior (retry, rate limiting, timing) to functions

import functools
import time


def retry(max_attempts: int = 3, delay_seconds: float = 1.0, exceptions: tuple = (Exception,)):
    """
    Decorator that retries an async function on failure.
    Use for external service calls that may transiently fail.
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            last_exc: Exception | None = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return await func(*args, **kwargs)
                except exceptions as exc:
                    last_exc = exc
                    if attempt < max_attempts:
                        logger.warning(
                            "Attempt %d/%d failed for %s: %s — retrying in %.1fs",
                            attempt, max_attempts, func.__name__, exc, delay_seconds,
                        )
                        await asyncio.sleep(delay_seconds * attempt)  # exponential backoff
            raise last_exc  # type: ignore
        return wrapper
    return decorator


def timed(func: Callable) -> Callable:
    """Decorator that logs execution time for performance monitoring."""
    @functools.wraps(func)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        try:
            result = await func(*args, **kwargs)
            return result
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.info("%s completed in %.2fms", func.__name__, elapsed_ms)
    return wrapper


# Usage — decorators stack
class ExternalPaymentService:
    @retry(max_attempts=3, delay_seconds=0.5, exceptions=(ConnectionError, TimeoutError))
    @timed
    async def charge(self, amount: Decimal, card_token: str) -> str:
        logger.info("Charging %.2f", amount)
        # In production: call payment gateway API
        return "payment_id_xyz"


# ═══════════════════════════════════════════════════════════════════════════════
# BEHAVIORAL PATTERNS
# ═══════════════════════════════════════════════════════════════════════════════


# ── 7. Strategy Pattern ───────────────────────────────────────────────────────
# Use when: interchangeable algorithms that do the same thing differently

class AuthenticationStrategy(Protocol):
    """Different ways to authenticate a user — all return a user_id or None."""
    async def authenticate(self, credentials: dict) -> int | None: ...


class PasswordAuthStrategy:
    """Standard email + password authentication."""
    async def authenticate(self, credentials: dict) -> int | None:
        email = credentials.get("email", "")
        password = credentials.get("password", "")
        logger.info("[PasswordAuth] Authenticating %s", email)
        # In production: verify password hash, return user_id or None
        return 42 if email and password else None


class OAuthGoogleStrategy:
    """Google OAuth2 authentication."""
    async def authenticate(self, credentials: dict) -> int | None:
        token = credentials.get("google_id_token", "")
        logger.info("[GoogleOAuth] Verifying Google ID token")
        # In production: verify token with Google, find/create user, return user_id
        return 42 if token else None


class APIKeyStrategy:
    """API key authentication for service-to-service calls."""
    async def authenticate(self, credentials: dict) -> int | None:
        api_key = credentials.get("api_key", "")
        logger.info("[APIKey] Verifying API key")
        # In production: lookup key in DB, return associated user_id
        return 99 if api_key.startswith("sk_") else None


class AuthenticationService:
    """Uses whichever strategy is configured — strategy is swappable."""

    def __init__(self, strategy: AuthenticationStrategy) -> None:
        self._strategy = strategy

    def set_strategy(self, strategy: AuthenticationStrategy) -> None:
        """Switch strategy at runtime if needed."""
        self._strategy = strategy

    async def login(self, credentials: dict) -> int | None:
        return await self._strategy.authenticate(credentials)


# ── 8. Observer Pattern ───────────────────────────────────────────────────────
# Use when: one event triggers multiple independent reactions

@dataclass
class DomainEvent:
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class UserRegisteredEvent(DomainEvent):
    user_id: int = 0
    email: str = ""
    plan: str = "free"


@dataclass
class UserDeletedEvent(DomainEvent):
    user_id: int = 0
    email: str = ""


@dataclass
class OrderCompletedEvent(DomainEvent):
    order_id: int = 0
    user_id: int = 0
    amount: Decimal = Decimal("0")


AsyncEventHandler = Callable[[Any], Awaitable[None]]


class EventBus:
    """
    In-process event bus. For distributed systems, back this with
    a message queue (Celery + RabbitMQ, or AWS EventBridge).
    The interface stays the same — only the implementation changes.
    """

    def __init__(self) -> None:
        self._handlers: dict[type, list[AsyncEventHandler]] = {}

    def on(self, event_type: type) -> Callable:
        """Decorator for subscribing handlers."""
        def decorator(handler: AsyncEventHandler) -> AsyncEventHandler:
            if event_type not in self._handlers:
                self._handlers[event_type] = []
            self._handlers[event_type].append(handler)
            return handler
        return decorator

    def subscribe(self, event_type: type, handler: AsyncEventHandler) -> None:
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

    async def publish(self, event: DomainEvent) -> None:
        handlers = self._handlers.get(type(event), [])
        for handler in handlers:
            try:
                await handler(event)
            except Exception as exc:
                logger.error("Handler %s failed: %s", handler.__name__, exc)


# Wire up event handlers
bus = EventBus()


@bus.on(UserRegisteredEvent)
async def send_welcome_email(event: UserRegisteredEvent) -> None:
    logger.info("[EMAIL] Sending welcome to %s", event.email)


@bus.on(UserRegisteredEvent)
async def start_free_trial(event: UserRegisteredEvent) -> None:
    logger.info("[BILLING] Starting free trial for user %d", event.user_id)


@bus.on(UserRegisteredEvent)
async def track_signup_analytics(event: UserRegisteredEvent) -> None:
    logger.info("[ANALYTICS] Tracking signup for %s", event.email)


@bus.on(UserDeletedEvent)
async def cleanup_user_data(event: UserDeletedEvent) -> None:
    logger.info("[CLEANUP] Removing data for user %d", event.user_id)


@bus.on(OrderCompletedEvent)
async def send_order_receipt(event: OrderCompletedEvent) -> None:
    logger.info("[EMAIL] Sending receipt for order %d (%.2f)", event.order_id, event.amount)


# ── 9. Command Pattern ────────────────────────────────────────────────────────
# Use when: encapsulate requests for queuing, undo, or logging

class Command(ABC):
    @abstractmethod
    async def execute(self) -> Any: ...

    async def undo(self) -> None:
        raise NotImplementedError(f"{type(self).__name__} does not support undo.")


@dataclass
class CreateUserCommand(Command):
    email: str
    password_hash: str
    _created_user_id: int | None = field(default=None, init=False, repr=False)

    async def execute(self) -> int:
        logger.info("[CMD] CreateUser email=%s", self.email)
        self._created_user_id = 999  # would be DB-generated
        return self._created_user_id

    async def undo(self) -> None:
        if self._created_user_id is not None:
            logger.info("[CMD UNDO] Deleting user id=%d", self._created_user_id)


@dataclass
class SendEmailCommand(Command):
    to: str
    subject: str
    body: str

    async def execute(self) -> None:
        logger.info("[CMD] SendEmail to=%s subject=%s", self.to, self.subject)

    async def undo(self) -> None:
        raise NotImplementedError("Cannot unsend email.")


@dataclass
class AssignRoleCommand(Command):
    user_id: int
    role_name: str

    async def execute(self) -> None:
        logger.info("[CMD] AssignRole user_id=%d role=%s", self.user_id, self.role_name)

    async def undo(self) -> None:
        logger.info("[CMD UNDO] RevokeRole user_id=%d role=%s", self.user_id, self.role_name)


class CommandProcessor:
    """
    Executes commands sequentially and tracks history for undo.
    Useful for wizard-style flows where you process multiple steps.
    """

    def __init__(self) -> None:
        self._history: list[Command] = []

    async def execute(self, command: Command) -> Any:
        result = await command.execute()
        self._history.append(command)
        return result

    async def undo_last(self) -> None:
        if not self._history:
            logger.info("Nothing to undo.")
            return
        command = self._history.pop()
        await command.undo()

    async def undo_all(self) -> None:
        while self._history:
            await self.undo_last()


# ── 10. Repository Pattern ────────────────────────────────────────────────────
# Use when: abstract persistence details so the domain does not care about SQL

class ReportRepository(Protocol):
    async def find_by_id(self, report_id: int) -> dict | None: ...
    async def find_by_user(self, user_id: int) -> list[dict]: ...
    async def save(self, report: dict) -> dict: ...
    async def delete(self, report_id: int) -> None: ...


class InMemoryReportRepository:
    """
    In-memory implementation of ReportRepository.
    Perfect for unit tests — no database, no mocking framework.
    """

    def __init__(self) -> None:
        self._store: dict[int, dict] = {}
        self._next_id = 1

    async def find_by_id(self, report_id: int) -> dict | None:
        return self._store.get(report_id)

    async def find_by_user(self, user_id: int) -> list[dict]:
        return [r for r in self._store.values() if r.get("user_id") == user_id]

    async def save(self, report: dict) -> dict:
        if "id" not in report:
            report["id"] = self._next_id
            self._next_id += 1
        self._store[report["id"]] = report
        return report

    async def delete(self, report_id: int) -> None:
        self._store.pop(report_id, None)

    def seed(self, *reports: dict) -> None:
        """Convenience method for test setup."""
        for r in reports:
            asyncio.get_event_loop().run_until_complete(self.save(r))


# ═══════════════════════════════════════════════════════════════════════════════
# DEMO — Run all patterns
# ═══════════════════════════════════════════════════════════════════════════════

async def demo() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    print("\n=== Factory Pattern ===")
    storage = StorageBackendFactory.create("local", base_dir="/tmp")
    url = await storage.upload("test/file.txt", b"hello")
    print(f"Uploaded to: {url}")

    print("\n=== Builder Pattern ===")
    msg = (
        EmailMessageBuilder("bob@example.com")
        .subject("Test message")
        .html("<p>Hello Bob</p>")
        .text("Hello Bob")
        .cc("team@example.com")
        .build()
    )
    print(f"Built email: subject={msg.subject!r} cc={msg.cc}")

    print("\n=== Strategy Pattern ===")
    auth_service = AuthenticationService(strategy=PasswordAuthStrategy())
    user_id = await auth_service.login({"email": "alice@example.com", "password": "secret"})
    print(f"Authenticated user_id: {user_id}")

    print("\n=== Observer Pattern ===")
    await bus.publish(UserRegisteredEvent(user_id=42, email="alice@example.com", plan="pro"))

    print("\n=== Command Pattern ===")
    processor = CommandProcessor()
    uid = await processor.execute(CreateUserCommand("new@example.com", "hashed"))
    await processor.execute(AssignRoleCommand(user_id=uid, role_name="viewer"))
    print("Undoing last command:")
    await processor.undo_last()

    print("\n=== Repository Pattern ===")
    repo = InMemoryReportRepository()
    saved = await repo.save({"user_id": 42, "title": "Q1 Report", "data": {}})
    found = await repo.find_by_id(saved["id"])
    print(f"Saved and retrieved: {found}")

    print("\n=== Decorator Pattern ===")
    svc = ExternalPaymentService()
    payment_id = await svc.charge(Decimal("99.99"), "tok_visa")
    print(f"Payment ID: {payment_id}")


if __name__ == "__main__":
    asyncio.run(demo())
