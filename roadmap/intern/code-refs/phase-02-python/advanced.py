"""
================================================================================
advanced.py — Production Python Reference
================================================================================
Covers all Advanced-level topics from docs/phase-02-python/03-advanced.md

Run with:
    python code-refs/phase-02-python/advanced.py

Requires: pip install httpx  (only for the async HTTP example at the end)
================================================================================
"""

from __future__ import annotations

import asyncio
import functools
import time
from abc import ABC, abstractmethod
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass, field
from typing import (
    Annotated,
    Callable,
    Final,
    Generic,
    Literal,
    Protocol,
    TypeVar,
    TypedDict,
    runtime_checkable,
)


# ==============================================================================
# SECTION 1: TYPE HINTING (Python 3.10+)
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 1: TYPE HINTING")
print("=" * 60)

# --- Basic annotations ---
name: str = "Alice"
age: int = 30
price: float = 19.99
is_active: bool = True


def greet(name: str) -> str:
    return f"Hello, {name}!"


def add(a: int, b: int) -> int:
    return a + b


print(greet("Alice"))   # Hello, Alice!
print(add(3, 4))        # 7


# --- Union and Optional (Python 3.10+ pipe syntax) ---
def get_user(user_id: int) -> dict | None:
    users = {1: {"name": "Alice"}, 2: {"name": "Bob"}}
    return users.get(user_id)


print(get_user(1))    # {'name': 'Alice'}
print(get_user(99))   # None


def process(value: int | str) -> str:
    return str(value)


print(process(42))      # 42
print(process("hello")) # hello


# --- Collection types ---
def process_names(names: list[str]) -> dict[str, int]:
    return {name: len(name) for name in names}


print(process_names(["alice", "bob", "carol"]))
# {'alice': 5, 'bob': 3, 'carol': 5}


def get_coords() -> tuple[float, float]:
    return 51.5, -0.1


lat, lon = get_coords()
print(f"Lat: {lat}, Lon: {lon}")


# --- Callable ---
Predicate = Callable[[int, int], bool]


def apply_filter(numbers: list[int], predicate: Predicate) -> list[int]:
    return [n for n in numbers if predicate(n, 0)]


positives = apply_filter([-2, -1, 0, 1, 2, 3], lambda n, _: n > 0)
print(positives)   # [1, 2, 3]


# --- TypeVar and Generic ---
T = TypeVar("T")


def first(items: list[T]) -> T | None:
    """Return first item, preserving element type."""
    return items[0] if items else None


str_first: str | None = first(["a", "b", "c"])    # mypy knows it's str | None
int_first: int | None = first([1, 2, 3])           # mypy knows it's int | None
print(f"first str: {str_first}")   # first str: a
print(f"first int: {int_first}")   # first int: 1


class Stack(Generic[T]):
    """A type-safe stack."""

    def __init__(self) -> None:
        self._items: list[T] = []

    def push(self, item: T) -> None:
        self._items.append(item)

    def pop(self) -> T:
        if not self._items:
            raise IndexError("Stack is empty")
        return self._items.pop()

    def peek(self) -> T | None:
        return self._items[-1] if self._items else None

    def __len__(self) -> int:
        return len(self._items)


int_stack: Stack[int] = Stack()
int_stack.push(1)
int_stack.push(2)
int_stack.push(3)
print(int_stack.pop())    # 3
print(int_stack.peek())   # 2
print(len(int_stack))     # 2


# --- Protocol (structural typing) ---
@runtime_checkable
class Drawable(Protocol):
    def draw(self) -> str:
        ...


class Circle:
    def draw(self) -> str:
        return "Drawing circle ○"


class Square:
    def draw(self) -> str:
        return "Drawing square □"


class Triangle:
    def render(self) -> str:
        return "Rendering triangle △"


def render_all(shapes: list[Drawable]) -> None:
    for shape in shapes:
        print(shape.draw())


shapes: list[Drawable] = [Circle(), Square()]
render_all(shapes)
# Drawing circle ○
# Drawing square □

# Runtime protocol check
print(isinstance(Circle(), Drawable))    # True
print(isinstance(Triangle(), Drawable)) # False


# --- TypedDict ---
class UserDict(TypedDict):
    id: int
    name: str
    email: str


def format_user(user: UserDict) -> str:
    return f"[{user['id']}] {user['name']} <{user['email']}>"


user_record: UserDict = {"id": 1, "name": "Alice", "email": "alice@example.com"}
print(format_user(user_record))   # [1] Alice <alice@example.com>


# --- Literal types ---
Role = Literal["admin", "editor", "viewer"]
HttpMethod = Literal["GET", "POST", "PUT", "DELETE", "PATCH"]


def set_role(user_id: int, role: Role) -> None:
    print(f"Set user {user_id} role to {role}")


set_role(1, "admin")    # ok
set_role(2, "viewer")   # ok
# set_role(3, "superuser")  # mypy error: not a valid Role


# --- Final ---
MAX_CONNECTIONS: Final = 100
API_VERSION: Final[str] = "v2"

print(f"Max connections: {MAX_CONNECTIONS}")
print(f"API version: {API_VERSION}")


# ==============================================================================
# SECTION 2: DATACLASSES
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 2: DATACLASSES")
print("=" * 60)

# --- Basic dataclass ---
@dataclass
class User:
    id: int
    name: str
    email: str
    role: str = "user"
    is_active: bool = True


alice = User(id=1, name="Alice", email="alice@example.com")
print(alice)
# User(id=1, name='Alice', email='alice@example.com', role='user', is_active=True)

alice2 = User(id=1, name="Alice", email="alice@example.com")
print(alice == alice2)   # True  (auto-generated __eq__)

bob = User(id=2, name="Bob", email="bob@example.com", role="admin")
print(bob)


# --- field() with default_factory ---
@dataclass
class Post:
    title: str
    content: str
    tags: list[str] = field(default_factory=list)
    view_count: int = field(default=0)
    word_count: int = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self.title = self.title.strip()
        if not self.title:
            raise ValueError("Post title cannot be empty")
        self.word_count = len(self.content.split())


p1 = Post(title="Hello World", content="This is my first post here")
p2 = Post(title="FastAPI Guide", content="Learn FastAPI step by step", tags=["fastapi", "python"])

print(p1)
# Post(title='Hello World', content='This is my first post here', tags=[], view_count=0)
print(p1.word_count)   # 6
print(p2.tags)         # ['fastapi', 'python']

# Each instance gets its own list
p1.tags.append("beginners")
print(p1.tags)   # ['beginners']
print(p2.tags)   # ['fastapi', 'python']  — not affected


# --- Frozen dataclass (immutable) ---
@dataclass(frozen=True)
class Point:
    x: float
    y: float

    def distance_to(self, other: Point) -> float:
        return ((self.x - other.x) ** 2 + (self.y - other.y) ** 2) ** 0.5


p1_pt = Point(0.0, 0.0)
p2_pt = Point(3.0, 4.0)

print(p1_pt.distance_to(p2_pt))   # 5.0

# p1_pt.x = 1.0  # FrozenInstanceError

# Frozen dataclasses are hashable
point_labels = {p1_pt: "origin", p2_pt: "offset"}
print(point_labels[p1_pt])   # origin


# --- Dataclass inheritance ---
@dataclass
class BaseEntity:
    id: int
    created_at: str = ""


@dataclass
class UserEntity(BaseEntity):
    name: str = ""
    email: str = ""


@dataclass
class AdminUserEntity(UserEntity):
    permissions: list[str] = field(default_factory=lambda: ["read", "write", "delete", "admin"])

    def has_permission(self, perm: str) -> bool:
        return perm in self.permissions


admin = AdminUserEntity(id=1, name="Alice", email="alice@example.com")
print(admin)
print(admin.has_permission("admin"))   # True
print(admin.has_permission("sudo"))    # False


# ==============================================================================
# SECTION 3: ADVANCED OOP — DUNDER METHODS
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 3: ADVANCED OOP — DUNDER METHODS")
print("=" * 60)


class Vector:
    """A 2D vector with full operator support."""

    def __init__(self, x: float, y: float) -> None:
        self.x = x
        self.y = y

    def __repr__(self) -> str:
        return f"Vector({self.x!r}, {self.y!r})"

    def __str__(self) -> str:
        return f"({self.x}, {self.y})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Vector):
            return NotImplemented
        return self.x == other.x and self.y == other.y

    def __hash__(self) -> int:
        return hash((self.x, self.y))

    def __len__(self) -> int:
        return 2

    def __getitem__(self, index: int) -> float:
        if index == 0:
            return self.x
        elif index == 1:
            return self.y
        raise IndexError(f"Vector index {index} out of range")

    def __add__(self, other: Vector) -> Vector:
        return Vector(self.x + other.x, self.y + other.y)

    def __mul__(self, scalar: float) -> Vector:
        return Vector(self.x * scalar, self.y * scalar)

    def __abs__(self) -> float:
        return (self.x ** 2 + self.y ** 2) ** 0.5

    def __bool__(self) -> bool:
        return self.x != 0 or self.y != 0


v1 = Vector(3, 4)
v2 = Vector(1, 2)

print(str(v1))               # (3, 4)
print(repr(v1))              # Vector(3, 4)
print(v1 + v2)               # (4, 6)
print(v1 * 2)                # (6, 8)
print(abs(v1))               # 5.0
print(v1[0], v1[1])          # 3 4
print(len(v1))               # 2
print(v1 == Vector(3, 4))    # True
print(bool(Vector(0, 0)))    # False
print(bool(v1))              # True

vectors_set = {v1, v2}       # uses __hash__
print(len(vectors_set))      # 2


# --- Properties ---
class BankAccount:
    def __init__(self, owner: str, initial_balance: float = 0.0) -> None:
        self.owner = owner
        self._balance = initial_balance

    @property
    def balance(self) -> float:
        return self._balance

    @property
    def balance_formatted(self) -> str:
        return f"${self._balance:,.2f}"

    def deposit(self, amount: float) -> None:
        if amount <= 0:
            raise ValueError("Deposit amount must be positive")
        self._balance += amount

    def withdraw(self, amount: float) -> None:
        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive")
        if amount > self._balance:
            raise ValueError(f"Insufficient funds")
        self._balance -= amount


account = BankAccount("Alice", 1000.0)
account.deposit(500.0)
account.withdraw(200.0)
print(account.balance_formatted)   # $1,300.00

# account.balance = 9999  # AttributeError: can't set attribute (no setter defined)


class Temperature:
    def __init__(self, celsius: float = 0.0) -> None:
        self._celsius = celsius

    @property
    def celsius(self) -> float:
        return self._celsius

    @celsius.setter
    def celsius(self, value: float) -> None:
        if value < -273.15:
            raise ValueError(f"Below absolute zero: {value}")
        self._celsius = value

    @property
    def fahrenheit(self) -> float:
        return self._celsius * 9 / 5 + 32

    @fahrenheit.setter
    def fahrenheit(self, value: float) -> None:
        self.celsius = (value - 32) * 5 / 9


t = Temperature(100)
print(t.fahrenheit)   # 212.0
t.fahrenheit = 32
print(t.celsius)      # 0.0


# --- Abstract classes ---
class DataStore(ABC):
    """Abstract interface for a key-value data store."""

    @abstractmethod
    def get(self, key: str) -> str | None:
        ...

    @abstractmethod
    def set(self, key: str, value: str) -> None:
        ...

    @abstractmethod
    def delete(self, key: str) -> bool:
        ...

    def get_or_default(self, key: str, default: str) -> str:
        """Concrete method — available to all subclasses."""
        result = self.get(key)
        return result if result is not None else default


class InMemoryStore(DataStore):
    def __init__(self) -> None:
        self._data: dict[str, str] = {}

    def get(self, key: str) -> str | None:
        return self._data.get(key)

    def set(self, key: str, value: str) -> None:
        self._data[key] = value

    def delete(self, key: str) -> bool:
        if key in self._data:
            del self._data[key]
            return True
        return False


store = InMemoryStore()
store.set("user:1", "Alice")
store.set("user:2", "Bob")
print(store.get("user:1"))                    # Alice
print(store.get_or_default("user:99", "?"))   # ?
print(store.delete("user:2"))                 # True
print(store.delete("user:2"))                 # False (already deleted)


# --- Multiple inheritance and MRO ---
class Flyable:
    def move(self) -> str:
        return "flying"


class Swimmable:
    def move(self) -> str:
        return "swimming"


class Duck(Flyable, Swimmable):
    pass


d = Duck()
print(d.move())         # flying  (Flyable comes first in MRO)
print(Duck.__mro__)     # (<class 'Duck'>, <class 'Flyable'>, <class 'Swimmable'>, <class 'object'>)


# ==============================================================================
# SECTION 4: ASYNC PROGRAMMING
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 4: ASYNC PROGRAMMING")
print("=" * 60)


# --- Basic async/await ---
async def fetch_user(user_id: int) -> dict:
    """Simulate a database query."""
    await asyncio.sleep(0.1)   # non-blocking sleep
    return {"id": user_id, "name": f"User {user_id}"}


async def basic_example() -> None:
    user = await fetch_user(1)
    print(f"Got user: {user}")


asyncio.run(basic_example())
# Got user: {'id': 1, 'name': 'User 1'}


# --- Sequential vs concurrent ---
async def sequential_fetch() -> None:
    start = time.perf_counter()
    u1 = await fetch_user(1)
    u2 = await fetch_user(2)
    u3 = await fetch_user(3)
    elapsed = time.perf_counter() - start
    print(f"Sequential: {elapsed:.2f}s — got {[u['name'] for u in [u1, u2, u3]]}")


async def concurrent_fetch() -> None:
    start = time.perf_counter()
    users = await asyncio.gather(
        fetch_user(1),
        fetch_user(2),
        fetch_user(3),
    )
    elapsed = time.perf_counter() - start
    print(f"Concurrent: {elapsed:.2f}s — got {[u['name'] for u in users]}")


asyncio.run(sequential_fetch())
# Sequential: 0.30s — got ['User 1', 'User 2', 'User 3']

asyncio.run(concurrent_fetch())
# Concurrent: 0.10s — got ['User 1', 'User 2', 'User 3']


# --- create_task ---
async def background_notify(user_id: int, msg: str) -> None:
    await asyncio.sleep(0.05)
    print(f"  [notify] User {user_id}: {msg}")


async def process_order(order_id: int) -> dict:
    print(f"Processing order {order_id}...")
    await asyncio.sleep(0.1)

    # Start notification concurrently
    task = asyncio.create_task(
        background_notify(42, f"Order {order_id} complete!")
    )

    result = {"order_id": order_id, "status": "complete"}
    await task  # ensure it finishes before we return
    return result


asyncio.run(process_order(1001))
# Processing order 1001...
#   [notify] User 42: Order 1001 complete!


# --- Async context manager ---
class AsyncDB:
    async def __aenter__(self) -> AsyncDB:
        print("  [db] Connecting...")
        await asyncio.sleep(0.02)
        print("  [db] Connected")
        return self

    async def __aexit__(self, *args) -> bool:
        print("  [db] Closing connection")
        await asyncio.sleep(0.01)
        return False

    async def query(self, sql: str) -> list[dict]:
        await asyncio.sleep(0.05)
        return [{"id": 1, "name": "Alice"}]


async def use_db() -> None:
    async with AsyncDB() as db:
        rows = await db.query("SELECT * FROM users LIMIT 1")
        print(f"  [db] Result: {rows}")


asyncio.run(use_db())


# --- Async generator ---
async def async_paginate(total: int, page_size: int = 3):
    """Yield pages of items asynchronously."""
    for start in range(0, total, page_size):
        await asyncio.sleep(0.02)   # simulate fetching a page
        page_items = list(range(start + 1, min(start + page_size + 1, total + 1)))
        yield page_items


async def consume_pages() -> None:
    async for page in async_paginate(total=10, page_size=3):
        print(f"Page: {page}")


asyncio.run(consume_pages())
# Page: [1, 2, 3]
# Page: [4, 5, 6]
# Page: [7, 8, 9]
# Page: [10]


# --- asynccontextmanager ---
@asynccontextmanager
async def managed_client():
    """Async context manager for an HTTP client (without httpx for demo)."""
    print("  [client] Initializing client")
    client = {"initialized": True}
    try:
        yield client
    finally:
        client["initialized"] = False
        print("  [client] Client closed")


async def use_client() -> None:
    async with managed_client() as client:
        print(f"  [client] Client initialized: {client['initialized']}")


asyncio.run(use_client())


# --- gather with error handling ---
async def maybe_fail(n: int) -> int:
    await asyncio.sleep(0.05)
    if n == 2:
        raise ValueError(f"Task {n} failed")
    return n * 10


async def gather_with_errors() -> None:
    results = await asyncio.gather(
        maybe_fail(1),
        maybe_fail(2),
        maybe_fail(3),
        return_exceptions=True,   # don't raise, collect exceptions in results
    )
    for i, result in enumerate(results, 1):
        if isinstance(result, Exception):
            print(f"  Task {i} error: {result}")
        else:
            print(f"  Task {i} result: {result}")


asyncio.run(gather_with_errors())
# Task 1 result: 10
# Task 2 error: Task 2 failed
# Task 3 result: 30


# ==============================================================================
# SECTION 5: CONTEXTLIB ADVANCED
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 5: CONTEXTLIB ADVANCED")
print("=" * 60)

# --- suppress ---
from pathlib import Path

with suppress(FileNotFoundError):
    Path("nonexistent_file.txt").unlink()   # no error even though file doesn't exist
print("suppress: file not found error was suppressed")

# --- ExitStack ---
from contextlib import ExitStack


def process_temp_files(count: int) -> None:
    """Create and process multiple temp files, cleaning up on exit."""
    paths = [Path(f"_temp_{i}.txt") for i in range(count)]

    # Write temp files
    for p in paths:
        p.write_text(f"Content of {p.name}")

    with ExitStack() as stack:
        files = [stack.enter_context(open(p, "r")) for p in paths]
        for f in files:
            content = f.read()
            print(f"  {f.name}: {content[:20]}")
    # All files closed automatically

    # Cleanup
    for p in paths:
        p.unlink()


process_temp_files(3)


# ==============================================================================
# SECTION 6: MODULES AND PACKAGES DEMO
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 6: MODULE PATTERNS")
print("=" * 60)

# __all__ controls public API
__all__ = ["greet", "Vector", "Stack", "InMemoryStore"]

# Demonstrate sys.path
import sys
print(f"Python executable: {sys.executable}")
print(f"sys.path[:3]: {sys.path[:3]}")


# ==============================================================================
# SECTION 7: COMBINED PRODUCTION EXAMPLE
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 7: COMBINED EXAMPLE — ASYNC API SIMULATION")
print("=" * 60)


# Typed exceptions
class ServiceError(Exception):
    pass


class UserNotFoundError(ServiceError):
    def __init__(self, user_id: int):
        super().__init__(f"User {user_id} not found")
        self.user_id = user_id


# TypedDict for API responses
class UserResponse(TypedDict):
    id: int
    name: str
    email: str
    role: Role


# Dataclass for service config
@dataclass(frozen=True)
class ServiceConfig:
    host: str
    port: int
    max_connections: int = 10
    timeout_seconds: float = 5.0


# Protocol for any user repository
class UserRepository(Protocol):
    async def find_by_id(self, user_id: int) -> dict | None:
        ...

    async def find_all(self, limit: int, offset: int) -> list[dict]:
        ...


# Concrete in-memory implementation
class InMemoryUserRepo:
    """Satisfies UserRepository protocol without explicitly inheriting."""

    def __init__(self) -> None:
        self._users: dict[int, dict] = {
            1: {"id": 1, "name": "Alice", "email": "alice@example.com", "role": "admin"},
            2: {"id": 2, "name": "Bob",   "email": "bob@example.com",   "role": "user"},
            3: {"id": 3, "name": "Carol", "email": "carol@example.com", "role": "editor"},
        }

    async def find_by_id(self, user_id: int) -> dict | None:
        await asyncio.sleep(0.02)   # simulate DB latency
        return self._users.get(user_id)

    async def find_all(self, limit: int = 10, offset: int = 0) -> list[dict]:
        await asyncio.sleep(0.03)
        all_users = list(self._users.values())
        return all_users[offset:offset + limit]


# Service layer with decorators
def async_log_calls(func):
    """Async-compatible logging decorator."""
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        print(f"  [svc] → {func.__name__}({args[1:]})")  # skip self
        start = time.perf_counter()
        result = await func(*args, **kwargs)
        elapsed = (time.perf_counter() - start) * 1000
        print(f"  [svc] ← {func.__name__} {elapsed:.1f}ms")
        return result
    return wrapper


class UserService:
    def __init__(self, repo: InMemoryUserRepo, config: ServiceConfig) -> None:
        self._repo = repo
        self._config = config

    @async_log_calls
    async def get_user(self, user_id: int) -> UserResponse:
        user = await self._repo.find_by_id(user_id)
        if user is None:
            raise UserNotFoundError(user_id)
        return user  # type: ignore[return-value]

    @async_log_calls
    async def list_users(self, page: int = 1, per_page: int = 10) -> list[UserResponse]:
        offset = (page - 1) * per_page
        users = await self._repo.find_all(limit=per_page, offset=offset)
        return users  # type: ignore[return-value]

    @async_log_calls
    async def get_multiple(self, user_ids: list[int]) -> list[UserResponse | None]:
        """Fetch multiple users concurrently."""
        tasks = [self._repo.find_by_id(uid) for uid in user_ids]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        return [r if not isinstance(r, Exception) else None for r in results]


async def main() -> None:
    config = ServiceConfig(host="localhost", port=5432)
    repo = InMemoryUserRepo()
    service = UserService(repo, config)

    # Get single user
    print("\nFetching user 1:")
    user = await service.get_user(1)
    print(f"  Result: {user['name']} ({user['role']})")

    # Handle not found
    print("\nFetching user 999:")
    try:
        await service.get_user(999)
    except UserNotFoundError as e:
        print(f"  Not found: {e}")

    # Fetch multiple concurrently
    print("\nFetching users 1, 2, 3 concurrently:")
    start = time.perf_counter()
    users = await service.get_multiple([1, 2, 3])
    elapsed = time.perf_counter() - start
    print(f"  Got {len(users)} users in {elapsed:.2f}s")
    for u in users:
        if u:
            print(f"    - {u['name']}")

    # List all users
    print("\nListing all users (page 1):")
    all_users = await service.list_users(page=1, per_page=10)
    for u in all_users:
        print(f"  [{u['id']}] {u['name']} — {u['role']}")


asyncio.run(main())
