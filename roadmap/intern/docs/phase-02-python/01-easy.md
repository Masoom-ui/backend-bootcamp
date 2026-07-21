# 🟢 Easy — Python Basics

This is where Python begins. Every concept here will appear in the FastAPI codebase you will write. Take your time, run every example, and make sure you can explain each concept before moving on.

---

## Table of Contents

1. [Variables & Data Types](#1-variables--data-types)
2. [Strings In Depth](#2-strings-in-depth)
3. [Control Flow](#3-control-flow)
4. [Functions](#4-functions)
5. [Lists](#5-lists)
6. [Tuples](#6-tuples)
7. [Dictionaries](#7-dictionaries)
8. [Sets](#8-sets)
9. [Common Mistakes](#9-common-mistakes)
10. [Quiz](#10-quiz)

---

## 1. Variables & Data Types

Python is **dynamically typed** — you do not declare a type when creating a variable. Python figures it out at runtime.

### The Core Types

```python
# Integer — whole numbers, no decimal point
age = 25
negative = -10
big_number = 1_000_000  # underscores are allowed for readability

# Float — decimal numbers
price = 19.99
pi = 3.14159
scientific = 1.5e10  # 1.5 × 10^10

# String — text, enclosed in single or double quotes
name = "Alice"
greeting = 'Hello, world'
multiline = """This is
a multiline
string"""

# Boolean — True or False (capital first letter!)
is_active = True
is_deleted = False

# None — the absence of a value (not 0, not "", not False — it is nothing)
result = None
user = None

# Checking types
print(type(age))         # <class 'int'>
print(type(price))       # <class 'float'>
print(type(name))        # <class 'str'>
print(type(is_active))   # <class 'bool'>
print(type(result))      # <class 'NoneType'>
```

### Why None Matters

`None` is used extensively in FastAPI:

```python
# Optional function parameter — user might or might not provide a search term
def search_users(query: str | None = None):
    if query is None:
        return get_all_users()
    return filter_users(query)
```

You will see `None` everywhere. It means "this value was not provided" or "this result was not found."

### The `type()` Function

```python
x = 42
print(type(x))           # <class 'int'>
print(type(x) == int)    # True
print(isinstance(x, int))  # True  ← preferred way to check type
print(isinstance(x, (int, float)))  # True — checks against multiple types
```

Prefer `isinstance()` over `type() ==` because it handles inheritance correctly.

### Type Conversion

Python does **not** automatically convert between types (unlike JavaScript). You must do it explicitly.

```python
# String to int
num_str = "42"
num = int(num_str)       # 42
print(type(num))         # <class 'int'>

# Int to string
n = 100
s = str(n)               # "100"
print(type(s))           # <class 'str'>

# String to float
price_str = "3.99"
price = float(price_str) # 3.99

# Float to int — truncates, does NOT round
f = 9.99
i = int(f)               # 9  (not 10!)

# Int/Float to bool
print(bool(0))           # False
print(bool(1))           # True
print(bool(-5))          # True  (any non-zero number is True)

# String to bool
print(bool(""))          # False  (empty string is False)
print(bool("hello"))     # True   (non-empty string is True)
print(bool(None))        # False
```

### What Happens When Conversion Fails?

```python
# This raises ValueError — handle it!
try:
    bad = int("hello")
except ValueError as e:
    print(f"Conversion failed: {e}")
    # Conversion failed: invalid literal for int() with base 10: 'hello'
```

In a real API, user input arrives as strings. You must convert and validate. Pydantic does this automatically, but understanding the mechanics matters.

### Example 1: API Request Parsing

```python
# Simulating parsing a query parameter from an HTTP request
# HTTP query params always arrive as strings
page_str = "3"
limit_str = "25"

page = int(page_str)   # 3
limit = int(limit_str) # 25
offset = (page - 1) * limit  # 50

print(f"Fetching records {offset} to {offset + limit}")
# Fetching records 50 to 75
```

### Example 2: Working With None

```python
def get_user_display_name(first: str, last: str | None) -> str:
    if last is None:
        return first
    return f"{first} {last}"

print(get_user_display_name("Alice", "Smith"))  # Alice Smith
print(get_user_display_name("Bob", None))       # Bob
```

### Example 3: Boolean Logic in Conditions

```python
is_authenticated = True
is_admin = False
is_banned = False

# User can access if: authenticated AND (admin OR not banned)
can_access = is_authenticated and (is_admin or not is_banned)
print(can_access)  # True
```

---

## 2. Strings In Depth

Strings are immutable sequences of characters. You will format strings constantly — for log messages, API responses, error messages.

### f-Strings (Preferred Method)

f-strings (formatted string literals) are the modern, preferred way to embed values in strings. Use these.

```python
name = "Alice"
age = 30
score = 98.5

# Basic embedding
print(f"Name: {name}, Age: {age}")   # Name: Alice, Age: 30

# Expressions inside braces
print(f"In 10 years: {age + 10}")    # In 10 years: 40

# Formatting numbers
print(f"Score: {score:.1f}%")        # Score: 98.5%
print(f"Score: {score:.0f}%")        # Score: 99%  (rounds)
print(f"Price: ${19.99:.2f}")        # Price: $19.99
print(f"Large: {1_000_000:,}")       # Large: 1,000,000

# Width and alignment
print(f"{'left':<10}|")              # left      |
print(f"{'right':>10}|")             #      right|
print(f"{'center':^10}|")           #   center  |

# Calling methods inside braces
user = "  alice  "
print(f"User: {user.strip().title()}")   # User: Alice

# Conditional expression inside f-string
is_admin = True
print(f"Role: {'admin' if is_admin else 'user'}")   # Role: admin
```

### .format() Method (Older Style)

You will see this in older codebases. Know it, but prefer f-strings for new code.

```python
name = "Bob"
age = 25

# Positional
msg = "Hello, {}! You are {} years old.".format(name, age)
print(msg)  # Hello, Bob! You are 25 years old.

# Named
msg = "Hello, {name}! You are {age} years old.".format(name=name, age=age)
print(msg)  # Hello, Bob! You are 25 years old.
```

### % Formatting (Legacy — Do Not Use for New Code)

```python
name = "Carol"
age = 35
msg = "Hello, %s! You are %d years old." % (name, age)
print(msg)  # Hello, Carol! You are 35 years old.
```

### String Methods

These are called on a string with dot notation. Strings are **immutable** — methods return new strings, they do not modify in place.

```python
s = "  Hello, World!  "

# Case
print(s.upper())          # "  HELLO, WORLD!  "
print(s.lower())          # "  hello, world!  "
print(s.title())          # "  Hello, World!  "
print(s.swapcase())       # "  hELLO, wORLD!  "

# Whitespace
print(s.strip())          # "Hello, World!"   removes both ends
print(s.lstrip())         # "Hello, World!  " removes left only
print(s.rstrip())         # "  Hello, World!" removes right only

# Search
print(s.find("World"))    # 9  (index of first match, -1 if not found)
print(s.count("l"))       # 3
print(s.startswith("  Hello"))  # True
print(s.endswith("!  "))        # True
print("World" in s)             # True  (membership test)

# Split and Join
csv_line = "alice,bob,carol,dave"
names = csv_line.split(",")
print(names)              # ['alice', 'bob', 'carol', 'dave']

# Join is the reverse of split
rejoined = " | ".join(names)
print(rejoined)           # alice | bob | carol | dave

# Split with maxsplit
first, *rest = csv_line.split(",", 1)
print(first)  # alice
print(rest)   # ['bob,carol,dave']

# Replace
path = "/home/user/files/data.csv"
print(path.replace("/", "\\"))   # \home\user\files\data.csv

# Check content
print("42".isdigit())     # True
print("abc".isalpha())    # True
print("abc123".isalnum()) # True
print("  ".isspace())     # True
```

### Example 1: Slugifying a Title

```python
def slugify(title: str) -> str:
    """Convert a blog title to a URL-safe slug."""
    return title.lower().strip().replace(" ", "-")

print(slugify("Hello World"))        # hello-world
print(slugify("  FastAPI Tutorial")) # fastapi-tutorial
```

### Example 2: Parsing a Log Line

```python
log_line = "2024-01-15 14:32:01 ERROR  Database connection failed"

parts = log_line.split()
date = parts[0]        # "2024-01-15"
time = parts[1]        # "14:32:01"
level = parts[2]       # "ERROR"
message = " ".join(parts[3:])  # "Database connection failed"

print(f"[{level}] {date} {time}: {message}")
# [ERROR] 2024-01-15 14:32:01: Database connection failed
```

### Example 3: Validating User Input

```python
def validate_username(username: str) -> tuple[bool, str]:
    """Returns (is_valid, error_message)."""
    username = username.strip()
    if not username:
        return False, "Username cannot be empty"
    if not username.isalnum():
        return False, "Username must contain only letters and numbers"
    if len(username) < 3:
        return False, "Username must be at least 3 characters"
    if len(username) > 20:
        return False, "Username must be at most 20 characters"
    return True, ""

print(validate_username("alice123"))  # (True, '')
print(validate_username("a!"))        # (False, 'Username must contain only letters and numbers')
print(validate_username("  "))        # (False, 'Username cannot be empty')
```

---

## 3. Control Flow

Control flow determines the order in which code executes.

### if / elif / else

```python
score = 75

if score >= 90:
    grade = "A"
elif score >= 80:
    grade = "B"
elif score >= 70:
    grade = "C"
elif score >= 60:
    grade = "D"
else:
    grade = "F"

print(f"Score {score} → Grade {grade}")  # Score 75 → Grade C
```

### Comparison Operators

```python
x = 10
y = 20

print(x == y)   # False — equal
print(x != y)   # True  — not equal
print(x < y)    # True  — less than
print(x > y)    # False — greater than
print(x <= 10)  # True  — less than or equal
print(x >= 10)  # True  — greater than or equal

# Identity — is the same object in memory?
a = None
print(a is None)      # True  ← correct way to check for None
print(a is not None)  # False

# WRONG way to check for None — never do this
# if a == None:  ← works but is bad practice
```

### Truthiness

In Python, every value has a boolean interpretation. This is called "truthiness."

```python
# Falsy values — evaluated as False
print(bool(0))       # False
print(bool(0.0))     # False
print(bool(""))      # False
print(bool([]))      # False — empty list
print(bool({}))      # False — empty dict
print(bool(None))    # False
print(bool(set()))   # False — empty set

# Truthy — everything else
print(bool(1))       # True
print(bool(-1))      # True
print(bool("a"))     # True
print(bool([0]))     # True — list with one item (even if item is falsy)
```

This lets you write clean conditionals:

```python
users = []

if users:                        # same as: if len(users) > 0:
    print("Found users")
else:
    print("No users found")      # This runs — empty list is falsy
```

### while Loop

```python
# Basic while
count = 0
while count < 5:
    print(f"count = {count}")
    count += 1
# count = 0
# count = 1
# count = 2
# count = 3
# count = 4

# while with break — stops the loop early
attempts = 0
while True:  # infinite loop
    attempts += 1
    print(f"Attempt {attempts}")
    if attempts >= 3:
        break   # exits the loop
print("Done")

# while with continue — skips rest of loop body, goes to next iteration
i = 0
while i < 10:
    i += 1
    if i % 2 == 0:
        continue   # skip even numbers
    print(i)       # prints: 1, 3, 5, 7, 9
```

### for Loop

```python
# Over a range
for i in range(5):          # 0, 1, 2, 3, 4
    print(i)

for i in range(2, 8):       # 2, 3, 4, 5, 6, 7
    print(i)

for i in range(0, 10, 2):   # 0, 2, 4, 6, 8  (step=2)
    print(i)

for i in range(10, 0, -1):  # 10, 9, 8, ..., 1  (count down)
    print(i)

# Over a list
fruits = ["apple", "banana", "cherry"]
for fruit in fruits:
    print(fruit.upper())
# APPLE
# BANANA
# CHERRY

# With index — use enumerate()
for index, fruit in enumerate(fruits):
    print(f"{index}: {fruit}")
# 0: apple
# 1: banana
# 2: cherry

# Over a string
for char in "hello":
    print(char)   # h, e, l, l, o

# Over a dictionary
user = {"name": "Alice", "age": 30, "city": "NYC"}

for key in user:               # iterates over keys
    print(key)

for key, value in user.items():  # iterates over key-value pairs
    print(f"{key}: {value}")
```

### List Comprehensions (Simple)

List comprehensions are a concise way to build lists. They are used heavily in Python.

```python
# Basic syntax: [expression for item in iterable]
squares = [x ** 2 for x in range(1, 6)]
print(squares)  # [1, 4, 9, 16, 25]

# With condition: [expression for item in iterable if condition]
evens = [x for x in range(10) if x % 2 == 0]
print(evens)  # [0, 2, 4, 6, 8]

# String processing
names = ["alice", "bob", "carol"]
upper_names = [name.upper() for name in names]
print(upper_names)  # ['ALICE', 'BOB', 'CAROL']

# Equivalent for loop (for comparison)
upper_names2 = []
for name in names:
    upper_names2.append(name.upper())
print(upper_names2)  # ['ALICE', 'BOB', 'CAROL']
```

### Example 1: Processing a List of Scores

```python
scores = [85, 42, 91, 67, 55, 88, 73, 30, 95, 61]

passing = [s for s in scores if s >= 60]
failing = [s for s in scores if s < 60]

print(f"Passing ({len(passing)}): {passing}")  # Passing (7): [85, 91, 67, 88, 73, 95, 61]
print(f"Failing ({len(failing)}): {failing}")   # Failing (3): [42, 55, 30]
print(f"Average: {sum(passing) / len(passing):.1f}")  # Average: 80.1
```

### Example 2: FizzBuzz

```python
for n in range(1, 21):
    if n % 15 == 0:
        print("FizzBuzz")
    elif n % 3 == 0:
        print("Fizz")
    elif n % 5 == 0:
        print("Buzz")
    else:
        print(n)
```

### Example 3: Retry Logic

```python
import random

def unreliable_operation() -> bool:
    """Simulates an operation that sometimes fails."""
    return random.random() > 0.6  # 40% chance of failure

MAX_RETRIES = 5
success = False

for attempt in range(1, MAX_RETRIES + 1):
    print(f"Attempt {attempt}...")
    if unreliable_operation():
        success = True
        print(f"Succeeded on attempt {attempt}")
        break
    print("Failed, retrying...")
else:
    # This runs if the loop completed WITHOUT hitting break
    print("All attempts failed")

print(f"Final result: {'success' if success else 'failure'}")
```

---

## 4. Functions

Functions are the primary unit of reusable code. Define them once, call them many times.

### Basic Functions

```python
# def keyword, function name, parentheses, colon
def greet(name: str) -> str:
    """Return a greeting string."""
    return f"Hello, {name}!"

# Calling a function
message = greet("Alice")
print(message)    # Hello, Alice!
print(greet("Bob"))  # Hello, Bob!
```

### Parameters and Return Values

```python
def add(a: int, b: int) -> int:
    return a + b

def subtract(a: int, b: int) -> int:
    return a - b

# Multiple return values (actually returns a tuple)
def min_max(numbers: list) -> tuple:
    return min(numbers), max(numbers)

lo, hi = min_max([5, 2, 8, 1, 9, 3])
print(f"Min: {lo}, Max: {hi}")  # Min: 1, Max: 9
```

### Default Parameters

```python
def create_user(username: str, role: str = "user", is_active: bool = True) -> dict:
    return {
        "username": username,
        "role": role,
        "is_active": is_active,
    }

# Using defaults
u1 = create_user("alice")
print(u1)  # {'username': 'alice', 'role': 'user', 'is_active': True}

# Overriding defaults
u2 = create_user("admin", role="admin")
print(u2)  # {'username': 'admin', 'role': 'admin', 'is_active': True}

u3 = create_user("bob", is_active=False)
print(u3)  # {'username': 'bob', 'role': 'user', 'is_active': False}
```

**Warning:** Never use a mutable default (like `[]` or `{}`):

```python
# BAD — the list is created once and shared between all calls
def bad_append(item, lst=[]):
    lst.append(item)
    return lst

print(bad_append(1))  # [1]
print(bad_append(2))  # [1, 2]  ← WRONG! Should be [2]

# GOOD — use None and create inside the function
def good_append(item, lst=None):
    if lst is None:
        lst = []
    lst.append(item)
    return lst

print(good_append(1))  # [1]
print(good_append(2))  # [2]  ← Correct
```

### *args and **kwargs

These let a function accept any number of arguments.

```python
# *args — variable positional arguments (becomes a tuple)
def sum_all(*args: int) -> int:
    """Sum any number of integers."""
    total = 0
    for n in args:
        total += n
    return total

print(sum_all(1, 2, 3))          # 6
print(sum_all(10, 20, 30, 40))   # 100

# **kwargs — variable keyword arguments (becomes a dict)
def print_info(**kwargs: str) -> None:
    """Print any key-value pairs."""
    for key, value in kwargs.items():
        print(f"  {key}: {value}")

print_info(name="Alice", city="NYC", role="admin")
# name: Alice
# city: NYC
# role: admin

# Combining them
def mixed(required: str, *args: int, **kwargs: str) -> None:
    print(f"required={required}")
    print(f"args={args}")
    print(f"kwargs={kwargs}")

mixed("hello", 1, 2, 3, key="value", other="data")
# required=hello
# args=(1, 2, 3)
# kwargs={'key': 'value', 'other': 'data'}
```

### Docstrings

Docstrings document what a function does. They are the first statement in the function body.

```python
def calculate_discount(price: float, discount_percent: float) -> float:
    """
    Calculate the discounted price.

    Args:
        price: The original price in dollars.
        discount_percent: The discount as a percentage (e.g., 10 for 10%).

    Returns:
        The price after applying the discount.

    Raises:
        ValueError: If price is negative or discount is not between 0-100.

    Example:
        >>> calculate_discount(100.0, 20.0)
        80.0
    """
    if price < 0:
        raise ValueError(f"Price cannot be negative: {price}")
    if not 0 <= discount_percent <= 100:
        raise ValueError(f"Discount must be 0-100: {discount_percent}")

    discount_amount = price * (discount_percent / 100)
    return price - discount_amount

print(calculate_discount(100.0, 20.0))  # 80.0
print(calculate_discount(49.99, 15.0))  # 42.4915
```

### Scope

Variables defined inside a function are **local** — they do not exist outside.

```python
def my_function():
    local_var = "I only exist inside"
    print(local_var)  # Works fine

my_function()
# print(local_var)  # NameError: name 'local_var' is not defined

# Global scope — accessible everywhere
GLOBAL_CONSTANT = "I exist everywhere"

def read_global():
    print(GLOBAL_CONSTANT)  # Works — reading is fine

def modify_global():
    global GLOBAL_CONSTANT      # Declare intent to modify
    GLOBAL_CONSTANT = "Changed"

read_global()    # I exist everywhere
modify_global()
read_global()    # Changed
```

**Best practice:** Avoid `global`. Pass values as function arguments instead.

### Example 1: HTTP Status Checker

```python
def check_status(code: int) -> str:
    """Return a human-readable description of an HTTP status code."""
    if 100 <= code < 200:
        return f"{code} Informational"
    elif 200 <= code < 300:
        return f"{code} Success"
    elif 300 <= code < 400:
        return f"{code} Redirection"
    elif 400 <= code < 500:
        return f"{code} Client Error"
    elif 500 <= code < 600:
        return f"{code} Server Error"
    else:
        return f"{code} Unknown"

for code in [200, 201, 301, 404, 422, 500]:
    print(check_status(code))
# 200 Success
# 201 Success
# 301 Redirection
# 404 Client Error
# 422 Client Error
# 500 Server Error
```

### Example 2: Pagination Helper

```python
def paginate(total_items: int, page: int, per_page: int = 20) -> dict:
    """
    Calculate pagination metadata.
    
    Returns a dict with page info used in API list responses.
    """
    total_pages = (total_items + per_page - 1) // per_page  # ceiling division
    start = (page - 1) * per_page
    end = min(start + per_page, total_items)

    return {
        "total_items": total_items,
        "total_pages": total_pages,
        "current_page": page,
        "per_page": per_page,
        "has_next": page < total_pages,
        "has_prev": page > 1,
        "items_start": start,
        "items_end": end,
    }

info = paginate(total_items=95, page=2, per_page=20)
for k, v in info.items():
    print(f"  {k}: {v}")
```

---

## 5. Lists

Lists are ordered, mutable sequences. They can contain any mix of types.

### Creating and Accessing

```python
# Empty list
empty = []
also_empty = list()

# List with items
fruits = ["apple", "banana", "cherry", "date", "elderberry"]
numbers = [1, 2, 3, 4, 5]
mixed = [1, "two", 3.0, True, None]  # valid but avoid in practice

# Indexing — zero-based, negative counts from end
print(fruits[0])    # apple       (first)
print(fruits[2])    # cherry      (third)
print(fruits[-1])   # elderberry  (last)
print(fruits[-2])   # date        (second-to-last)

# Slicing — [start:stop:step] — stop is exclusive
print(fruits[1:3])   # ['banana', 'cherry']
print(fruits[:3])    # ['apple', 'banana', 'cherry']  (from start)
print(fruits[2:])    # ['cherry', 'date', 'elderberry']  (to end)
print(fruits[::2])   # ['apple', 'cherry', 'elderberry']  (every other)
print(fruits[::-1])  # ['elderberry', 'date', 'cherry', 'banana', 'apple']  (reversed)

# Length
print(len(fruits))  # 5
```

### Mutating a List

```python
items = [3, 1, 4, 1, 5, 9, 2, 6]

# Append — add to end
items.append(7)                  # [3, 1, 4, 1, 5, 9, 2, 6, 7]

# Insert — at a specific index
items.insert(0, 0)               # [0, 3, 1, 4, 1, 5, 9, 2, 6, 7]

# Extend — add all items from another iterable
items.extend([10, 11])           # [..., 10, 11]
items += [12, 13]                # same thing, syntactic sugar

# Remove — removes first matching value
items.remove(1)                  # removes first 1

# Pop — removes and returns by index (default: last)
last = items.pop()               # removes and returns last element
second = items.pop(1)            # removes and returns item at index 1

# Sort — modifies in place
nums = [5, 2, 8, 1, 9]
nums.sort()                      # [1, 2, 5, 8, 9]
nums.sort(reverse=True)          # [9, 8, 5, 2, 1]

# Sorted — returns new sorted list (does not modify original)
original = [5, 2, 8, 1]
new_sorted = sorted(original)    # [1, 2, 5, 8]
print(original)                  # [5, 2, 8, 1]  — unchanged

# Reverse — reverses in place
nums.reverse()                   # note: not the same as sort(reverse=True)

# Count and Index
data = [1, 2, 2, 3, 2, 4]
print(data.count(2))    # 3
print(data.index(3))    # 3  (index of first occurrence)
```

### Example 1: Managing a Task Queue

```python
task_queue = []

# Add tasks
task_queue.append("send_email")
task_queue.append("process_payment")
task_queue.append("update_cache")

print(f"Queue: {task_queue}")   # Queue: ['send_email', 'process_payment', 'update_cache']

# Process (FIFO — first in, first out)
while task_queue:
    task = task_queue.pop(0)    # Remove from front
    print(f"Processing: {task}")
# Processing: send_email
# Processing: process_payment
# Processing: update_cache
```

### Example 2: Sorting Users by Multiple Fields

```python
users = [
    {"name": "Charlie", "age": 25, "score": 88},
    {"name": "Alice", "age": 30, "score": 92},
    {"name": "Bob", "age": 25, "score": 75},
    {"name": "Diana", "age": 28, "score": 88},
]

# Sort by score descending, then name ascending
sorted_users = sorted(users, key=lambda u: (-u["score"], u["name"]))
for u in sorted_users:
    print(f"{u['name']}: score={u['score']}, age={u['age']}")
# Alice: score=92, age=30
# Charlie: score=88, age=25
# Diana: score=88, age=28
# Bob: score=75, age=25
```

### Example 3: Chunking a List

```python
def chunk_list(lst: list, size: int) -> list:
    """Split a list into chunks of at most `size` elements."""
    return [lst[i:i + size] for i in range(0, len(lst), size)]

items = list(range(1, 14))  # [1, 2, ..., 13]
chunks = chunk_list(items, 4)
print(chunks)
# [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12], [13]]
```

---

## 6. Tuples

Tuples are ordered, **immutable** sequences. Once created, they cannot be changed.

```python
# Creating tuples
empty = ()
single = (42,)          # MUST have trailing comma for single-element tuple
point = (3, 4)
rgb = (255, 128, 0)
mixed = (1, "two", 3.0)

# Indexing works the same as lists
print(point[0])   # 3
print(rgb[-1])    # 0

# But you cannot modify them
# rgb[0] = 0  # TypeError: 'tuple' object does not support item assignment

# Length
print(len(rgb))  # 3
```

### When to Use Tuples

1. **Returning multiple values from a function** — the function returns a tuple implicitly
2. **Fixed-size records** — e.g., a 2D coordinate, an RGB color
3. **Dictionary keys** — tuples can be dict keys (lists cannot, because they are mutable)
4. **Named tuples** — for lightweight data records

```python
# Tuples as function return values (very common)
def get_dimensions() -> tuple[int, int]:
    return 1920, 1080

width, height = get_dimensions()   # tuple unpacking
print(f"{width}×{height}")         # 1920×1080

# Tuple as dict key
locations = {
    (40.7128, -74.0060): "New York City",
    (51.5074, -0.1278): "London",
}
print(locations[(40.7128, -74.0060)])  # New York City

# Tuple unpacking in for loops
coordinates = [(0, 0), (1, 2), (3, 4)]
for x, y in coordinates:
    distance = (x**2 + y**2) ** 0.5
    print(f"({x},{y}) → distance={distance:.2f}")
# (0,0) → distance=0.00
# (1,2) → distance=2.24
# (3,4) → distance=5.00
```

### Tuple Unpacking

```python
# Basic unpacking
a, b, c = (1, 2, 3)
print(a, b, c)   # 1 2 3

# Star unpacking — capture the rest
first, *middle, last = (1, 2, 3, 4, 5)
print(first)    # 1
print(middle)   # [2, 3, 4]
print(last)     # 5

# Swap variables
x, y = 10, 20
x, y = y, x
print(x, y)    # 20 10
```

---

## 7. Dictionaries

Dictionaries store key-value pairs. Keys must be unique. As of Python 3.7+, dicts maintain insertion order.

### Creating and Accessing

```python
# Creating
empty = {}
user = {
    "id": 1,
    "name": "Alice",
    "email": "alice@example.com",
    "role": "admin",
    "is_active": True,
}

# Access by key
print(user["name"])         # Alice
# print(user["phone"])      # KeyError — key doesn't exist!

# Safe access with .get() — returns None if missing
print(user.get("phone"))           # None
print(user.get("phone", "N/A"))    # N/A  (default value)

# Check existence
print("email" in user)    # True
print("age" in user)      # False
```

### CRUD Operations

```python
user = {"name": "Alice", "age": 30}

# Create / Update
user["email"] = "alice@example.com"   # add new key
user["age"] = 31                       # update existing key

# Delete
del user["age"]                        # removes the key
email = user.pop("email")              # removes and returns the value
print(email)   # alice@example.com

# .setdefault() — set only if key doesn't exist
user.setdefault("role", "user")   # sets role to "user" since it doesn't exist
user.setdefault("role", "admin")  # does NOT change it — key already exists
print(user["role"])  # user

# Merge dicts (Python 3.9+)
defaults = {"theme": "dark", "language": "en"}
preferences = {"theme": "light"}
merged = defaults | preferences     # preferences overrides defaults
print(merged)  # {'theme': 'light', 'language': 'en'}
```

### Iterating

```python
config = {"host": "localhost", "port": 5432, "database": "mydb"}

# Keys only
for key in config:
    print(key)

# Values only
for value in config.values():
    print(value)

# Keys and values together
for key, value in config.items():
    print(f"{key} = {value}")
# host = localhost
# port = 5432
# database = mydb
```

### Dict Comprehensions

```python
names = ["alice", "bob", "carol"]

# Map name to its length
name_lengths = {name: len(name) for name in names}
print(name_lengths)  # {'alice': 5, 'bob': 3, 'carol': 5}

# Filter — only include names longer than 3 chars
long_names = {name: len(name) for name in names if len(name) > 3}
print(long_names)  # {'alice': 5, 'carol': 5}

# Invert a dict
original = {"a": 1, "b": 2, "c": 3}
inverted = {v: k for k, v in original.items()}
print(inverted)  # {1: 'a', 2: 'b', 3: 'c'}
```

### Example 1: Counting Word Frequency

```python
text = "the quick brown fox jumps over the lazy dog the fox"
words = text.split()

frequency = {}
for word in words:
    frequency[word] = frequency.get(word, 0) + 1

# Sort by frequency descending
sorted_freq = sorted(frequency.items(), key=lambda item: item[1], reverse=True)
for word, count in sorted_freq:
    print(f"  {word}: {count}")
# the: 3
# fox: 2
# quick: 1
# ...
```

### Example 2: Grouping by Category

```python
products = [
    {"name": "Apple",    "category": "fruit",     "price": 1.20},
    {"name": "Banana",   "category": "fruit",     "price": 0.50},
    {"name": "Carrot",   "category": "vegetable", "price": 0.80},
    {"name": "Broccoli", "category": "vegetable", "price": 1.50},
    {"name": "Milk",     "category": "dairy",     "price": 2.00},
]

grouped = {}
for product in products:
    cat = product["category"]
    grouped.setdefault(cat, []).append(product["name"])

for category, names in grouped.items():
    print(f"{category}: {', '.join(names)}")
# fruit: Apple, Banana
# vegetable: Carrot, Broccoli
# dairy: Milk
```

### Example 3: Config Merging

```python
def merge_config(base: dict, overrides: dict) -> dict:
    """Deep merge two config dicts."""
    result = base.copy()
    for key, value in overrides.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = merge_config(result[key], value)
        else:
            result[key] = value
    return result

base = {"db": {"host": "localhost", "port": 5432}, "debug": False}
overrides = {"db": {"host": "prod-db.example.com"}, "debug": True}

config = merge_config(base, overrides)
print(config)
# {'db': {'host': 'prod-db.example.com', 'port': 5432}, 'debug': True}
```

---

## 8. Sets

Sets store **unique, unordered** values. Use them when you need to eliminate duplicates or do set math.

```python
# Creating
empty = set()              # NOT {} — that creates an empty dict!
fruits = {"apple", "banana", "cherry"}
numbers = {1, 2, 3, 2, 1}  # duplicates are removed
print(numbers)              # {1, 2, 3}

# From a list (deduplicate)
ids_with_dupes = [1, 2, 3, 2, 1, 4, 3]
unique_ids = set(ids_with_dupes)
print(unique_ids)  # {1, 2, 3, 4}

# Membership test — O(1), much faster than list for large data
print("apple" in fruits)    # True
print("grape" in fruits)    # False

# Add and remove
fruits.add("date")
fruits.remove("banana")     # raises KeyError if not found
fruits.discard("grape")     # does NOT raise error if not found
```

### Set Operations

```python
admins = {"alice", "bob", "carol"}
editors = {"bob", "carol", "dave"}

# Union — all users in either group
print(admins | editors)       # {'alice', 'bob', 'carol', 'dave'}
print(admins.union(editors))  # same

# Intersection — users in BOTH groups
print(admins & editors)              # {'bob', 'carol'}
print(admins.intersection(editors))  # same

# Difference — in admins but not editors
print(admins - editors)           # {'alice'}
print(admins.difference(editors)) # same

# Symmetric difference — in one but not both
print(admins ^ editors)                     # {'alice', 'dave'}
print(admins.symmetric_difference(editors)) # same

# Subset / Superset
small = {"bob"}
print(small.issubset(admins))      # True — small is subset of admins
print(admins.issuperset(small))    # True — admins is superset of small
```

### Example: Permission Checking

```python
def has_required_permissions(user_perms: set[str], required_perms: set[str]) -> bool:
    """Return True if user has ALL required permissions."""
    return required_perms.issubset(user_perms)

user_permissions = {"read", "write", "delete"}
read_only_required = {"read"}
admin_required = {"read", "write", "delete", "admin"}

print(has_required_permissions(user_permissions, read_only_required))  # True
print(has_required_permissions(user_permissions, admin_required))       # False

# What's missing?
missing = admin_required - user_permissions
print(f"Missing: {missing}")  # Missing: {'admin'}
```

---

## 9. Common Mistakes

### Mistake 1: Using `==` Instead of `is` for None

```python
# BAD
x = None
if x == None:      # works, but wrong
    print("None")

# GOOD
if x is None:      # correct — checks identity
    print("None")
```

### Mistake 2: Mutable Default Arguments

```python
# BAD
def append_to(element, target=[]):  # list created once
    target.append(element)
    return target

print(append_to(1))   # [1]
print(append_to(2))   # [1, 2]  ← Wrong!

# GOOD
def append_to(element, target=None):
    if target is None:
        target = []
    target.append(element)
    return target
```

### Mistake 3: Modifying a List While Iterating

```python
numbers = [1, 2, 3, 4, 5, 6]

# BAD — skips elements
for n in numbers:
    if n % 2 == 0:
        numbers.remove(n)   # don't do this
print(numbers)  # [1, 3, 5, 6]  ← WRONG, 6 wasn't removed

# GOOD — iterate over a copy, or use comprehension
numbers = [1, 2, 3, 4, 5, 6]
numbers = [n for n in numbers if n % 2 != 0]
print(numbers)  # [1, 3, 5]
```

### Mistake 4: Forgetting That Strings Are Immutable

```python
name = "alice"
name.upper()        # does nothing — returns new string, discarded
print(name)         # alice — unchanged

name = name.upper() # correct — reassign
print(name)         # ALICE
```

### Mistake 5: Integer Division vs Float Division

```python
# Python 3 — / always returns float
print(7 / 2)    # 3.5

# // is integer (floor) division
print(7 // 2)   # 3
print(-7 // 2)  # -4  ← floors toward negative infinity!

# Modulo
print(7 % 2)    # 1
print(-7 % 2)   # 1  ← follows floor division, might surprise you
```

---

## 10. Quiz

Test yourself without looking back at the material.

1. What is the difference between `None`, `0`, `""`, and `False` in Python?

2. What does `int("3.14")` return? What does `int(float("3.14"))` return?

3. Write a list comprehension that returns all words longer than 4 characters from `["hi", "hello", "world", "bye", "python"]`.

4. What is the output of:
   ```python
   d = {"a": 1}
   x = d.get("b", 99)
   print(x)
   ```

5. What is wrong with this function?
   ```python
   def add_tag(tag, tags=[]):
       tags.append(tag)
       return tags
   ```

6. What is the difference between `list.sort()` and `sorted(list)`?

7. Why can a tuple be a dictionary key but a list cannot?

8. Given `names = ["Alice", "Bob", "Carol"]`, what does `", ".join(names)` produce?

9. What does `set([1, 1, 2, 2, 3])` produce?

10. Write a function `count_vowels(s: str) -> int` that counts vowels in a string using a set.

11. What is the difference between `remove()` and `discard()` on a set?

12. What does `fruits[::2]` return if `fruits = ["a", "b", "c", "d", "e"]`?

13. Write a dict comprehension that maps integers 1–5 to their cubes.

14. What is the output of `bool([])`, `bool([0])`, `bool(None)`, `bool(0.0)`?

15. Explain why the `for...else` construct in Python is useful. Give an example.
