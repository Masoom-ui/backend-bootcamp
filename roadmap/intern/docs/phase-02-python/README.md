# Phase 2: Python Fundamentals

## What This Module Covers

This module takes you from zero Python knowledge to being able to write real, production-quality Python code — specifically the kind used in FastAPI backend services. By the end of this phase, you will be comfortable with Python syntax, data structures, object-oriented patterns, type hints, and async programming.

---

## Why Python?

Python is the dominant language for backend web services, data pipelines, and AI/ML tooling. In this stack, Python powers:

| Component | Role |
|---|---|
| **FastAPI** | HTTP request handling, routing, request/response validation |
| **Pydantic** | Data validation and serialization using type hints |
| **SQLAlchemy** | Database ORM — maps Python classes to database tables |
| **Celery** | Distributed task queue — background job processing |
| **Alembic** | Database migrations |

Every one of these libraries is written in Python and their APIs are idiomatic Python. You need to understand decorators to use FastAPI, type hints to use Pydantic, generators to work efficiently with large datasets, and async/await to understand how FastAPI achieves high concurrency.

---

## Learning Path

```
Phase 2 Learning Path
├── 01-easy.md        ← Start here. Variables, control flow, functions, collections.
├── 02-intermediate.md ← Decorators, generators, error handling, file I/O.
└── 03-advanced.md    ← Type hints, async, OOP, tooling. Required before FastAPI.
```

Work through these in order. Each file builds on the previous one.

**Time estimate:**
- Easy: 2–3 days for someone brand new to Python
- Intermediate: 3–4 days
- Advanced: 4–5 days (async alone deserves dedicated time)

---

## How Python Is Used in This Backend Stack

### FastAPI

FastAPI is built on Python type hints and decorators. A simple endpoint looks like this:

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class UserCreate(BaseModel):
    username: str
    email: str
    age: int

@app.post("/users/")
async def create_user(user: UserCreate) -> dict:
    # FastAPI reads the type hints and validates the request body automatically
    return {"message": f"User {user.username} created"}
```

To write this code confidently, you need:
- Type hints (`str`, `int`, `dict`) — covered in Advanced
- Decorators (`@app.post`) — covered in Intermediate
- `async def` — covered in Advanced
- Pydantic models (which extend regular Python classes) — covered in Advanced

### SQLAlchemy (ORM)

SQLAlchemy maps Python classes to database tables. A model looks like:

```python
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(unique=True)
    email: Mapped[str]
```

To understand this, you need classes (Easy/Intermediate), type hints (Advanced), and decorators.

### Pydantic

Pydantic uses Python type hints as the single source of truth for data validation:

```python
from pydantic import BaseModel, EmailStr, field_validator

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    age: int

    @field_validator("age")
    @classmethod
    def age_must_be_positive(cls, v: int) -> int:
        if v < 0:
            raise ValueError("Age must be non-negative")
        return v
```

### Celery

Celery turns Python functions into background tasks:

```python
from celery import Celery

app = Celery("tasks", broker="redis://localhost:6379/0")

@app.task
def send_welcome_email(user_id: int) -> None:
    # runs in a worker process, not the HTTP request
    ...
```

Decorators again. The pattern repeats everywhere.

---

## Environment Setup

### Prerequisites

- Python 3.10.10 (managed via pyenv)
- pip or pip3

### Step 1 — Install pyenv (Windows)

On Windows, use `pyenv-win`:

```powershell
# Install via PowerShell
Invoke-WebRequest -UseBasicParsing -Uri "https://raw.githubusercontent.com/pyenv-win/pyenv-win/master/pyenv-win/install-pyenv-win.ps1" -OutFile "./install-pyenv-win.ps1"; &"./install-pyenv-win.ps1"

# Restart your terminal, then verify
pyenv --version
```

### Step 2 — Install Python 3.10.10

```powershell
pyenv install 3.10.10
pyenv global 3.10.10
python --version   # Should show: Python 3.10.10
```

### Step 3 — Create a Virtual Environment

Always use a virtual environment. Never install packages globally.

```powershell
# Navigate to your project folder
cd C:\Users\NValluri\All\projectbrain\intern

# Create the venv
python -m venv .venv

# Activate it (PowerShell)
.\.venv\Scripts\Activate.ps1

# You should see (.venv) in your prompt
# Verify
python --version
pip --version
```

### Step 4 — Install Development Tools

```powershell
pip install black ruff mypy httpx
```

### Step 5 — Run the Reference Code

```powershell
# After activating venv
python code-refs/phase-02-python/basics.py
python code-refs/phase-02-python/intermediate.py
python code-refs/phase-02-python/advanced.py
```

---

## How to Use This Module

1. **Read the .md file** — understand the concept and the "why"
2. **Run the code examples** — paste them into a Python file or REPL (`python` in terminal)
3. **Open the matching `code-refs/` file** — a complete runnable example of all concepts
4. **Answer the quiz questions** at the bottom of each file without looking back
5. **Modify the examples** — change them, break them, fix them. This is how you learn.

---

## Tools You Will Use

| Tool | Purpose | Run with |
|---|---|---|
| `python` | Execute scripts | `python script.py` |
| `python -i` | Interactive REPL after running script | `python -i script.py` |
| `black` | Auto-format code to PEP8 | `black .` |
| `ruff` | Fast linter, catches errors | `ruff check .` |
| `mypy` | Static type checker | `mypy script.py` |

---

## File Map

```
docs/phase-02-python/
├── README.md              ← This file
├── 01-easy.md             ← Variables, control flow, functions, collections
├── 02-intermediate.md     ← Decorators, generators, error handling, file I/O
└── 03-advanced.md         ← Type hints, async, OOP, tooling

code-refs/phase-02-python/
├── basics.py              ← Runnable code: all Easy concepts
├── intermediate.py        ← Runnable code: all Intermediate concepts
└── advanced.py            ← Runnable code: all Advanced concepts
```

---

## Next Phase

After completing Phase 2, you move to **Phase 3: FastAPI Fundamentals**, where you will build real HTTP endpoints using everything learned here.
