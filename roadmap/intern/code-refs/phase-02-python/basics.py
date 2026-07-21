"""
================================================================================
basics.py — Python Fundamentals Reference
================================================================================
Covers all Easy-level topics from docs/phase-02-python/01-easy.md

Run with:
    python code-refs/phase-02-python/basics.py

All print() calls show expected output in comments on the same line.
================================================================================
"""

# ==============================================================================
# SECTION 1: VARIABLES & DATA TYPES
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 1: VARIABLES & DATA TYPES")
print("=" * 60)

# --- Integers ---
age = 25
negative = -10
big_number = 1_000_000  # underscores for readability

print(age)            # 25
print(negative)       # -10
print(big_number)     # 1000000
print(type(age))      # <class 'int'>

# --- Floats ---
price = 19.99
pi = 3.14159

print(price)          # 19.99
print(type(price))    # <class 'float'>

# --- Strings ---
name = "Alice"
greeting = 'Hello, world'
multiline = """This is
a multiline string"""

print(name)           # Alice
print(type(name))     # <class 'str'>

# --- Booleans ---
is_active = True
is_deleted = False

print(is_active)      # True
print(type(is_active))  # <class 'bool'>

# --- None ---
result = None
print(result)         # None
print(type(result))   # <class 'NoneType'>

# --- type() and isinstance() ---
x = 42
print(type(x) == int)           # True
print(isinstance(x, int))       # True  <- preferred
print(isinstance(x, (int, float)))  # True  <- checks multiple types

# --- Type Conversion ---
print("\n--- Type Conversion ---")

# String to int
num_str = "42"
num = int(num_str)
print(num, type(num))   # 42 <class 'int'>

# Int to string
s = str(100)
print(s, type(s))       # 100 <class 'str'>

# String to float
price_str = "3.99"
price_f = float(price_str)
print(price_f)          # 3.99

# Float to int — TRUNCATES (does not round)
f = 9.99
i = int(f)
print(i)                # 9

# Truthiness
print(bool(0))          # False
print(bool(1))          # True
print(bool(""))         # False
print(bool("hello"))    # True
print(bool(None))       # False
print(bool([]))         # False
print(bool([0]))        # True

# None comparison — always use 'is', never '=='
value = None
print(value is None)        # True
print(value is not None)    # False


# ==============================================================================
# SECTION 2: STRINGS
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 2: STRINGS")
print("=" * 60)

# --- f-Strings ---
name = "Alice"
age = 30
score = 98.5

print(f"Name: {name}, Age: {age}")       # Name: Alice, Age: 30
print(f"In 10 years: {age + 10}")        # In 10 years: 40
print(f"Score: {score:.1f}%")            # Score: 98.5%
print(f"Price: ${19.99:.2f}")            # Price: $19.99
print(f"Big: {1_000_000:,}")             # Big: 1,000,000
print(f"{'left':<10}|")                  # left      |
print(f"{'right':>10}|")                 #      right|
print(f"{'center':^10}|")               #   center  |

is_admin = True
print(f"Role: {'admin' if is_admin else 'user'}")  # Role: admin

# --- String Methods ---
print("\n--- String Methods ---")

s = "  Hello, World!  "

print(s.upper())          # "  HELLO, WORLD!  "
print(s.lower())          # "  hello, world!  "
print(s.strip())          # "Hello, World!"
print(s.lstrip())         # "Hello, World!  "
print(s.rstrip())         # "  Hello, World!"

clean = "Hello, World!"
print(clean.find("World"))         # 7
print(clean.count("l"))            # 3
print(clean.startswith("Hello"))   # True
print(clean.endswith("!"))         # True
print("World" in clean)            # True
print(clean.replace("World", "Python"))  # Hello, Python!

# Split and Join
csv_line = "alice,bob,carol,dave"
names = csv_line.split(",")
print(names)              # ['alice', 'bob', 'carol', 'dave']

rejoined = " | ".join(names)
print(rejoined)           # alice | bob | carol | dave

# Check content
print("42".isdigit())     # True
print("abc".isalpha())    # True
print("abc123".isalnum()) # True


def slugify(title: str) -> str:
    """Convert a title to a URL-safe slug."""
    return title.lower().strip().replace(" ", "-")


print(slugify("Hello World"))         # hello-world
print(slugify("  FastAPI Tutorial"))  # fastapi-tutorial


def validate_username(username: str) -> tuple:
    """Return (is_valid, error_message)."""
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


# ==============================================================================
# SECTION 3: CONTROL FLOW
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 3: CONTROL FLOW")
print("=" * 60)

# --- if / elif / else ---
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

print(f"Score {score} → Grade {grade}")   # Score 75 → Grade C

# --- Comparison Operators ---
x, y = 10, 20
print(x == y)   # False
print(x != y)   # True
print(x < y)    # True
print(x <= 10)  # True

# --- Truthiness in conditionals ---
users = []
if users:
    print("Found users")
else:
    print("No users found")   # <-- prints this

# --- while loop ---
print("\n--- while loop ---")
count = 0
while count < 5:
    print(f"count = {count}")
    count += 1

# --- while with break ---
print("\n--- while with break ---")
attempts = 0
while True:
    attempts += 1
    print(f"Attempt {attempts}")
    if attempts >= 3:
        break
print("Done")

# --- while with continue ---
print("\n--- while with continue (odd numbers) ---")
i = 0
while i < 10:
    i += 1
    if i % 2 == 0:
        continue
    print(i, end=" ")   # 1 3 5 7 9
print()

# --- for loop ---
print("\n--- for loop ---")

for n in range(5):
    print(n, end=" ")   # 0 1 2 3 4
print()

for n in range(0, 10, 2):
    print(n, end=" ")   # 0 2 4 6 8
print()

# with enumerate
fruits = ["apple", "banana", "cherry"]
for index, fruit in enumerate(fruits):
    print(f"{index}: {fruit}")
# 0: apple
# 1: banana
# 2: cherry

# over a dict
user_d = {"name": "Alice", "age": 30, "city": "NYC"}
for key, value in user_d.items():
    print(f"{key}: {value}")

# --- for...else ---
print("\n--- for...else ---")
target = 7
numbers = [3, 5, 1, 9, 2]

for n in numbers:
    if n == target:
        print(f"Found {target}")
        break
else:
    print(f"{target} not found in list")   # <-- prints this

# --- List Comprehensions ---
print("\n--- List Comprehensions ---")

squares = [x ** 2 for x in range(1, 6)]
print(squares)   # [1, 4, 9, 16, 25]

evens = [x for x in range(10) if x % 2 == 0]
print(evens)   # [0, 2, 4, 6, 8]

names = ["alice", "bob", "carol"]
upper_names = [name.upper() for name in names]
print(upper_names)   # ['ALICE', 'BOB', 'CAROL']

# Processing scores
scores = [85, 42, 91, 67, 55, 88, 73, 30, 95, 61]
passing = [s for s in scores if s >= 60]
print(f"Passing ({len(passing)}): {passing}")


# ==============================================================================
# SECTION 4: FUNCTIONS
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 4: FUNCTIONS")
print("=" * 60)


def greet(name: str) -> str:
    """Return a greeting string."""
    return f"Hello, {name}!"


print(greet("Alice"))   # Hello, Alice!
print(greet("Bob"))     # Hello, Bob!


def min_max(numbers: list) -> tuple:
    """Return (min, max) of a list."""
    return min(numbers), max(numbers)


lo, hi = min_max([5, 2, 8, 1, 9, 3])
print(f"Min: {lo}, Max: {hi}")   # Min: 1, Max: 9


# --- Default Parameters ---
def create_user(username: str, role: str = "user", is_active: bool = True) -> dict:
    return {"username": username, "role": role, "is_active": is_active}


print(create_user("alice"))                      # {'username': 'alice', 'role': 'user', 'is_active': True}
print(create_user("admin", role="admin"))        # {'username': 'admin', 'role': 'admin', 'is_active': True}
print(create_user("bob", is_active=False))       # {'username': 'bob', 'role': 'user', 'is_active': False}


# --- *args and **kwargs ---
def sum_all(*args: int) -> int:
    """Sum any number of integers."""
    return sum(args)


print(sum_all(1, 2, 3))         # 6
print(sum_all(10, 20, 30, 40))  # 100


def print_info(**kwargs: str) -> None:
    """Print any key-value pairs."""
    for key, value in kwargs.items():
        print(f"  {key}: {value}")


print_info(name="Alice", city="NYC", role="admin")
# name: Alice
# city: NYC
# role: admin


# --- Scope ---
GLOBAL_COUNTER = 0


def increment():
    global GLOBAL_COUNTER
    GLOBAL_COUNTER += 1


increment()
increment()
print(f"Counter: {GLOBAL_COUNTER}")   # Counter: 2


# --- HTTP Status Checker ---
def check_status(code: int) -> str:
    """Return human-readable HTTP status."""
    if 200 <= code < 300:
        return f"{code} Success"
    elif 400 <= code < 500:
        return f"{code} Client Error"
    elif 500 <= code < 600:
        return f"{code} Server Error"
    return f"{code} Other"


for code in [200, 201, 404, 422, 500]:
    print(check_status(code))


# --- Pagination Helper ---
def paginate(total_items: int, page: int, per_page: int = 20) -> dict:
    """Calculate pagination metadata."""
    total_pages = (total_items + per_page - 1) // per_page
    start = (page - 1) * per_page
    end = min(start + per_page, total_items)
    return {
        "total_items": total_items,
        "total_pages": total_pages,
        "current_page": page,
        "has_next": page < total_pages,
        "has_prev": page > 1,
        "items_start": start,
        "items_end": end,
    }


info = paginate(total_items=95, page=2, per_page=20)
print(info)


# ==============================================================================
# SECTION 5: LISTS
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 5: LISTS")
print("=" * 60)

fruits = ["apple", "banana", "cherry", "date", "elderberry"]

# --- Indexing and Slicing ---
print(fruits[0])      # apple
print(fruits[-1])     # elderberry
print(fruits[1:3])    # ['banana', 'cherry']
print(fruits[:3])     # ['apple', 'banana', 'cherry']
print(fruits[2:])     # ['cherry', 'date', 'elderberry']
print(fruits[::2])    # ['apple', 'cherry', 'elderberry']
print(fruits[::-1])   # ['elderberry', 'date', 'cherry', 'banana', 'apple']

# --- Mutating ---
items = [3, 1, 4, 1, 5, 9, 2, 6]

items.append(7)
print(items)          # [3, 1, 4, 1, 5, 9, 2, 6, 7]

items.insert(0, 0)
print(items[0])       # 0

items.extend([10, 11])
print(items[-2:])     # [10, 11]

items.remove(1)       # removes first 1
last = items.pop()    # removes last
print(f"Popped: {last}")

nums = [5, 2, 8, 1, 9]
nums.sort()
print(nums)           # [1, 2, 5, 8, 9]

nums.sort(reverse=True)
print(nums)           # [9, 8, 5, 2, 1]

# sorted() — non-destructive
original = [5, 2, 8, 1]
new_sorted = sorted(original)
print(original)       # [5, 2, 8, 1]  — unchanged
print(new_sorted)     # [1, 2, 5, 8]

data = [1, 2, 2, 3, 2, 4]
print(data.count(2))  # 3
print(data.index(3))  # 3


def chunk_list(lst: list, size: int) -> list:
    """Split a list into chunks of at most `size` elements."""
    return [lst[i:i + size] for i in range(0, len(lst), size)]


print(chunk_list(list(range(1, 14)), 4))
# [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12], [13]]


# ==============================================================================
# SECTION 6: TUPLES
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 6: TUPLES")
print("=" * 60)

point = (3, 4)
rgb = (255, 128, 0)

print(point[0])     # 3
print(len(rgb))     # 3

# Tuples as return values
def get_dimensions() -> tuple:
    return 1920, 1080


width, height = get_dimensions()
print(f"{width}×{height}")   # 1920×1080

# Tuple as dict key
locations = {
    (40.7128, -74.0060): "New York City",
    (51.5074, -0.1278): "London",
}
print(locations[(40.7128, -74.0060)])   # New York City

# Unpacking
first, *middle, last = (1, 2, 3, 4, 5)
print(first)    # 1
print(middle)   # [2, 3, 4]
print(last)     # 5

# Swap variables using tuple unpacking
x, y = 10, 20
x, y = y, x
print(x, y)    # 20 10


# ==============================================================================
# SECTION 7: DICTIONARIES
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 7: DICTIONARIES")
print("=" * 60)

user = {
    "id": 1,
    "name": "Alice",
    "email": "alice@example.com",
    "role": "admin",
    "is_active": True,
}

print(user["name"])                   # Alice
print(user.get("phone"))              # None
print(user.get("phone", "N/A"))       # N/A
print("email" in user)                # True
print("age" in user)                  # False

# CRUD
user["score"] = 100         # add
user["score"] = 99          # update
del user["score"]           # delete
user.setdefault("country", "US")   # add only if missing
print(user.get("country"))  # US

# Merge (Python 3.9+)
defaults = {"theme": "dark", "language": "en"}
preferences = {"theme": "light"}
merged = defaults | preferences
print(merged)   # {'theme': 'light', 'language': 'en'}

# Iterating
config = {"host": "localhost", "port": 5432, "database": "mydb"}
for key, value in config.items():
    print(f"{key} = {value}")

# Dict comprehension
name_lengths = {n: len(n) for n in ["alice", "bob", "carol"]}
print(name_lengths)   # {'alice': 5, 'bob': 3, 'carol': 5}

inverted = {v: k for k, v in {"a": 1, "b": 2, "c": 3}.items()}
print(inverted)   # {1: 'a', 2: 'b', 3: 'c'}


# Word frequency counter
def word_frequency(text: str) -> dict:
    """Count word occurrences in text."""
    frequency = {}
    for word in text.lower().split():
        frequency[word] = frequency.get(word, 0) + 1
    return dict(sorted(frequency.items(), key=lambda item: item[1], reverse=True))


text = "the quick brown fox jumps over the lazy dog the fox"
print(word_frequency(text))


# ==============================================================================
# SECTION 8: SETS
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 8: SETS")
print("=" * 60)

# Creating a set
fruits_set = {"apple", "banana", "cherry"}
numbers_set = {1, 2, 3, 2, 1}   # duplicates removed
print(numbers_set)   # {1, 2, 3}

# Deduplicate a list
ids = [1, 2, 3, 2, 1, 4, 3]
unique = set(ids)
print(unique)   # {1, 2, 3, 4}

# Membership (O(1) — much faster than list for large data)
print("apple" in fruits_set)    # True
print("grape" in fruits_set)    # False

# Add and remove
fruits_set.add("date")
fruits_set.discard("grape")   # no error if missing
fruits_set.remove("banana")   # raises KeyError if missing
print(fruits_set)

# Set operations
admins = {"alice", "bob", "carol"}
editors = {"bob", "carol", "dave"}

print(admins | editors)   # {'alice', 'bob', 'carol', 'dave'}  union
print(admins & editors)   # {'bob', 'carol'}                    intersection
print(admins - editors)   # {'alice'}                           difference
print(admins ^ editors)   # {'alice', 'dave'}                   symmetric difference

print({"bob"}.issubset(admins))    # True
print(admins.issuperset({"bob"}))  # True


# Permission checker
def has_permissions(user_perms: set, required: set) -> bool:
    """Return True if user has ALL required permissions."""
    return required.issubset(user_perms)


user_p = {"read", "write", "delete"}
print(has_permissions(user_p, {"read"}))                    # True
print(has_permissions(user_p, {"read", "write", "admin"}))  # False
missing = {"read", "write", "admin"} - user_p
print(f"Missing: {missing}")   # Missing: {'admin'}


# ==============================================================================
# SECTION 9: PUTTING IT ALL TOGETHER
# ==============================================================================

print("\n" + "=" * 60)
print("SECTION 9: COMBINED EXAMPLE — USER MANAGEMENT SIMULATION")
print("=" * 60)

# A small simulation combining all concepts

USER_DB: list[dict] = []
EMAIL_SET: set[str] = set()


def add_user(name: str, email: str, role: str = "user") -> dict | None:
    """Add a user if email is not taken."""
    email = email.lower().strip()
    if email in EMAIL_SET:
        print(f"Email already taken: {email}")
        return None

    user_id = len(USER_DB) + 1
    user_record = {
        "id": user_id,
        "name": name.strip(),
        "email": email,
        "role": role,
        "tags": [],
    }
    USER_DB.append(user_record)
    EMAIL_SET.add(email)
    print(f"Added user: {user_record['name']} (id={user_id})")
    return user_record


def get_users_by_role(role: str) -> list[dict]:
    """Return all users with a given role."""
    return [u for u in USER_DB if u["role"] == role]


def summarize_users() -> dict:
    """Return summary stats."""
    role_counts = {}
    for u in USER_DB:
        role_counts[u["role"]] = role_counts.get(u["role"], 0) + 1
    return {
        "total": len(USER_DB),
        "by_role": role_counts,
        "names": sorted(u["name"] for u in USER_DB),
    }


# Run the simulation
add_user("Alice Smith", "alice@example.com", "admin")
add_user("Bob Jones", "bob@example.com")
add_user("Carol White", "carol@example.com", "editor")
add_user("Dave Brown", "alice@example.com")   # duplicate email

admins_list = get_users_by_role("admin")
print(f"\nAdmins: {[u['name'] for u in admins_list]}")

summary = summarize_users()
print(f"\nSummary:")
for key, value in summary.items():
    print(f"  {key}: {value}")
