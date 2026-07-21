# 🔴 Advanced — Production Python

This module covers the Python features you will encounter immediately when reading or writing FastAPI, SQLAlchemy, and Pydantic code. Type hints are mandatory, async is required for FastAPI, and proper OOP is expected throughout the codebase.

---

## Table of Contents

1. [Type Hinting (Python 3.10+)](#1-type-hinting-python-310)
2. [Dataclasses](#2-dataclasses)
3. [Context Managers (Advanced)](#3-context-managers-advanced)
4. [Async Programming](#4-async-programming)
5. [Advanced OOP](#5-advanced-oop)
6. [Python Tooling](#6-python-tooling)
7. [Modules & Packages](#7-modules--packages)
8. [Common Mistakes](#8-common-mistakes)
9. [Quiz](#9-quiz)

---

## 1. Type Hinting (Python 3.10+)

Type hints are annotations that tell readers (and tools like mypy, Pydantic, FastAPI) what types a variable, parameter, or return value should be. They are **not enforced at runtime** by default — they are metadata.

### Basic Type Hints

```python
# Variable annotations
name: str = "Alice"
age: int = 30
price: float = 19.99
is_active: bool = True

# Function annotations
def greet(name: str) -> str:
    return f"Hello, {name}!"

def add(a: int, b: int) -> int:
    return a + b

def process(data: list[str]) -> dict[str, int]:
    return {item: len(item) for item in data}

# No return value
def log_message(msg: str) -> None:
    print(msg)
```

### Optional and Union (Python 3.10+ Syntax)

```python
# OLD way (still valid, from typing module)
from typing import Optional, Union

def get_user(user_id: int) -> Optional[dict]:   # can return dict or None
    ...

def process(value: Union[int, str]) -> str:     # int or str
    return str(value)

# NEW way — Python 3.10+ (preferred)
def get_user(user_id: int) -> dict | None:      # cleaner syntax
    ...

def process(value: int | str) -> str:
    return str(value)

# None is equivalent to type(None)
x: int | None = None   # x is either an int or None
```

### Collection Types

```python
# Python 3.9+: use built-in types directly (lowercase)
def process_names(names: list[str]) -> dict[str, int]:
    return {name: len(name) for name in names}

# tuple — fixed-length, specify each type
def get_coords() -> tuple[float, float]:
    return 51.5, -0.1

# tuple of variable length
def get_numbers() -> tuple[int, ...]:
    return (1, 2, 3, 4, 5)

# set
def unique_tags(tags: list[str]) -> set[str]:
    return set(tags)

# Nested types
users: list[dict[str, str | int]] = [
    {"name": "Alice", "age": 30},
]
```

### Callable

```python
from typing import Callable

# A function that takes two ints and returns a bool
Predicate = Callable[[int, int], bool]

def apply_filter(numbers: list[int], predicate: Predicate) -> list[int]:
    return [n for n in numbers if predicate(n, 0)]

# A function with no args that returns string
Factory = Callable[[], str]
```

### TypeVar and Generic

Used to write functions that work with any type while preserving type information:

```python
from typing import TypeVar

T = TypeVar("T")

def first(items: list[T]) -> T | None:
    """Return first item of any typed list."""
    return items[0] if items else None

# TypeVar ensures the return type matches the list element type
result: str | None = first(["a", "b", "c"])    # mypy knows result is str | None
number: int | None = first([1, 2, 3])           # mypy knows number is int | None
```

### Generic Classes

```python
from typing import Generic, TypeVar

T = TypeVar("T")

class Stack(Generic[T]):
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

# Type-safe usage
int_stack: Stack[int] = Stack()
int_stack.push(1)
int_stack.push(2)
print(int_stack.pop())  # 2
```

### Protocol — Structural Typing (Duck Typing)

A Protocol defines a structural interface — if an object has the right methods, it satisfies the protocol (no explicit inheritance required):

```python
from typing import Protocol

class Drawable(Protocol):
    def draw(self) -> str:
        ...   # Protocol body uses ... not pass

class Circle:
    def draw(self) -> str:
        return "Drawing a circle"

class Square:
    def draw(self) -> str:
        return "Drawing a square"

class Triangle:
    # Does NOT have draw() — won't satisfy Drawable
    def render(self) -> str:
        return "Rendering a triangle"

def render_all(shapes: list[Drawable]) -> None:
    for shape in shapes:
        print(shape.draw())

# Circle and Square satisfy Drawable without inheriting from it
shapes = [Circle(), Square()]
render_all(shapes)
# Drawing a circle
# Drawing a square
```

### TypedDict

For dicts with known keys and types:

```python
from typing import TypedDict

class UserDict(TypedDict):
    id: int
    name: str
    email: str

class UserDictPartial(TypedDict, total=False):
    # All fields optional
    name: str
    email: str

def process_user(user: UserDict) -> str:
    return f"{user['name']} <{user['email']}>"

user: UserDict = {"id": 1, "name": "Alice", "email": "alice@example.com"}
print(process_user(user))  # Alice <alice@example.com>
```

### Annotated

`Annotated` lets you attach metadata to types — used by FastAPI and Pydantic:

```python
from typing import Annotated

# Annotated[type, metadata...]
UserId = Annotated[int, "must be positive"]
Email = Annotated[str, "must be valid email format"]

# FastAPI uses this pattern:
# from fastapi import Query
# def search(q: Annotated[str, Query(min_length=3)]) -> list[str]: ...
```

### Literal Types

Constrain a type to specific values:

```python
from typing import Literal

Role = Literal["admin", "editor", "viewer"]
HttpMethod = Literal["GET", "POST", "PUT", "DELETE", "PATCH"]

def create_endpoint(method: HttpMethod, path: str) -> None:
    print(f"{method} {path}")

create_endpoint("GET", "/users")    # ok
# create_endpoint("CONNECT", "/")  # mypy error: not a valid HttpMethod
```

### Final

`Final` indicates a value should not be re-assigned:

```python
from typing import Final

MAX_CONNECTIONS: Final = 100
API_VERSION: Final[str] = "v2"

# Attempting to reassign will cause a mypy error:
# MAX_CONNECTIONS = 200  # error: Cannot assign to final name "MAX_CONNECTIONS"
```

### Running mypy — Type Checking

```bash
# Install
pip install mypy

# Check a single file
mypy script.py

# Check entire project
mypy .

# Example mypy errors and fixes:
```

```python
# ERROR: Incompatible return type
def get_name() -> str:
    return 42          # error: Incompatible return value type (got "int", expected "str")

# FIX:
def get_name() -> str:
    return str(42)

# ERROR: Item assignment on None
def process(items: list[int] | None) -> None:
    items.append(1)    # error: Item "None" of "list[int] | None" has no attribute "append"

# FIX: narrow the type first
def process(items: list[int] | None) -> None:
    if items is not None:
        items.append(1)

# ERROR: Argument type mismatch
def double(x: int) -> int:
    return x * 2

double("hello")   # error: Argument 1 to "double" has incompatible type "str"; expected "int"
```

---

## 2. Dataclasses

Dataclasses are Python classes that automatically generate `__init__`, `__repr__`, `__eq__` and more. Use them for data-holding objects.

### Basic Dataclass

```python
from dataclasses import dataclass, field

@dataclass
class User:
    id: int
    name: str
    email: str
    role: str = "user"     # default value
    is_active: bool = True

# __init__ is auto-generated
alice = User(id=1, name="Alice", email="alice@example.com")
print(alice)
# User(id=1, name='Alice', email='alice@example.com', role='user', is_active=True)

# __eq__ is auto-generated
alice2 = User(id=1, name="Alice", email="alice@example.com")
print(alice == alice2)  # True

bob = User(id=2, name="Bob", email="bob@example.com", role="admin")
print(bob)  # User(id=2, name='Bob', email='bob@example.com', role='admin', is_active=True)
```

### field() — Advanced Defaults

```python
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class Post:
    title: str
    content: str
    tags: list[str] = field(default_factory=list)       # mutable default — use factory!
    created_at: datetime = field(default_factory=datetime.now)
    # Hidden from repr:
    _internal_cache: dict = field(default_factory=dict, repr=False)
    # Excluded from __init__:
    word_count: int = field(init=False)

    def __post_init__(self) -> None:
        # Runs after __init__ — good for computed fields and validation
        self.word_count = len(self.content.split())
        self.title = self.title.strip()
        if not self.title:
            raise ValueError("Post title cannot be empty")

post = Post(title="Hello World", content="This is my first post")
print(post.title)       # Hello World
print(post.word_count)  # 5
print(post.tags)        # []
print(post.tags is post.word_count)  # False — each instance gets its own list
```

### Frozen Dataclasses

A frozen dataclass is immutable — attempting to change a field raises a `FrozenInstanceError`:

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Point:
    x: float
    y: float

    def distance_to(self, other: "Point") -> float:
        return ((self.x - other.x) ** 2 + (self.y - other.y) ** 2) ** 0.5

p1 = Point(0.0, 0.0)
p2 = Point(3.0, 4.0)
print(p1.distance_to(p2))  # 5.0

# p1.x = 1.0  # FrozenInstanceError: cannot assign to field 'x'

# Frozen dataclasses can be used as dict keys (they're hashable)
distances = {p1: "origin", p2: "other"}
```

### Dataclass Inheritance

```python
from dataclasses import dataclass

@dataclass
class BaseEntity:
    id: int
    created_at: str = ""

@dataclass
class User(BaseEntity):
    name: str = ""
    email: str = ""

@dataclass
class AdminUser(User):
    permissions: list[str] = None

    def __post_init__(self):
        if self.permissions is None:
            self.permissions = ["read", "write", "delete", "admin"]

admin = AdminUser(id=1, name="Alice", email="alice@example.com")
print(admin)
# AdminUser(id=1, created_at='', name='Alice', email='alice@example.com', permissions=['read', 'write', 'delete', 'admin'])
```

### Dataclass vs Pydantic

```python
# Dataclass: fast, built-in, no runtime validation
@dataclass
class DataUser:
    id: int
    name: str
    age: int = 0

u = DataUser(id="not_an_int", name="Alice")  # No error — types not enforced!
print(u.id)    # "not_an_int" — type hint is ignored at runtime

# Pydantic: validates types at runtime, converts where possible
from pydantic import BaseModel

class PydanticUser(BaseModel):
    id: int
    name: str
    age: int = 0

u2 = PydanticUser(id="42", name="Alice")   # "42" is converted to int 42
print(u2.id)   # 42 (int)

# PydanticUser(id="bad", name="Alice")  # ValidationError!
```

**When to use which:**
- Use `@dataclass` for internal data structures where performance matters and input is trusted
- Use `Pydantic` for API request/response models where input comes from users

---

## 3. Context Managers (Advanced)

### contextlib.suppress

Suppress specific exceptions silently:

```python
from contextlib import suppress

# Instead of:
try:
    import ujson as json
except ImportError:
    import json

# You can write:
with suppress(ImportError):
    import ujson as json   # If ujson not installed, silently continue

# Common use — deleting a file that might not exist
from pathlib import Path
with suppress(FileNotFoundError):
    Path("temp_file.txt").unlink()
```

### contextlib.asynccontextmanager

For async context managers:

```python
from contextlib import asynccontextmanager
import asyncio

@asynccontextmanager
async def managed_http_client():
    """Async context manager for an HTTP client."""
    import httpx
    async with httpx.AsyncClient() as client:
        yield client
    # cleanup happens here

# Usage
async def main():
    async with managed_http_client() as client:
        response = await client.get("https://httpbin.org/get")
        print(response.status_code)
```

### ExitStack

`ExitStack` lets you manage a dynamic number of context managers:

```python
from contextlib import ExitStack

def process_files(filenames: list[str]) -> None:
    """Open and process multiple files, closing all on error."""
    with ExitStack() as stack:
        files = [
            stack.enter_context(open(name, "r"))
            for name in filenames
        ]
        # If any open() fails, all previously opened files are closed
        for f in files:
            print(f.readline())
```

---

## 4. Async Programming

### The Problem: Blocking I/O

Traditional (synchronous) Python is single-threaded. When your code waits for a database query or HTTP response, it blocks — nothing else can run.

```
Sync (one thread):
Request 1: ──DB query(500ms)──────────────── Response
Request 2:                    ──DB query(500ms)── Response
Total time: 1000ms

Async (one thread, event loop):
Request 1: ──DB query(500ms)──────────────── Response
Request 2:   ──DB query(500ms)────────────── Response
Total time: ~500ms
```

### async def and await

```python
import asyncio

async def fetch_user(user_id: int) -> dict:
    """Simulate a database query."""
    print(f"Fetching user {user_id}...")
    await asyncio.sleep(0.5)    # non-blocking sleep (simulates DB wait)
    print(f"Done fetching user {user_id}")
    return {"id": user_id, "name": f"User {user_id}"}

async def main():
    user = await fetch_user(1)
    print(user)

# Run the async function
asyncio.run(main())
# Fetching user 1...
# Done fetching user 1
# {'id': 1, 'name': 'User 1'}
```

**Key rules:**
- `async def` creates a coroutine function — calling it returns a coroutine object, not the result
- `await` pauses the current coroutine and yields control back to the event loop until the awaited thing completes
- You can only `await` inside `async def` functions
- `asyncio.run()` is the entry point — runs the event loop

### asyncio.gather() — Concurrent Execution

The real power: run multiple async operations concurrently:

```python
import asyncio
import time

async def fetch_user(user_id: int) -> dict:
    await asyncio.sleep(0.5)   # simulate 500ms DB query
    return {"id": user_id, "name": f"User {user_id}"}

async def sequential():
    """Runs one at a time — slow."""
    start = time.perf_counter()
    u1 = await fetch_user(1)
    u2 = await fetch_user(2)
    u3 = await fetch_user(3)
    elapsed = time.perf_counter() - start
    print(f"Sequential: {elapsed:.2f}s")   # ~1.5s
    return [u1, u2, u3]

async def concurrent():
    """Runs all at once — fast."""
    start = time.perf_counter()
    users = await asyncio.gather(
        fetch_user(1),
        fetch_user(2),
        fetch_user(3),
    )
    elapsed = time.perf_counter() - start
    print(f"Concurrent: {elapsed:.2f}s")   # ~0.5s
    return users

asyncio.run(sequential())
asyncio.run(concurrent())
```

### asyncio.create_task()

`create_task()` schedules a coroutine to run concurrently without immediately awaiting it:

```python
import asyncio

async def notify_user(user_id: int, msg: str) -> None:
    await asyncio.sleep(0.1)   # simulate sending notification
    print(f"Notified user {user_id}: {msg}")

async def process_order(order_id: int) -> dict:
    print(f"Processing order {order_id}")
    await asyncio.sleep(0.3)   # simulate order processing

    # Start notification in background — don't wait for it
    task = asyncio.create_task(
        notify_user(42, f"Order {order_id} processed!")
    )

    result = {"order_id": order_id, "status": "complete"}

    await task  # wait for it before function returns
    return result

asyncio.run(process_order(1001))
```

### Async Context Managers

Use `async with` for resources that need async setup/teardown:

```python
import asyncio

class AsyncDatabase:
    async def __aenter__(self):
        print("Connecting to database...")
        await asyncio.sleep(0.1)   # simulate connection
        print("Connected!")
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        print("Closing database connection")
        await asyncio.sleep(0.05)   # simulate cleanup
        return False

    async def query(self, sql: str) -> list:
        await asyncio.sleep(0.2)   # simulate query
        return [{"id": 1, "name": "Alice"}]

async def main():
    async with AsyncDatabase() as db:
        results = await db.query("SELECT * FROM users")
        print(results)

asyncio.run(main())
```

### Async Generators

```python
import asyncio

async def async_range(start: int, stop: int, delay: float = 0.1):
    """Yield numbers with async delay between each."""
    for i in range(start, stop):
        await asyncio.sleep(delay)
        yield i

async def main():
    async for n in async_range(1, 6):
        print(n)

asyncio.run(main())
# 1  2  3  4  5  (one per ~100ms)
```

### Real Example: Async HTTP Client with httpx

```python
import asyncio
import httpx

async def fetch_json(client: httpx.AsyncClient, url: str) -> dict:
    response = await client.get(url)
    response.raise_for_status()
    return response.json()

async def fetch_multiple(urls: list[str]) -> list[dict]:
    async with httpx.AsyncClient(timeout=10.0) as client:
        tasks = [fetch_json(client, url) for url in urls]
        return await asyncio.gather(*tasks)

async def main():
    urls = [
        "https://jsonplaceholder.typicode.com/todos/1",
        "https://jsonplaceholder.typicode.com/todos/2",
        "https://jsonplaceholder.typicode.com/todos/3",
    ]
    results = await fetch_multiple(urls)
    for r in results:
        print(r.get("title", "no title"))

asyncio.run(main())
```

### Why FastAPI Is Async

FastAPI runs on an ASGI server (like Uvicorn). Each `async def` endpoint handler runs on the event loop. When the handler `await`s a database query, the event loop can serve other requests:

```python
from fastapi import FastAPI
import asyncio

app = FastAPI()

@app.get("/users/{user_id}")
async def get_user(user_id: int) -> dict:
    # This await lets other requests run while we wait for the DB
    user = await db.fetch_user(user_id)   # non-blocking
    return user

# If you use a sync def instead, FastAPI runs it in a thread pool
# to avoid blocking the event loop — but it's less efficient
@app.get("/sync-endpoint")
def sync_endpoint() -> dict:
    # Runs in a thread pool — ok for CPU-bound work
    return {"message": "sync response"}
```

**Rule:** Use `async def` for I/O-bound endpoints (DB, HTTP calls). Use `def` for CPU-bound work.

---

## 5. Advanced OOP

### Dunder (Magic) Methods

Dunder methods (double underscore) allow your classes to integrate with Python's built-in syntax and functions.

```python
class Vector:
    """A 2D vector with full operator support."""

    def __init__(self, x: float, y: float) -> None:
        self.x = x
        self.y = y

    def __repr__(self) -> str:
        """Developer representation — used in REPL, logs."""
        return f"Vector({self.x!r}, {self.y!r})"

    def __str__(self) -> str:
        """User-friendly string — used by print(), str()."""
        return f"({self.x}, {self.y})"

    def __eq__(self, other: object) -> bool:
        """Enable == comparison."""
        if not isinstance(other, Vector):
            return NotImplemented
        return self.x == other.x and self.y == other.y

    def __hash__(self) -> int:
        """Enable use as dict key / in sets."""
        return hash((self.x, self.y))

    def __len__(self) -> int:
        """Enable len() — return number of components."""
        return 2

    def __getitem__(self, index: int) -> float:
        """Enable indexing: v[0] → x, v[1] → y."""
        if index == 0:
            return self.x
        elif index == 1:
            return self.y
        raise IndexError(f"Vector index {index} out of range")

    def __add__(self, other: "Vector") -> "Vector":
        """Enable + operator."""
        return Vector(self.x + other.x, self.y + other.y)

    def __mul__(self, scalar: float) -> "Vector":
        """Enable v * scalar."""
        return Vector(self.x * scalar, self.y * scalar)

    def __abs__(self) -> float:
        """Enable abs(v) — magnitude."""
        return (self.x ** 2 + self.y ** 2) ** 0.5

v1 = Vector(3, 4)
v2 = Vector(1, 2)

print(v1)           # (3, 4)
print(repr(v1))     # Vector(3, 4)
print(v1 + v2)      # (4, 6)
print(v1 * 2)       # (6, 8)
print(abs(v1))      # 5.0
print(v1[0])        # 3
print(len(v1))      # 2
print(v1 == Vector(3, 4))  # True

vectors = {v1, v2}   # Works because __hash__ is defined
```

### Properties

Properties let you add logic to attribute access without changing the API:

```python
class BankAccount:
    def __init__(self, owner: str, initial_balance: float = 0.0) -> None:
        self.owner = owner
        self._balance = initial_balance   # private by convention

    @property
    def balance(self) -> float:
        """Read-only balance."""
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
            raise ValueError(f"Insufficient funds: have {self._balance}, need {amount}")
        self._balance -= amount

class Temperature:
    def __init__(self, celsius: float = 0.0) -> None:
        self._celsius = celsius

    @property
    def celsius(self) -> float:
        return self._celsius

    @celsius.setter
    def celsius(self, value: float) -> None:
        if value < -273.15:
            raise ValueError(f"Temperature below absolute zero: {value}")
        self._celsius = value

    @property
    def fahrenheit(self) -> float:
        return self._celsius * 9/5 + 32

    @fahrenheit.setter
    def fahrenheit(self, value: float) -> None:
        self.celsius = (value - 32) * 5/9   # validates via celsius setter

t = Temperature(100)
print(t.celsius)      # 100
print(t.fahrenheit)   # 212.0
t.fahrenheit = 32
print(t.celsius)      # 0.0
```

### Abstract Classes

Abstract classes define an interface that subclasses must implement:

```python
from abc import ABC, abstractmethod

class DataStore(ABC):
    """Abstract interface for a data store."""

    @abstractmethod
    def get(self, key: str) -> str | None:
        """Retrieve a value by key."""
        ...

    @abstractmethod
    def set(self, key: str, value: str) -> None:
        """Store a key-value pair."""
        ...

    @abstractmethod
    def delete(self, key: str) -> bool:
        """Delete a key. Returns True if key existed."""
        ...

    def get_or_default(self, key: str, default: str) -> str:
        """Non-abstract — shared implementation for all subclasses."""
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

# store = DataStore()  # TypeError: Can't instantiate abstract class
store = InMemoryStore()
store.set("user:1", "Alice")
print(store.get("user:1"))           # Alice
print(store.get_or_default("user:2", "Unknown"))  # Unknown
```

### Multiple Inheritance and MRO

Python supports multiple inheritance. The Method Resolution Order (MRO) determines which method is called when multiple parents define it.

```python
class Flyable:
    def move(self) -> str:
        return "flying"

    def describe(self) -> str:
        return "I can fly"

class Swimmable:
    def move(self) -> str:
        return "swimming"

    def describe(self) -> str:
        return "I can swim"

class Duck(Flyable, Swimmable):
    pass

d = Duck()
print(d.move())      # flying  ← Flyable comes first in MRO
print(d.describe())  # I can fly

# Inspect MRO
print(Duck.__mro__)
# (<class 'Duck'>, <class 'Flyable'>, <class 'Swimmable'>, <class 'object'>)

# Using super() with multiple inheritance — cooperative multiple inheritance
class Base:
    def greet(self) -> str:
        return "Hello from Base"

class Mixin:
    def greet(self) -> str:
        return f"Mixin + {super().greet()}"   # calls next in MRO

class Child(Mixin, Base):
    def greet(self) -> str:
        return f"Child + {super().greet()}"

print(Child().greet())   # Child + Mixin + Hello from Base
```

### Metaclasses (Overview)

A metaclass is the class of a class. Normally you don't need them — but understanding them helps you understand how FastAPI and SQLAlchemy work internally.

```python
# type is the default metaclass — every class in Python is an instance of type
print(type(int))    # <class 'type'>
print(type(str))    # <class 'type'>

class MyClass:
    pass

print(type(MyClass))  # <class 'type'>

# Custom metaclass — runs when the class is defined
class SingletonMeta(type):
    _instances: dict = {}

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]

class Database(metaclass=SingletonMeta):
    def __init__(self) -> None:
        self.connection_count = 0

db1 = Database()
db2 = Database()
print(db1 is db2)   # True — same object
```

---

## 6. Python Tooling

### PEP8 — Common Violations

PEP8 is the Python style guide. These are the 10 most common violations:

```python
# 1. Line too long (max 79 chars for code, 72 for docstrings)
# BAD
result = some_function_with_a_long_name(argument_one, argument_two, argument_three, argument_four)

# GOOD
result = some_function_with_a_long_name(
    argument_one,
    argument_two,
    argument_three,
    argument_four,
)

# 2. Missing whitespace around operators
# BAD
x=1+2
y = x*2+3

# GOOD
x = 1 + 2
y = x * 2 + 3

# 3. Wrong number of blank lines
# BAD — no blank lines between functions
def func_a(): pass
def func_b(): pass

# GOOD — two blank lines between top-level definitions
def func_a():
    pass


def func_b():
    pass

# 4. Trailing whitespace — invisible, but tools flag it

# 5. Wrong import order
# BAD
import mymodule
import os
from typing import List
import sys

# GOOD — stdlib, then third-party, then local; alphabetical within groups
import os
import sys
from typing import List

import mymodule

# 6. Spaces inside brackets
# BAD
x = ( 1, 2, 3 )
y = [ 1, 2, 3 ]

# GOOD
x = (1, 2, 3)
y = [1, 2, 3]

# 7. Using bare except
# BAD
try:
    risky()
except:   # catches EVERYTHING including KeyboardInterrupt, SystemExit
    pass

# GOOD
try:
    risky()
except Exception as e:
    logger.error(e)

# 8. Comparing to True/False/None with ==
# BAD
if x == True:  ...
if x == None:  ...

# GOOD
if x:        ...
if x is None: ...

# 9. Not using enumerate
# BAD
for i in range(len(items)):
    print(i, items[i])

# GOOD
for i, item in enumerate(items):
    print(i, item)

# 10. Naming conventions
# BAD
class myClass: ...
MY_FUNCTION = lambda: None
CONSTANT = 1   # should be UPPER_CASE only if truly constant

# GOOD
class MyClass: ...            # PascalCase for classes
def my_function(): ...        # snake_case for functions and variables
MY_CONSTANT = 1               # UPPER_SNAKE_CASE for module-level constants
```

### Black — Auto-Formatter

Black reformats your code to a consistent style automatically. You never argue about formatting again.

```bash
# Install
pip install black

# Format a file
black script.py

# Format entire project (respect pyproject.toml settings)
black .

# Check without modifying (for CI)
black --check .

# Show diff without applying
black --diff script.py
```

Black is opinionated — it makes most decisions for you. Configure line length:

```toml
# pyproject.toml
[tool.black]
line-length = 100
target-version = ["py310", "py311"]
```

### Ruff — Fast Linter

Ruff replaces flake8, isort, and many pylint rules. It is extremely fast (written in Rust).

```bash
# Install
pip install ruff

# Check for issues
ruff check .

# Fix automatically fixable issues
ruff check --fix .

# Format (ruff also does formatting, similar to black)
ruff format .
```

```toml
# pyproject.toml
[tool.ruff]
line-length = 100
target-version = "py310"

[tool.ruff.lint]
select = [
    "E",    # pycodestyle errors
    "W",    # pycodestyle warnings
    "F",    # pyflakes
    "I",    # isort
    "B",    # flake8-bugbear
    "UP",   # pyupgrade — modernize syntax
]
ignore = ["E501"]   # line too long — let black handle this

[tool.ruff.lint.isort]
known-first-party = ["app"]
```

### mypy — Type Checking Setup

```toml
# pyproject.toml
[tool.mypy]
python_version = "3.10"
strict = true           # enables all strict checks
warn_return_any = true
warn_unused_configs = true
ignore_missing_imports = true   # for packages without type stubs
```

```bash
# Run type checking
mypy app/

# Run with specific settings
mypy --strict script.py
```

---

## 7. Modules & Packages

### Import Styles

```python
# Import a module
import os
import json
import pathlib

# Use module attribute
path = os.path.join("a", "b")

# Import specific names from a module
from os.path import join, exists
from pathlib import Path

# Use directly
path = join("a", "b")

# Import with alias
import numpy as np
import pandas as pd
from datetime import datetime as dt

# Import everything (avoid — pollutes namespace)
# from os.path import *   ← DON'T DO THIS
```

### Creating a Package

A package is a directory containing an `__init__.py` file:

```
myapp/
├── __init__.py
├── models/
│   ├── __init__.py
│   ├── user.py
│   └── post.py
├── services/
│   ├── __init__.py
│   └── auth.py
└── utils/
    ├── __init__.py
    └── helpers.py
```

```python
# myapp/__init__.py
"""MyApp — main package."""
__version__ = "1.0.0"
__all__ = ["create_app"]   # controls what `from myapp import *` exports

def create_app() -> "FastAPI":
    from fastapi import FastAPI
    app = FastAPI()
    return app
```

### Relative Imports

Inside a package, use relative imports to refer to sibling modules:

```python
# myapp/services/auth.py

# Absolute import (works from anywhere)
from myapp.models.user import User

# Relative import (relative to current package)
from ..models.user import User    # ..  means go up one package level
from .base import BaseService     # .   means current package
```

### `__all__`

Controls what `from module import *` exports and documents the public API:

```python
# myapp/utils/helpers.py

__all__ = ["slugify", "paginate"]   # only these are "public"

def slugify(text: str) -> str:
    ...

def paginate(total: int, page: int) -> dict:
    ...

def _internal_helper() -> None:   # underscore prefix = private
    ...
```

### sys.path

Python searches these directories for modules, in order:

```python
import sys

# Print all directories Python searches for modules
for path in sys.path:
    print(path)

# Add a custom directory to the path (usually not needed with proper packaging)
sys.path.insert(0, "/path/to/my/modules")

# Better approach: use pyproject.toml / setup.py for proper packaging
```

---

## 8. Common Mistakes

### Mistake 1: Mixing sync and async incorrectly

```python
import asyncio

# BAD — calling async function from sync context without await
async def async_func():
    return 42

# This doesn't run the function — returns a coroutine object
result = async_func()   # <coroutine object async_func at 0x...>
print(result)           # NOT 42

# GOOD
result = asyncio.run(async_func())   # 42

# Or within another async function:
async def caller():
    result = await async_func()      # 42
```

### Mistake 2: Not closing async resources

```python
# BAD
client = httpx.AsyncClient()
response = await client.get(url)   # client never closed

# GOOD
async with httpx.AsyncClient() as client:
    response = await client.get(url)
# client is closed automatically
```

### Mistake 3: Missing type stub handling in mypy

```python
# If a third-party package has no type stubs, mypy complains
# Add to pyproject.toml:
# [tool.mypy.overrides]
# module = ["some_package.*"]
# ignore_missing_imports = true
```

### Mistake 4: Using list[str] in Python < 3.9

```python
# Python 3.8 and below — must use typing module
from typing import List, Dict, Optional

def process(names: List[str]) -> Dict[str, int]: ...

# Python 3.9+
def process(names: list[str]) -> dict[str, int]: ...

# Python 3.10+
def get_user(id: int) -> dict | None: ...
```

### Mistake 5: Forgetting `__hash__` when defining `__eq__`

```python
# Python automatically removes __hash__ when you define __eq__
# If you want the object to be hashable (usable in sets/dicts),
# you must explicitly define __hash__:

class Point:
    def __init__(self, x, y):
        self.x = x
        self.y = y

    def __eq__(self, other):
        return self.x == other.x and self.y == other.y

    def __hash__(self):              # Required if you define __eq__
        return hash((self.x, self.y))
```

---

## 9. Quiz

1. What is the difference between `list[str]` (Python 3.9+) and `List[str]` from `typing`?

2. What does a `Protocol` class define, and how is it different from `ABC`?

3. Why must `@dataclass` use `field(default_factory=list)` instead of `field(default=[])`?

4. What is the difference between `async def` and `def` in FastAPI? When should you use each?

5. What does `await asyncio.gather(task1, task2, task3)` do and why is it faster than three sequential `await` calls?

6. What is the MRO and how does Python resolve method calls with multiple inheritance?

7. Write a `@dataclass` for a `Product` with `name: str`, `price: float`, `tags: list[str]`, where `tags` defaults to an empty list and `price` is validated to be positive in `__post_init__`.

8. What is the difference between `__repr__` and `__str__`? When is each called?

9. Explain why this code is wrong and how to fix it:
   ```python
   async def main():
       result = fetch_user(1)   # fetch_user is async
       print(result)
   ```

10. What does `TypeVar` enable? Give an example where a regular type hint would lose information.

11. What does `Final` mean in type hints and what tool enforces it?

12. What is the difference between `Literal["GET", "POST"]` and `str` as a type hint?

13. Why would you use `contextlib.suppress` instead of a try/except block?

14. Describe the purpose of `__all__` in a Python module.

15. You have a class that should never be instantiated directly but defines three abstract methods. What Python construct do you use?

16. What does the `@property` decorator enable that regular attribute access does not?

17. Write a generic function `last_item(items: list[T]) -> T | None` using `TypeVar` and explain what it provides over `def last_item(items: list) -> object`.

18. Describe how `asyncio.create_task()` differs from `await coroutine()`. When would you prefer `create_task()`?

19. What is a frozen dataclass? Give a use case where immutability is important.

20. A function decorated with `@timer` and `@log_calls` (in that order) is called. In what order do the decorators execute?
