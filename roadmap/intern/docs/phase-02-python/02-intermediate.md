# 🟡 Intermediate — Python Power Features

This module covers the features that make Python expressive and powerful. Decorators, generators, and context managers are used everywhere in production code — especially in FastAPI. Do not skip this section.

---

## Table of Contents

1. [Decorators](#1-decorators)
2. [Lambda Functions](#2-lambda-functions)
3. [Generators & Iterators](#3-generators--iterators)
4. [Error Handling](#4-error-handling)
5. [File I/O](#5-file-io)
6. [Comprehensions (Advanced)](#6-comprehensions-advanced)
7. [Common Mistakes](#7-common-mistakes)
8. [Quiz](#8-quiz)

---

## 1. Decorators

A decorator is a function that wraps another function to extend its behavior — without modifying the original function's code. This is one of the most powerful patterns in Python.

### Step 1 — Functions Are Objects

Before decorators make sense, you need to understand that functions in Python are first-class objects — you can pass them around, store them in variables, and return them from other functions.

```python
def greet(name: str) -> str:
    return f"Hello, {name}!"

# Assign function to a variable
say_hello = greet
print(say_hello("Alice"))   # Hello, Alice!

# Pass function as an argument
def call_with_alice(func):
    return func("Alice")

print(call_with_alice(greet))  # Hello, Alice!

# Return a function from a function
def make_multiplier(factor: int):
    def multiply(x: int) -> int:
        return x * factor
    return multiply   # returns the inner function

double = make_multiplier(2)
triple = make_multiplier(3)

print(double(5))   # 10
print(triple(5))   # 15
```

### Step 2 — A Manual Wrapper

Here is a decorator implemented manually — without the `@` syntax:

```python
def my_function():
    print("Running my_function")

def add_logging(func):
    """Wrap a function to log when it's called."""
    def wrapper():
        print(f"Calling {func.__name__}")
        result = func()
        print(f"Finished {func.__name__}")
        return result
    return wrapper

# Wrap manually
logged_function = add_logging(my_function)
logged_function()
# Calling my_function
# Running my_function
# Finished my_function
```

### Step 3 — The @ Syntax

The `@decorator` syntax is just shorthand for `func = decorator(func)`:

```python
@add_logging
def my_function():
    print("Running my_function")

# Exactly equivalent to:
# my_function = add_logging(my_function)

my_function()
# Calling my_function
# Running my_function
# Finished my_function
```

### Step 4 — functools.wraps

Without `functools.wraps`, the wrapper replaces the original function's metadata. Always use it.

```python
import functools

def bad_decorator(func):
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper

def good_decorator(func):
    @functools.wraps(func)   # preserves __name__, __doc__, __module__
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper

@bad_decorator
def my_func():
    """My docstring."""
    pass

@good_decorator
def my_func2():
    """My docstring."""
    pass

print(my_func.__name__)    # wrapper  ← WRONG
print(my_func2.__name__)   # my_func2 ← CORRECT
print(my_func2.__doc__)    # My docstring.
```

### Practical Decorator: Logging

```python
import functools
import logging

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

def log_calls(func):
    """Log entry, exit, and any exceptions for a function."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        logger.info(f"→ Entering {func.__name__}(args={args}, kwargs={kwargs})")
        try:
            result = func(*args, **kwargs)
            logger.info(f"← {func.__name__} returned {result!r}")
            return result
        except Exception as e:
            logger.error(f"✗ {func.__name__} raised {type(e).__name__}: {e}")
            raise
    return wrapper

@log_calls
def divide(a: float, b: float) -> float:
    return a / b

divide(10, 2)
# INFO: → Entering divide(args=(10, 2), kwargs={})
# INFO: ← divide returned 5.0

divide(5, 0)
# INFO: → Entering divide(args=(5, 0), kwargs={})
# ERROR: ✗ divide raised ZeroDivisionError: division by zero
```

### Practical Decorator: Timing

```python
import functools
import time

def timer(func):
    """Measure how long a function takes to run."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - start
        print(f"{func.__name__} took {elapsed:.4f}s")
        return result
    return wrapper

@timer
def slow_sum(n: int) -> int:
    return sum(range(n))

result = slow_sum(10_000_000)
# slow_sum took 0.2341s
```

### Decorator with Arguments

To accept arguments, you need an extra layer of nesting:

```python
import functools

def retry(max_attempts: int = 3, exceptions: tuple = (Exception,)):
    """Retry a function up to max_attempts times on failure."""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    print(f"Attempt {attempt}/{max_attempts} failed: {e}")
            raise last_exception
        return wrapper
    return decorator

@retry(max_attempts=3, exceptions=(ValueError, ConnectionError))
def fetch_data(url: str) -> str:
    import random
    if random.random() < 0.7:
        raise ConnectionError(f"Connection to {url} failed")
    return f"Data from {url}"

try:
    data = fetch_data("https://api.example.com/data")
    print(f"Got: {data}")
except ConnectionError:
    print("All retries exhausted")
```

### Stacked Decorators

Multiple decorators are applied bottom-up (innermost first):

```python
import functools

def bold(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        return f"<b>{func(*args, **kwargs)}</b>"
    return wrapper

def italic(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        return f"<i>{func(*args, **kwargs)}</i>"
    return wrapper

@bold
@italic
def greet(name: str) -> str:
    return f"Hello, {name}!"

# Equivalent to: bold(italic(greet))("Alice")
print(greet("Alice"))   # <b><i>Hello, Alice!</i></b>
```

### Class-Based Decorator

Sometimes a class is clearer than nested functions, especially when state is needed:

```python
import functools

class CallCounter:
    """Track how many times a function is called."""

    def __init__(self, func):
        functools.update_wrapper(self, func)
        self.func = func
        self.count = 0

    def __call__(self, *args, **kwargs):
        self.count += 1
        print(f"{self.func.__name__} has been called {self.count} time(s)")
        return self.func(*args, **kwargs)

@CallCounter
def add(a: int, b: int) -> int:
    return a + b

add(1, 2)   # add has been called 1 time(s)
add(3, 4)   # add has been called 2 time(s)
add(5, 6)   # add has been called 3 time(s)
print(add.count)  # 3
```

### FastAPI Connection

`@app.get("/users/")` is a decorator. FastAPI's `app.get()` method returns a decorator that:
1. Registers the function as a handler for `GET /users/`
2. Wraps it with request parsing, validation, and response serialization

```python
from fastapi import FastAPI

app = FastAPI()

# This is syntactically identical to:
# create_user = app.post("/users/")(create_user)
@app.post("/users/")
async def create_user(data: dict) -> dict:
    return {"id": 1, **data}

# @app.get is a method that returns a decorator
# The decorator registers the route and wraps the function
```

---

## 2. Lambda Functions

Lambdas are anonymous, single-expression functions. Use them for short, throwaway logic.

### Syntax

```python
# lambda arguments: expression
square = lambda x: x ** 2
print(square(5))   # 25

add = lambda a, b: a + b
print(add(3, 4))   # 7

# Lambda with no arguments
greeting = lambda: "Hello!"
print(greeting())  # Hello!
```

### When to Use Lambda

The primary use case is as a key function for `sorted()`, `max()`, `min()`, `map()`, and `filter()`.

```python
# sorted() with key
users = [
    {"name": "Charlie", "age": 35},
    {"name": "Alice",   "age": 28},
    {"name": "Bob",     "age": 32},
]

by_age = sorted(users, key=lambda u: u["age"])
by_name = sorted(users, key=lambda u: u["name"])

print([u["name"] for u in by_age])   # ['Alice', 'Bob', 'Charlie']
print([u["name"] for u in by_name])  # ['Alice', 'Bob', 'Charlie']

# Descending
by_age_desc = sorted(users, key=lambda u: u["age"], reverse=True)
print([u["name"] for u in by_age_desc])  # ['Charlie', 'Bob', 'Alice']

# Sort by multiple keys — sort by age, then name
mixed = [
    {"name": "Bob",   "age": 30},
    {"name": "Alice", "age": 30},
    {"name": "Carol", "age": 25},
]
sorted_mixed = sorted(mixed, key=lambda u: (u["age"], u["name"]))
print([u["name"] for u in sorted_mixed])  # ['Carol', 'Alice', 'Bob']

# map() — apply function to each element
prices = [10.0, 24.99, 5.50, 100.0]
discounted = list(map(lambda p: p * 0.9, prices))
print(discounted)  # [9.0, 22.491, 4.95, 90.0]

# filter() — keep elements where function returns True
active_users = [
    {"name": "Alice", "active": True},
    {"name": "Bob",   "active": False},
    {"name": "Carol", "active": True},
]
active_only = list(filter(lambda u: u["active"], active_users))
print([u["name"] for u in active_only])  # ['Alice', 'Carol']
```

### Lambda vs Regular Function

```python
# Use lambda for simple, one-line key functions
sorted_items = sorted(items, key=lambda x: x.created_at)

# Use a regular function for anything more complex
def sort_key(item):
    """
    Complex sort key — can't do this in a lambda.
    Sort by status first, then by date, with special handling for pending.
    """
    status_order = {"active": 0, "pending": 1, "inactive": 2}
    return (status_order.get(item["status"], 99), item["created_at"])

sorted_items = sorted(items, key=sort_key)
```

**Rule of thumb:** If the lambda is more than ~30 characters, use a named function.

---

## 3. Generators & Iterators

Generators are functions that produce values one at a time, on demand. They are memory-efficient for large data.

### What Is an Iterator?

An iterator is any object that implements two methods:
- `__iter__()` — returns the iterator itself
- `__next__()` — returns the next value or raises `StopIteration`

```python
# Lists are iterable but not iterators
my_list = [1, 2, 3]
my_iter = iter(my_list)    # Get an iterator from the list

print(next(my_iter))   # 1
print(next(my_iter))   # 2
print(next(my_iter))   # 3
# next(my_iter)        # StopIteration!

# Python's for loop does this internally
# for item in my_list:
#     is equivalent to:
#     iterator = iter(my_list)
#     while True:
#         try:
#             item = next(iterator)
#             ... loop body ...
#         except StopIteration:
#             break
```

### The yield Keyword — Generator Functions

When a function uses `yield`, it becomes a generator function. Calling it returns a generator object (not executing the body immediately). Each `next()` call runs until the next `yield`.

```python
def count_up(start: int, end: int):
    """Generate integers from start to end (inclusive)."""
    current = start
    while current <= end:
        yield current    # pause here, return current, resume on next next()
        current += 1

# Get a generator object
counter = count_up(1, 5)
print(counter)        # <generator object count_up at 0x...>

# Consume values one by one
print(next(counter))  # 1
print(next(counter))  # 2

# Or consume all at once with a for loop
for n in count_up(1, 5):
    print(n)
# 1 2 3 4 5

# Or convert to a list
print(list(count_up(1, 5)))  # [1, 2, 3, 4, 5]
```

### Memory Efficiency

A generator produces values lazily — it doesn't compute or store everything at once.

```python
# Memory comparison
import sys

# List — computes and stores ALL values immediately
big_list = [x ** 2 for x in range(1_000_000)]
print(f"List size: {sys.getsizeof(big_list):,} bytes")    # ~8,000,000 bytes

# Generator — stores nothing except current state
big_gen = (x ** 2 for x in range(1_000_000))
print(f"Generator size: {sys.getsizeof(big_gen)} bytes")   # ~112 bytes

# Both produce the same values when consumed
print(sum(big_list) == sum(big_gen))  # True
```

### Real Example: Large File Reading

```python
def read_large_file(filepath: str):
    """
    Read a large file line by line without loading it all into memory.
    Ideal for log files, CSVs with millions of rows, etc.
    """
    with open(filepath, "r") as f:
        for line in f:
            yield line.rstrip("\n")

def count_errors(filepath: str) -> int:
    """Count error lines without loading entire file into RAM."""
    return sum(1 for line in read_large_file(filepath) if "ERROR" in line)

# Traditional approach (bad for large files):
# lines = open(filepath).readlines()  # loads everything!
# errors = sum(1 for l in lines if "ERROR" in l)
```

### Generator Expressions

Like list comprehensions but lazy:

```python
# List comprehension — evaluates everything now
squares_list = [x ** 2 for x in range(10)]   # [0, 1, 4, ..., 81]

# Generator expression — evaluates on demand
squares_gen = (x ** 2 for x in range(10))    # generator object

# Both work in for loops and sum()
print(sum(x ** 2 for x in range(10)))   # 285  ← most efficient — no parens needed inside sum()

# Use generator when you only need to iterate once
# Use list when you need to iterate multiple times or use len()
```

### Fibonacci Generator

```python
def fibonacci():
    """Generate Fibonacci numbers indefinitely."""
    a, b = 0, 1
    while True:
        yield a
        a, b = b, a + b

# Get first 10 Fibonacci numbers
gen = fibonacci()
fibs = [next(gen) for _ in range(10)]
print(fibs)  # [0, 1, 1, 2, 3, 5, 8, 13, 21, 34]

# Or use itertools.islice for cleaner syntax
from itertools import islice
fibs10 = list(islice(fibonacci(), 10))
print(fibs10)  # [0, 1, 1, 2, 3, 5, 8, 13, 21, 34]
```

### yield from

`yield from` delegates to another iterable, flattening one level:

```python
def flatten(nested):
    """Flatten a nested list of arbitrary depth."""
    for item in nested:
        if isinstance(item, list):
            yield from flatten(item)  # delegate to recursive call
        else:
            yield item

data = [1, [2, 3], [4, [5, 6]], 7]
print(list(flatten(data)))  # [1, 2, 3, 4, 5, 6, 7]
```

---

## 4. Error Handling

Errors are expected in production code. Handle them gracefully — never let your API crash with a raw traceback.

### try / except / else / finally

```python
def parse_int(value: str) -> int | None:
    try:
        result = int(value)     # might raise ValueError
    except ValueError:
        print(f"Cannot parse '{value}' as int")
        return None
    else:
        # Runs ONLY if no exception was raised
        print(f"Successfully parsed: {result}")
        return result
    finally:
        # ALWAYS runs — with or without exception
        print("Parsing attempt completed")

parse_int("42")
# Successfully parsed: 42
# Parsing attempt completed

parse_int("hello")
# Cannot parse 'hello' as int
# Parsing attempt completed
```

### Catching Specific Exceptions

Always catch the most specific exception you can:

```python
import json

def load_config(filepath: str) -> dict:
    try:
        with open(filepath, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Config file not found: {filepath}")
        return {}
    except json.JSONDecodeError as e:
        print(f"Invalid JSON in {filepath}: {e}")
        return {}
    except PermissionError:
        print(f"No permission to read: {filepath}")
        return {}
    except Exception as e:
        # Catch-all — log and re-raise, don't silently swallow
        print(f"Unexpected error loading config: {type(e).__name__}: {e}")
        raise

# Catching multiple exceptions in one except clause
def safe_divide(a: float, b: float) -> float | None:
    try:
        return a / b
    except (TypeError, ZeroDivisionError) as e:
        print(f"Division failed: {e}")
        return None
```

### Raising Exceptions

```python
def set_age(age: int) -> None:
    if not isinstance(age, int):
        raise TypeError(f"age must be an int, got {type(age).__name__}")
    if age < 0:
        raise ValueError(f"age cannot be negative: {age}")
    if age > 150:
        raise ValueError(f"age {age} is unrealistically large")
    print(f"Age set to {age}")

set_age(25)        # Age set to 25
set_age(-5)        # ValueError: age cannot be negative: -5
```

### Custom Exception Classes

Define your own exceptions for domain-specific errors:

```python
class AppError(Exception):
    """Base class for all application errors."""
    pass

class NotFoundError(AppError):
    """Resource not found."""
    def __init__(self, resource: str, resource_id: int | str):
        self.resource = resource
        self.resource_id = resource_id
        super().__init__(f"{resource} with id={resource_id!r} not found")

class ValidationError(AppError):
    """Input validation failed."""
    def __init__(self, field: str, message: str):
        self.field = field
        self.message = message
        super().__init__(f"Validation failed for '{field}': {message}")

class AuthorizationError(AppError):
    """User lacks required permission."""
    pass

# Using custom exceptions
def get_user(user_id: int) -> dict:
    users = {1: {"name": "Alice"}, 2: {"name": "Bob"}}
    if user_id not in users:
        raise NotFoundError("User", user_id)
    return users[user_id]

try:
    user = get_user(999)
except NotFoundError as e:
    print(f"Error: {e}")             # Error: User with id=999 not found
    print(f"Resource: {e.resource}") # Resource: User
```

### Exception Chaining

When you catch one exception and raise another, use `raise X from Y` to preserve context:

```python
class DatabaseError(Exception):
    pass

def fetch_user_from_db(user_id: int) -> dict:
    try:
        # Simulating a database operation
        raise ConnectionError("Cannot connect to database on port 5432")
    except ConnectionError as e:
        # Preserve original exception context
        raise DatabaseError(f"Failed to fetch user {user_id}") from e

try:
    fetch_user_from_db(1)
except DatabaseError as e:
    print(f"Database error: {e}")
    print(f"Caused by: {e.__cause__}")
# Database error: Failed to fetch user 1
# Caused by: Cannot connect to database on port 5432
```

### Context Managers — the `with` Statement

Context managers handle setup and teardown automatically — even if an exception occurs.

```python
# File handling — most common use
with open("data.txt", "w") as f:
    f.write("Hello, World!\n")
# File is automatically closed when leaving the with block, even on error

# Database connections (pattern used with SQLAlchemy)
# with db_session() as session:
#     user = session.get(User, user_id)
# session is committed and closed automatically
```

### Custom Context Manager with `__enter__` and `__exit__`

```python
import time

class Timer:
    """Context manager to measure execution time."""

    def __enter__(self):
        self.start = time.perf_counter()
        return self   # value bound to `as` variable

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.elapsed = time.perf_counter() - self.start
        print(f"Elapsed: {self.elapsed:.4f}s")
        return False   # False = don't suppress exceptions

with Timer() as t:
    total = sum(range(10_000_000))

print(f"Sum: {total}")
print(f"Time from object: {t.elapsed:.4f}s")
```

### contextlib.contextmanager

A simpler way to write context managers using a generator:

```python
from contextlib import contextmanager
import time

@contextmanager
def timed(name: str):
    """Context manager that prints how long a block takes."""
    start = time.perf_counter()
    try:
        yield   # code inside the `with` block runs here
    finally:
        elapsed = time.perf_counter() - start
        print(f"[{name}] {elapsed:.4f}s")

with timed("database query"):
    # Simulate a slow operation
    import time; time.sleep(0.1)
# [database query] 0.1003s

@contextmanager
def managed_connection(host: str):
    """Simulate opening/closing a connection."""
    print(f"Opening connection to {host}")
    conn = {"host": host, "connected": True}
    try:
        yield conn
    except Exception:
        print("Rolling back transaction")
        raise
    finally:
        conn["connected"] = False
        print(f"Closing connection to {host}")

with managed_connection("db.example.com") as conn:
    print(f"Using connection: {conn}")
# Opening connection to db.example.com
# Using connection: {'host': 'db.example.com', 'connected': True}
# Closing connection to db.example.com
```

---

## 5. File I/O

### Reading and Writing Text Files

```python
# Writing
with open("notes.txt", "w", encoding="utf-8") as f:
    f.write("Line one\n")
    f.write("Line two\n")
    f.writelines(["Line three\n", "Line four\n"])

# Reading — entire file
with open("notes.txt", "r", encoding="utf-8") as f:
    content = f.read()          # entire file as one string
    print(repr(content))

# Reading — line by line (memory efficient)
with open("notes.txt", "r", encoding="utf-8") as f:
    for line in f:
        print(line.rstrip())     # strip trailing newline

# Reading — all lines as a list
with open("notes.txt", "r", encoding="utf-8") as f:
    lines = f.readlines()       # ['Line one\n', 'Line two\n', ...]

# Appending
with open("notes.txt", "a", encoding="utf-8") as f:
    f.write("Line five\n")
```

### JSON Files

JSON is the primary data format for APIs:

```python
import json

data = {
    "users": [
        {"id": 1, "name": "Alice", "active": True},
        {"id": 2, "name": "Bob",   "active": False},
    ],
    "total": 2,
}

# Write JSON to file
with open("users.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)

# Read JSON from file
with open("users.json", "r", encoding="utf-8") as f:
    loaded = json.load(f)

print(loaded["total"])        # 2
print(loaded["users"][0])     # {'id': 1, 'name': 'Alice', 'active': True}

# JSON to/from string
json_str = json.dumps(data, indent=2)     # dict → string
parsed = json.loads(json_str)             # string → dict

# Handle non-serializable types
from datetime import datetime

def default_serializer(obj):
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")

record = {"name": "Alice", "created_at": datetime.now()}
print(json.dumps(record, default=default_serializer))
```

### CSV Files

```python
import csv

# Writing CSV
rows = [
    ["name", "age", "city"],
    ["Alice", "30", "New York"],
    ["Bob",   "25", "London"],
    ["Carol", "35", "Tokyo"],
]

with open("people.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerows(rows)

# Reading CSV
with open("people.csv", "r", newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)   # reads header row automatically
    for row in reader:
        print(f"{row['name']} is {row['age']} from {row['city']}")
# Alice is 30 from New York
# Bob is 25 from London
# Carol is 35 from Tokyo
```

### Pathlib — Modern File Path Handling

`pathlib.Path` is the modern way to work with file paths. Prefer it over `os.path`.

```python
from pathlib import Path

# Create path objects
base = Path("C:/Users/NValluri/All/projectbrain/intern")
docs = base / "docs"                 # / operator joins paths
config_file = base / "config.json"

# Path properties
print(config_file.name)       # config.json
print(config_file.stem)       # config
print(config_file.suffix)     # .json
print(config_file.parent)     # C:/Users/NValluri/All/projectbrain/intern

# Check existence
print(config_file.exists())   # True or False
print(docs.is_dir())          # True or False
print(config_file.is_file())  # True or False

# Create directories
new_dir = base / "output" / "reports"
new_dir.mkdir(parents=True, exist_ok=True)

# List files
for py_file in base.rglob("*.py"):    # recursive glob
    print(py_file)

for md_file in base.glob("docs/**/*.md"):  # only in docs/
    print(md_file)

# Read/write with Path
config_file = Path("settings.json")
config_file.write_text('{"debug": true}', encoding="utf-8")
content = config_file.read_text(encoding="utf-8")
```

---

## 6. Comprehensions (Advanced)

### List Comprehensions with Conditions

```python
numbers = range(1, 21)

# Basic filter
evens = [n for n in numbers if n % 2 == 0]
print(evens)  # [2, 4, 6, 8, 10, 12, 14, 16, 18, 20]

# Conditional expression (ternary) in the output
labels = ["even" if n % 2 == 0 else "odd" for n in range(1, 6)]
print(labels)  # ['odd', 'even', 'odd', 'even', 'odd']

# Multiple conditions
fizzbuzz = [
    "FizzBuzz" if n % 15 == 0
    else "Fizz" if n % 3 == 0
    else "Buzz" if n % 5 == 0
    else str(n)
    for n in range(1, 16)
]
print(fizzbuzz)  # ['1', '2', 'Fizz', '4', 'Buzz', 'Fizz', '7', ...]
```

### Dict Comprehensions

```python
# Map usernames to their lengths
usernames = ["alice", "bob_jones", "carol", "dave123"]
lengths = {u: len(u) for u in usernames}
print(lengths)
# {'alice': 5, 'bob_jones': 9, 'carol': 5, 'dave123': 7}

# Filter — only long usernames
long_names = {u: len(u) for u in usernames if len(u) > 6}
print(long_names)  # {'bob_jones': 9, 'dave123': 7}

# Transform keys and values
inventory = {"apple": 5, "banana": 0, "cherry": 12, "date": 0}
in_stock = {item: qty for item, qty in inventory.items() if qty > 0}
print(in_stock)  # {'apple': 5, 'cherry': 12}
```

### Set Comprehensions

```python
words = ["hello", "world", "Hello", "Python", "WORLD", "python"]

# Unique words, lowercase
unique_lower = {word.lower() for word in words}
print(unique_lower)  # {'hello', 'world', 'python'}

# Unique first letters
first_letters = {word[0].upper() for word in words}
print(first_letters)  # {'H', 'W', 'P'}
```

### Nested Comprehensions

Use with caution — they can become hard to read quickly.

```python
# Flatten a 2D matrix
matrix = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
flat = [n for row in matrix for n in row]
print(flat)  # [1, 2, 3, 4, 5, 6, 7, 8, 9]

# Equivalent to:
# flat = []
# for row in matrix:
#     for n in row:
#         flat.append(n)

# Transpose a matrix
transposed = [[row[i] for row in matrix] for i in range(3)]
print(transposed)
# [[1, 4, 7], [2, 5, 8], [3, 6, 9]]

# All combinations (Cartesian product)
colors = ["red", "blue"]
sizes = ["S", "M", "L"]
variants = [(color, size) for color in colors for size in sizes]
print(variants)
# [('red', 'S'), ('red', 'M'), ('red', 'L'), ('blue', 'S'), ...]
```

### When to Avoid Comprehensions

```python
# Too complex — use a regular loop instead
# BAD — hard to read
result = [
    f"{user['name']}:{perm}"
    for user in users
    for perm in user.get("permissions", [])
    if perm != "read" and user.get("active") and len(user["name"]) > 3
]

# GOOD — explicit loop is clearer
result = []
for user in users:
    if not user.get("active") or len(user["name"]) <= 3:
        continue
    for perm in user.get("permissions", []):
        if perm != "read":
            result.append(f"{user['name']}:{perm}")
```

---

## 7. Common Mistakes

### Mistake 1: Forgetting functools.wraps in Decorators

```python
# BAD — loses function identity
def my_decorator(func):
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper

# GOOD
import functools

def my_decorator(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper
```

### Mistake 2: Exhausted Generators

```python
gen = (x for x in range(5))
print(list(gen))  # [0, 1, 2, 3, 4]
print(list(gen))  # []  ← EMPTY! Generator is exhausted

# If you need to iterate multiple times, use a list
data = list(range(5))
```

### Mistake 3: Swallowing Exceptions

```python
# BAD — hides real errors
try:
    risky_operation()
except Exception:
    pass   # Silent failure — you'll never know why things break

# GOOD — at minimum, log the error
import logging
logger = logging.getLogger(__name__)

try:
    risky_operation()
except Exception as e:
    logger.exception(f"risky_operation failed: {e}")
    raise   # re-raise so the caller knows
```

### Mistake 4: Not Using Pathlib

```python
import os

# BAD — fragile, OS-specific
path = dir + "/" + filename + ".json"

# GOOD — cross-platform, expressive
from pathlib import Path
path = Path(dir) / filename.replace(".json", "") / ".json"
# even better:
path = Path(dir) / f"{stem}.json"
```

### Mistake 5: Lambda for Complex Logic

```python
# BAD — unreadable
process = lambda x: x["data"]["value"] * 2 if x.get("active") and x["data"].get("value") else 0

# GOOD — named function
def process(x: dict) -> float:
    if not x.get("active"):
        return 0
    value = x["data"].get("value")
    return value * 2 if value is not None else 0
```

---

## 8. Quiz

1. What is the difference between a function that `return`s a value and one that `yield`s a value?

2. Why do we use `@functools.wraps` inside a decorator?

3. What happens when you iterate over an exhausted generator a second time?

4. Write a decorator `@validate_positive` that raises `ValueError` if the first argument to the decorated function is negative.

5. What is the output?
   ```python
   def gen():
       yield 1
       yield 2
       yield 3

   g = gen()
   print(next(g))
   print(list(g))
   ```

6. What is the difference between `try/except/else` and `try/except/finally`? When does `else` run?

7. Write a context manager `@contextmanager` that temporarily changes the working directory.

8. Convert this to a generator expression and explain the memory benefit:
   ```python
   total = sum([x ** 2 for x in range(1_000_000)])
   ```

9. When should you use `raise X from Y` vs just `raise X`?

10. What does `csv.DictReader` do differently than `csv.reader`?

11. Write a set comprehension that finds all unique vowels in a given sentence.

12. What is the difference between `Path.glob()` and `Path.rglob()`?

13. Write a decorator `@memoize` that caches the results of a function call by its arguments (hint: use a dict).

14. What exception does `next()` raise when a generator is exhausted?

15. Describe three use cases where a generator is more appropriate than a list.
