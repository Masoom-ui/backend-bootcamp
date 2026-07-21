"""
================================================================================
intermediate.py — Python Power Features Reference
================================================================================
Covers all Intermediate-level topics from docs/phase-02-python/02-intermediate.md

Run with:
    python code-refs/phase-02-python/intermediate.py

All print() calls show expected output in comments on the same line.
================================================================================
"""

import csv
import functools
import json
import logging
import time
from contextlib import contextmanager
from pathlib import Path


# ==============================================================================
# SECTION 1: DECORATORS
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 1: DECORATORS")
print("=" * 60)

# --- Functions as objects ---
def greet(name: str) -> str:
    return f"Hello, {name}!"

say_hello = greet                       # assign to variable
print(say_hello("Alice"))               # Hello, Alice!

def call_with_alice(func):
    return func("Alice")

print(call_with_alice(greet))           # Hello, Alice!

# --- Closure / factory function ---
def make_multiplier(factor: int):
    def multiply(x: int) -> int:
        return x * factor
    return multiply

double = make_multiplier(2)
triple = make_multiplier(3)
print(double(5))    # 10
print(triple(5))    # 15

# --- Logging decorator ---
logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def log_calls(func):
    """Log entry, exit, and exceptions for a function."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        print(f"[LOG] Entering {func.__name__}(args={args}, kwargs={kwargs})")
        try:
            result = func(*args, **kwargs)
            print(f"[LOG] {func.__name__} returned {result!r}")
            return result
        except Exception as e:
            print(f"[LOG] {func.__name__} raised {type(e).__name__}: {e}")
            raise
    return wrapper


@log_calls
def divide(a: float, b: float) -> float:
    return a / b


divide(10, 2)
# [LOG] Entering divide(args=(10, 2), kwargs={})
# [LOG] divide returned 5.0

try:
    divide(5, 0)
except ZeroDivisionError:
    pass
# [LOG] Entering divide(args=(5, 0), kwargs={})
# [LOG] divide raised ZeroDivisionError: division by zero

# --- Timing decorator ---
def timer(func):
    """Measure how long a function takes to run."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - start
        print(f"[TIMER] {func.__name__} took {elapsed:.4f}s")
        return result
    return wrapper


@timer
def slow_sum(n: int) -> int:
    return sum(range(n))


result = slow_sum(5_000_000)
print(f"Sum: {result}")

# --- Decorator with arguments ---
def retry(max_attempts: int = 3, exceptions: tuple = (Exception,)):
    """Retry a function up to max_attempts times on failure."""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exc = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exc = e
                    print(f"[RETRY] Attempt {attempt}/{max_attempts} failed: {e}")
            raise last_exc
        return wrapper
    return decorator


_fail_count = 0


@retry(max_attempts=3, exceptions=(ValueError,))
def flaky_function():
    global _fail_count
    _fail_count += 1
    if _fail_count < 3:
        raise ValueError(f"Not ready yet (attempt {_fail_count})")
    return "success"


print(flaky_function())   # success after 2 failures

# --- Stacked decorators ---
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
def format_name(name: str) -> str:
    return name


print(format_name("Alice"))   # <b><i>Alice</i></b>

# --- Class-based decorator ---
class CallCounter:
    """Track how many times a function is called."""

    def __init__(self, func):
        functools.update_wrapper(self, func)
        self.func = func
        self.count = 0

    def __call__(self, *args, **kwargs):
        self.count += 1
        print(f"[COUNTER] {self.func.__name__} called {self.count} time(s)")
        return self.func(*args, **kwargs)


@CallCounter
def add(a: int, b: int) -> int:
    return a + b


add(1, 2)   # [COUNTER] add called 1 time(s)
add(3, 4)   # [COUNTER] add called 2 time(s)
add(5, 6)   # [COUNTER] add called 3 time(s)
print(f"Total calls: {add.count}")   # Total calls: 3

# --- Memoize decorator ---
def memoize(func):
    """Cache function results by arguments."""
    cache: dict = {}

    @functools.wraps(func)
    def wrapper(*args):
        if args not in cache:
            cache[args] = func(*args)
        return cache[args]

    wrapper.cache = cache   # expose cache for inspection
    return wrapper


@memoize
def fibonacci(n: int) -> int:
    """Recursive Fibonacci — would be slow without memoization."""
    if n <= 1:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)


print([fibonacci(i) for i in range(10)])
# [0, 1, 1, 2, 3, 5, 8, 13, 21, 34]
print(f"Cache size: {len(fibonacci.cache)}")


# ==============================================================================
# SECTION 2: LAMBDA FUNCTIONS
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 2: LAMBDA FUNCTIONS")
print("=" * 60)

# Basic lambda
square = lambda x: x ** 2
print(square(5))    # 25

add_lambda = lambda a, b: a + b
print(add_lambda(3, 4))   # 7

# sorted() with key
users = [
    {"name": "Charlie", "age": 35},
    {"name": "Alice",   "age": 28},
    {"name": "Bob",     "age": 32},
]

by_age = sorted(users, key=lambda u: u["age"])
by_name = sorted(users, key=lambda u: u["name"])

print([u["name"] for u in by_age])    # ['Alice', 'Bob', 'Charlie']
print([u["name"] for u in by_name])   # ['Alice', 'Bob', 'Charlie']

# map() and filter()
prices = [10.0, 24.99, 5.50, 100.0]
discounted = list(map(lambda p: round(p * 0.9, 2), prices))
print(discounted)   # [9.0, 22.49, 4.95, 90.0]

active_users = [
    {"name": "Alice", "active": True},
    {"name": "Bob",   "active": False},
    {"name": "Carol", "active": True},
]
active_only = list(filter(lambda u: u["active"], active_users))
print([u["name"] for u in active_only])   # ['Alice', 'Carol']

# Sort by multiple keys
mixed = [
    {"name": "Bob",   "age": 30},
    {"name": "Alice", "age": 30},
    {"name": "Carol", "age": 25},
]
sorted_mixed = sorted(mixed, key=lambda u: (u["age"], u["name"]))
print([u["name"] for u in sorted_mixed])   # ['Carol', 'Alice', 'Bob']


# ==============================================================================
# SECTION 3: GENERATORS & ITERATORS
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 3: GENERATORS & ITERATORS")
print("=" * 60)

# --- Manual iterator ---
my_list = [1, 2, 3]
my_iter = iter(my_list)
print(next(my_iter))   # 1
print(next(my_iter))   # 2
print(next(my_iter))   # 3

# --- Generator function ---
def count_up(start: int, end: int):
    """Generate integers from start to end inclusive."""
    current = start
    while current <= end:
        yield current
        current += 1


print(list(count_up(1, 5)))   # [1, 2, 3, 4, 5]

gen = count_up(1, 5)
print(next(gen))   # 1
print(next(gen))   # 2

# --- Fibonacci generator ---
def fibonacci_gen():
    """Generate Fibonacci numbers indefinitely."""
    a, b = 0, 1
    while True:
        yield a
        a, b = b, a + b


from itertools import islice
fibs = list(islice(fibonacci_gen(), 10))
print(fibs)   # [0, 1, 1, 2, 3, 5, 8, 13, 21, 34]

# --- Memory efficiency ---
import sys

big_list = [x ** 2 for x in range(100_000)]
big_gen = (x ** 2 for x in range(100_000))

print(f"List size: {sys.getsizeof(big_list):,} bytes")
print(f"Generator size: {sys.getsizeof(big_gen)} bytes")

# Both produce the same sum
print(sum(big_list) == sum(big_gen))   # True — wait, big_gen is now exhausted
big_gen2 = (x ** 2 for x in range(100_000))
print(sum(big_list) == sum(big_gen2))   # True

# --- Generator expressions in sum() ---
total = sum(x ** 2 for x in range(10))   # no extra [] needed inside sum
print(f"Sum of squares 0-9: {total}")   # 285

# --- yield from ---
def flatten(nested):
    """Flatten a nested list."""
    for item in nested:
        if isinstance(item, list):
            yield from flatten(item)
        else:
            yield item


data = [1, [2, 3], [4, [5, 6]], 7]
print(list(flatten(data)))   # [1, 2, 3, 4, 5, 6, 7]

# --- File reading generator (write a temp file to demo) ---
temp_file = Path("_temp_log.txt")
temp_file.write_text(
    "2024-01-01 INFO  User login\n"
    "2024-01-01 ERROR Database timeout\n"
    "2024-01-01 INFO  Page load\n"
    "2024-01-01 ERROR Connection refused\n"
    "2024-01-01 WARN  High memory usage\n",
    encoding="utf-8",
)


def read_log(filepath: Path):
    """Yield lines from a log file one at a time."""
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            yield line.rstrip("\n")


error_count = sum(1 for line in read_log(temp_file) if "ERROR" in line)
print(f"Error lines: {error_count}")   # Error lines: 2

temp_file.unlink()   # cleanup


# ==============================================================================
# SECTION 4: ERROR HANDLING
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 4: ERROR HANDLING")
print("=" * 60)

# --- try / except / else / finally ---
def parse_int(value: str) -> int | None:
    try:
        result = int(value)
    except ValueError:
        print(f"Cannot parse '{value}' as int")
        return None
    else:
        print(f"Successfully parsed: {result}")
        return result
    finally:
        print("Parsing attempt completed")


parse_int("42")
print()
parse_int("hello")

# --- Catching multiple exceptions ---
def safe_divide(a: float, b: float) -> float | None:
    try:
        return a / b
    except (TypeError, ZeroDivisionError) as e:
        print(f"Division failed: {e}")
        return None


print(safe_divide(10, 2))    # 5.0
print(safe_divide(10, 0))    # Division failed: division by zero; None

# --- Custom exception hierarchy ---
class AppError(Exception):
    """Base class for all application errors."""
    pass


class NotFoundError(AppError):
    def __init__(self, resource: str, resource_id: int | str):
        self.resource = resource
        self.resource_id = resource_id
        super().__init__(f"{resource} with id={resource_id!r} not found")


class ValidationError(AppError):
    def __init__(self, field: str, message: str):
        self.field = field
        self.message = message
        super().__init__(f"Validation failed for '{field}': {message}")


def get_user(user_id: int) -> dict:
    users = {1: {"name": "Alice"}, 2: {"name": "Bob"}}
    if user_id not in users:
        raise NotFoundError("User", user_id)
    return users[user_id]


try:
    user = get_user(999)
except NotFoundError as e:
    print(f"Error: {e}")              # Error: User with id=999 not found
    print(f"Resource: {e.resource}")  # Resource: User

# --- Exception chaining ---
class DatabaseError(Exception):
    pass


def fetch_from_db(user_id: int) -> dict:
    try:
        raise ConnectionError("Cannot connect to port 5432")
    except ConnectionError as e:
        raise DatabaseError(f"Failed to fetch user {user_id}") from e


try:
    fetch_from_db(1)
except DatabaseError as e:
    print(f"DB error: {e}")
    print(f"Caused by: {e.__cause__}")

# --- Custom context manager via class ---
class Timer:
    """Context manager to time a block of code."""

    def __enter__(self):
        self.start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.elapsed = time.perf_counter() - self.start
        print(f"[TIMER] Elapsed: {self.elapsed:.4f}s")
        return False   # do not suppress exceptions


with Timer() as t:
    total = sum(range(1_000_000))

print(f"Sum: {total}, Time: {t.elapsed:.4f}s")

# --- contextmanager decorator ---
@contextmanager
def timed_block(name: str):
    """Print how long a with-block takes."""
    start = time.perf_counter()
    try:
        yield
    finally:
        elapsed = time.perf_counter() - start
        print(f"[{name}] {elapsed:.4f}s")


with timed_block("list comprehension"):
    data = [x ** 2 for x in range(500_000)]


@contextmanager
def managed_connection(host: str):
    """Simulate opening/closing a DB connection."""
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
    print(f"  Connected: {conn['connected']}")
# Opening connection to db.example.com
#   Connected: True
# Closing connection to db.example.com


# ==============================================================================
# SECTION 5: FILE I/O
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 5: FILE I/O")
print("=" * 60)

# --- Text files ---
notes_path = Path("_temp_notes.txt")

with open(notes_path, "w", encoding="utf-8") as f:
    f.write("Line one\n")
    f.write("Line two\n")
    f.writelines(["Line three\n", "Line four\n"])

with open(notes_path, "r", encoding="utf-8") as f:
    for line in f:
        print(line.rstrip())
# Line one
# Line two
# Line three
# Line four

notes_path.unlink()

# --- JSON ---
data = {
    "users": [
        {"id": 1, "name": "Alice", "active": True},
        {"id": 2, "name": "Bob",   "active": False},
    ],
    "total": 2,
}

json_path = Path("_temp_users.json")

with open(json_path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)

with open(json_path, "r", encoding="utf-8") as f:
    loaded = json.load(f)

print(loaded["total"])           # 2
print(loaded["users"][0]["name"])  # Alice

json_path.unlink()

# --- CSV ---
csv_path = Path("_temp_people.csv")

rows = [
    ["name", "age", "city"],
    ["Alice", "30", "New York"],
    ["Bob",   "25", "London"],
    ["Carol", "35", "Tokyo"],
]

with open(csv_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerows(rows)

with open(csv_path, "r", newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        print(f"{row['name']} is {row['age']} from {row['city']}")
# Alice is 30 from New York
# Bob is 25 from London
# Carol is 35 from Tokyo

csv_path.unlink()

# --- Pathlib ---
base = Path(".")

print(f"cwd: {base.resolve()}")
print(f"Files: {[f.name for f in base.glob('*.py')]}")

config = Path("_temp_config.json")
config.write_text('{"debug": true}', encoding="utf-8")
content = config.read_text(encoding="utf-8")
print(f"Config: {content}")
config.unlink()


# ==============================================================================
# SECTION 6: COMPREHENSIONS (ADVANCED)
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 6: COMPREHENSIONS (ADVANCED)")
print("=" * 60)

# --- List comprehensions with conditions ---
numbers = range(1, 21)

evens = [n for n in numbers if n % 2 == 0]
print(evens)   # [2, 4, 6, 8, 10, 12, 14, 16, 18, 20]

labels = ["even" if n % 2 == 0 else "odd" for n in range(1, 6)]
print(labels)   # ['odd', 'even', 'odd', 'even', 'odd']

fizzbuzz = [
    "FizzBuzz" if n % 15 == 0
    else "Fizz" if n % 3 == 0
    else "Buzz" if n % 5 == 0
    else str(n)
    for n in range(1, 16)
]
print(fizzbuzz)
# ['1', '2', 'Fizz', '4', 'Buzz', 'Fizz', '7', '8', 'Fizz', 'Buzz', '11', 'Fizz', '13', '14', 'FizzBuzz']

# --- Dict comprehensions ---
usernames = ["alice", "bob_jones", "carol", "dave123"]
lengths = {u: len(u) for u in usernames}
print(lengths)   # {'alice': 5, 'bob_jones': 9, 'carol': 5, 'dave123': 7}

inventory = {"apple": 5, "banana": 0, "cherry": 12, "date": 0}
in_stock = {item: qty for item, qty in inventory.items() if qty > 0}
print(in_stock)   # {'apple': 5, 'cherry': 12}

# --- Set comprehensions ---
words = ["hello", "world", "Hello", "Python", "WORLD"]
unique_lower = {word.lower() for word in words}
print(unique_lower)   # {'hello', 'world', 'python'}

# --- Nested comprehensions ---
matrix = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]

flat = [n for row in matrix for n in row]
print(flat)   # [1, 2, 3, 4, 5, 6, 7, 8, 9]

transposed = [[row[i] for row in matrix] for i in range(3)]
print(transposed)   # [[1, 4, 7], [2, 5, 8], [3, 6, 9]]

colors = ["red", "blue"]
sizes = ["S", "M", "L"]
variants = [(c, s) for c in colors for s in sizes]
print(variants)
# [('red', 'S'), ('red', 'M'), ('red', 'L'), ('blue', 'S'), ('blue', 'M'), ('blue', 'L')]


# ==============================================================================
# SECTION 7: COMBINED EXAMPLE — API MIDDLEWARE SIMULATION
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 7: COMBINED EXAMPLE — MIDDLEWARE STACK")
print("=" * 60)

# Simulate a middleware stack using decorators and context managers

call_log: list[dict] = []


def log_request(func):
    """Log every API call with timing."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        status = "success"
        result = None
        try:
            result = func(*args, **kwargs)
            return result
        except Exception as e:
            status = f"error:{type(e).__name__}"
            raise
        finally:
            elapsed = time.perf_counter() - start
            call_log.append({
                "endpoint": func.__name__,
                "args": args,
                "status": status,
                "duration_ms": round(elapsed * 1000, 2),
            })
    return wrapper


def require_auth(func):
    """Reject calls with no token."""
    @functools.wraps(func)
    def wrapper(*args, token: str | None = None, **kwargs):
        if not token:
            raise PermissionError("Authentication required")
        return func(*args, **kwargs)
    return wrapper


@log_request
@require_auth
def get_users(page: int = 1, token: str | None = None) -> list:
    time.sleep(0.01)   # simulate DB
    return [{"id": i, "name": f"User {i}"} for i in range(1, 6)]


# Successful call
users_result = get_users(page=1, token="secret-token")
print(f"Got {len(users_result)} users")

# Failed call (no token)
try:
    get_users(page=1)
except PermissionError as e:
    print(f"Auth error: {e}")

# Print call log
print("\nCall log:")
for entry in call_log:
    print(f"  {entry}")
