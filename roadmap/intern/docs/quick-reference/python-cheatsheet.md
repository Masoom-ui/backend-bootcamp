# Python Cheat Sheet — Production Python Reference

> Quick reference for Python 3.10+ patterns used in FastAPI development.

---

## Type Hints (Python 3.10+)

```python
# Basic types
x: int = 42
name: str = "Alice"
price: float = 9.99
is_active: bool = True

# Optional — can be None
user_id: int | None = None          # Python 3.10+ syntax
from typing import Optional
user_id: Optional[int] = None       # older syntax (same thing)

# Collections
names: list[str] = []
user_map: dict[str, int] = {}
coordinates: tuple[float, float] = (1.0, 2.0)
unique_ids: set[int] = set()

# Union types
result: int | str | None = None

# Callable
from typing import Callable
handler: Callable[[int, str], bool]

# TypedDict
from typing import TypedDict
class UserDict(TypedDict):
    id: int
    email: str
    is_active: bool

# Literal — restrict to specific values
from typing import Literal
status: Literal["active", "inactive", "pending"] = "active"

# Final — cannot be reassigned
from typing import Final
MAX_RETRIES: Final = 3
```

---

## String Operations

```python
# f-strings (prefer these)
name = "Alice"
age = 30
message = f"Hello, {name}! You are {age} years old."
debug = f"Value: {x!r}"      # repr() of x
formatted = f"{price:.2f}"   # 2 decimal places
padded = f"{n:>10}"          # right-align in 10 chars

# Common methods
s = "  Hello, World!  "
s.strip()           # "Hello, World!"
s.lower()           # "  hello, world!  "
s.upper()           # "  HELLO, WORLD!  "
s.replace("Hello", "Hi")   # "  Hi, World!  "
s.split(", ")       # ["  Hello", "World!  "]
", ".join(["a", "b", "c"])  # "a, b, c"
s.startswith("  He")        # True
s.endswith("!  ")           # True
s.find("World")             # 9 (index) or -1 if not found
"World" in s                # True

# Multiline
text = """
Line 1
Line 2
Line 3
""".strip()
```

---

## List Operations

```python
items = [3, 1, 4, 1, 5, 9, 2, 6]

# Access
items[0]        # 3 (first)
items[-1]       # 6 (last)
items[1:4]      # [1, 4, 1] (slice: start inclusive, end exclusive)
items[:3]       # [3, 1, 4] (first 3)
items[::2]      # [3, 4, 5, 2] (every 2nd)
items[::-1]     # reverse

# Modify
items.append(7)             # add to end
items.insert(0, 99)         # insert at index 0
items.extend([10, 11])      # add multiple
items.remove(1)             # remove FIRST occurrence of value
items.pop()                 # remove and return last
items.pop(0)                # remove and return at index
items.clear()               # remove all

# Info
len(items)                  # length
items.count(1)              # count occurrences of 1
items.index(5)              # index of first occurrence of 5
1 in items                  # True if 1 is in list

# Sorting
items.sort()                # sort in-place (ascending)
items.sort(reverse=True)    # descending
sorted(items)               # returns NEW sorted list
sorted(items, key=lambda x: -x)  # sort by key function

# List comprehensions
squares = [x**2 for x in range(10)]
evens = [x for x in items if x % 2 == 0]
matrix_flat = [val for row in matrix for val in row]

# Functional
list(map(lambda x: x * 2, items))      # apply function to each
list(filter(lambda x: x > 3, items))   # keep items matching condition
```

---

## Dictionary Operations

```python
user = {
    "id": 1,
    "name": "Alice",
    "email": "alice@example.com",
    "is_active": True
}

# Access
user["name"]                # "Alice" (KeyError if missing)
user.get("name")            # "Alice" (None if missing — safe)
user.get("age", 0)          # 0 (default if missing)

# Modify
user["role"] = "admin"      # add/update
del user["role"]            # delete key
user.pop("role", None)      # delete and return (safe — no error if missing)

# Iteration
user.keys()                 # dict_keys(['id', 'name', ...])
user.values()               # dict_values([1, 'Alice', ...])
user.items()                # dict_items([('id', 1), ('name', 'Alice'), ...])

for key, value in user.items():
    print(f"{key}: {value}")

# Merging dicts
base = {"a": 1, "b": 2}
extra = {"b": 99, "c": 3}
merged = {**base, **extra}  # {"a": 1, "b": 99, "c": 3} — extra wins on conflicts
merged = base | extra       # Python 3.9+ syntax (same result)

# Dict comprehension
email_to_user = {u["email"]: u for u in users}
active_users = {k: v for k, v in users.items() if v["is_active"]}

# setdefault
counts = {}
for item in items:
    counts.setdefault(item, 0)
    counts[item] += 1
```

---

## Functions

```python
# Basic
def greet(name: str, greeting: str = "Hello") -> str:
    return f"{greeting}, {name}!"

# *args — variable positional arguments
def add(*numbers: int) -> int:
    return sum(numbers)

add(1, 2, 3, 4)  # 10

# **kwargs — variable keyword arguments
def create_user(**fields: str) -> dict:
    return fields

create_user(name="Alice", email="a@b.com")

# Combined
def func(a, b, *args, keyword_only, **kwargs):
    ...

# Lambda — single expression
square = lambda x: x ** 2
sorted(users, key=lambda u: u["name"])

# Type hints for functions
from typing import Callable
def apply(func: Callable[[int], int], value: int) -> int:
    return func(value)
```

---

## Decorators

```python
import functools

# Basic decorator
def log_calls(func):
    @functools.wraps(func)        # preserves __name__, __doc__
    def wrapper(*args, **kwargs):
        print(f"Calling {func.__name__}")
        result = func(*args, **kwargs)
        print(f"Done {func.__name__}")
        return result
    return wrapper

@log_calls
def my_function():
    pass

# Decorator with arguments
def retry(max_attempts: int = 3):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_attempts - 1:
                        raise
                    print(f"Attempt {attempt + 1} failed: {e}")
        return wrapper
    return decorator

@retry(max_attempts=5)
def flaky_function():
    ...
```

---

## Error Handling

```python
# Try / except / else / finally
try:
    result = 10 / value
except ZeroDivisionError:
    print("Can't divide by zero")
except (TypeError, ValueError) as e:
    print(f"Bad input: {e}")
except Exception as e:
    logger.error("Unexpected error", exc_info=True)
    raise   # re-raise the same exception
else:
    print("No error occurred")     # runs only if no exception
finally:
    print("Always runs")           # cleanup

# Custom exceptions
class AppError(Exception):
    def __init__(self, message: str, code: str = "UNKNOWN_ERROR"):
        super().__init__(message)
        self.code = code

class UserNotFoundError(AppError):
    def __init__(self, user_id: int):
        super().__init__(f"User {user_id} not found", "USER_NOT_FOUND")

raise UserNotFoundError(123)

# Exception chaining
try:
    db.query(...)
except sqlalchemy.exc.OperationalError as e:
    raise DatabaseError("Connection failed") from e
```

---

## Context Managers

```python
# Using built-in context managers
with open("file.txt", "r") as f:
    content = f.read()
# File automatically closed

# Creating with class
class DatabaseConnection:
    def __enter__(self):
        self.conn = connect()
        return self.conn

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.conn.close()
        return False  # Don't suppress exceptions

with DatabaseConnection() as conn:
    conn.execute(...)

# Creating with contextlib
from contextlib import contextmanager

@contextmanager
def timer():
    start = time.time()
    try:
        yield
    finally:
        print(f"Elapsed: {time.time() - start:.2f}s")

with timer():
    expensive_operation()
```

---

## Async / Await

```python
import asyncio

# Async function (coroutine)
async def fetch_user(user_id: int) -> dict:
    await asyncio.sleep(0.1)  # simulate I/O
    return {"id": user_id, "name": "Alice"}

# Run a coroutine
result = asyncio.run(fetch_user(1))

# Await multiple concurrently
async def main():
    # Sequential (slow) — don't do this
    user1 = await fetch_user(1)
    user2 = await fetch_user(2)

    # Concurrent (fast) — do this
    user1, user2 = await asyncio.gather(
        fetch_user(1),
        fetch_user(2)
    )

# Async context manager
class AsyncDB:
    async def __aenter__(self):
        self.conn = await connect()
        return self.conn

    async def __aexit__(self, *args):
        await self.conn.close()

async def query():
    async with AsyncDB() as db:
        return await db.fetch_all("SELECT * FROM users")

# Async generator
async def paginate_users(page_size: int = 100):
    offset = 0
    while True:
        users = await db.fetch(f"SELECT * FROM users LIMIT {page_size} OFFSET {offset}")
        if not users:
            break
        for user in users:
            yield user
        offset += page_size
```

---

## Dataclasses

```python
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class User:
    id: int
    email: str
    name: str
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.now)
    tags: list[str] = field(default_factory=list)  # mutable default

    def __post_init__(self):
        self.email = self.email.lower()  # normalize on creation

@dataclass(frozen=True)        # immutable
class Money:
    amount: float
    currency: str = "USD"

    def __add__(self, other: "Money") -> "Money":
        assert self.currency == other.currency
        return Money(self.amount + other.amount, self.currency)
```

---

## Common Collections & Utilities

```python
from collections import defaultdict, Counter, OrderedDict, deque
from itertools import chain, islice, groupby
from functools import reduce, lru_cache, partial

# defaultdict — never KeyError
word_count = defaultdict(int)
for word in words:
    word_count[word] += 1

# Counter — count occurrences
from collections import Counter
counts = Counter(["a", "b", "a", "c", "a"])
counts.most_common(2)  # [("a", 3), ("b", 1)]

# deque — fast append/pop from both ends
q = deque(maxlen=100)  # sliding window
q.appendleft(new_item)
q.pop()

# lru_cache — memoization
@lru_cache(maxsize=256)
def expensive_function(n: int) -> int:
    ...

# groupby
from itertools import groupby
users_by_dept = {
    dept: list(members)
    for dept, members in groupby(
        sorted(users, key=lambda u: u["department"]),
        key=lambda u: u["department"]
    )
}
```

---

## Comprehension Quick Reference

```python
# List
[expr for item in iterable if condition]

# Dict
{key_expr: val_expr for item in iterable if condition}

# Set
{expr for item in iterable if condition}

# Generator (memory efficient — doesn't build list in memory)
(expr for item in iterable if condition)

# Nested
[[cell for cell in row] for row in matrix]

# With multiple iterables
[(x, y) for x in [1,2,3] for y in [4,5,6] if x != y]
```

---

## PEP 8 Quick Rules

```python
# ✅ Variables and functions: snake_case
user_id = 1
def get_user(): ...

# ✅ Classes: PascalCase
class UserService: ...

# ✅ Constants: SCREAMING_SNAKE_CASE
MAX_RETRY_COUNT = 3

# ✅ Private: single underscore prefix
def _helper(): ...

# ✅ Line length: 88 characters (Black default)

# ✅ Imports: stdlib → third-party → local, alphabetical within group
import os
import sys

import fastapi
import pydantic

from app.models import User
from app.services import UserService

# ✅ Spaces around operators
x = 1 + 2
def f(x: int = 0) -> int:  # no spaces around = in default args

# ✅ Two blank lines between top-level functions/classes
class A: ...

                   # ← two blank lines
class B: ...
```
