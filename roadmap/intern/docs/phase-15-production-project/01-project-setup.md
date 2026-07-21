# Step 1 — Project Setup & Architecture

> **Phase connection:** Everything in this step draws from Phase 10 (Docker), Phase 11 (CI/CD), and Phase 2 (FastAPI project structure). This is where you make the architectural decisions that will affect every line of code you write afterward. Choose carefully.

---

## Repository Structure

```
hrms/
├── app/
│   ├── __init__.py
│   ├── main.py                   # FastAPI application factory
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py             # pydantic-settings configuration
│   │   ├── database.py           # SQLAlchemy async engine + session
│   │   ├── redis.py              # Redis connection pool
│   │   ├── security.py           # Password hashing, JWT utilities
│   │   ├── dependencies.py       # Shared FastAPI dependencies
│   │   └── exceptions.py         # Custom exception classes
│   ├── models/
│   │   ├── __init__.py
│   │   ├── base.py               # DeclarativeBase + TimestampMixin
│   │   ├── user.py               # User, UserProfile, tokens
│   │   ├── rbac.py               # Role, Permission, UserRole
│   │   ├── department.py         # Department, Team, TeamMember
│   │   ├── leave.py              # LeaveType, LeaveBalance, LeaveRequest
│   │   ├── attendance.py         # AttendanceRecord
│   │   ├── project.py            # Project, ProjectMember, Task
│   │   ├── document.py           # Document
│   │   ├── notification.py       # Notification
│   │   └── audit.py              # AuditLog
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── common.py             # Pagination, base response types
│   │   ├── auth.py               # Auth request/response schemas
│   │   ├── user.py               # User schemas
│   │   ├── department.py         # Department/Team schemas
│   │   ├── leave.py              # Leave schemas
│   │   ├── attendance.py         # Attendance schemas
│   │   └── project.py            # Project/Task schemas
│   ├── repositories/
│   │   ├── __init__.py
│   │   ├── base.py               # Generic CRUD base repository
│   │   ├── user.py               # UserRepository
│   │   ├── rbac.py               # RBACRepository
│   │   ├── leave.py              # LeaveRepository
│   │   └── attendance.py         # AttendanceRepository
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth_service.py       # Auth business logic
│   │   ├── user_service.py       # User management logic
│   │   ├── rbac_service.py       # Role/permission logic
│   │   ├── leave_service.py      # Leave management logic
│   │   ├── attendance_service.py # Attendance logic
│   │   └── notification_service.py # Notification dispatching
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── auth.py               # Auth endpoints
│   │   ├── users.py              # User CRUD endpoints
│   │   ├── departments.py        # Department endpoints
│   │   ├── leave.py              # Leave endpoints
│   │   ├── attendance.py         # Attendance endpoints
│   │   ├── projects.py           # Project/task endpoints
│   │   ├── documents.py          # Document endpoints
│   │   ├── notifications.py      # Notification endpoints
│   │   └── health.py             # Health check endpoints
│   ├── middleware/
│   │   ├── __init__.py
│   │   ├── request_id.py         # Attach UUID to each request
│   │   ├── logging.py            # Structured request logging
│   │   └── audit.py              # Audit log middleware
│   ├── tasks/
│   │   ├── __init__.py
│   │   ├── celery_app.py         # Celery application instance
│   │   ├── email.py              # Email notification tasks
│   │   └── reports.py            # Scheduled report generation
│   └── utils/
│       ├── __init__.py
│       ├── email.py              # Email sending utility
│       ├── storage.py            # File storage abstraction
│       └── pagination.py         # Pagination helpers
├── migrations/
│   ├── env.py                    # Alembic environment
│   ├── script.py.mako            # Migration template
│   └── versions/                 # Generated migration files
├── tests/
│   ├── __init__.py
│   ├── conftest.py               # Shared fixtures
│   ├── unit/
│   │   ├── test_auth_service.py
│   │   ├── test_leave_service.py
│   │   └── test_rbac_service.py
│   └── integration/
│       ├── test_auth_endpoints.py
│       ├── test_user_endpoints.py
│       └── test_leave_endpoints.py
├── docker/
│   ├── Dockerfile                # Production multi-stage build
│   ├── Dockerfile.dev            # Development image
│   └── entrypoint.sh             # Container startup script
├── .github/
│   └── workflows/
│       ├── ci.yml                # Test + lint on PR
│       └── deploy.yml            # Deploy on merge to main
├── .env.example                  # Template for environment variables
├── .env                          # Local secrets (gitignored)
├── .gitignore
├── .pre-commit-config.yaml
├── docker-compose.yml            # Full development stack
├── docker-compose.prod.yml       # Production overrides
├── Makefile                      # Developer commands
├── pyproject.toml                # Dependencies + tool config
├── alembic.ini                   # Alembic configuration
└── README.md
```

---

## pyproject.toml

```toml
[tool.poetry]
name = "hrms"
version = "1.0.0"
description = "Enterprise HR Management System"
authors = ["Your Name <you@example.com>"]
readme = "README.md"
packages = [{include = "app"}]

[tool.poetry.dependencies]
python = "^3.11"

# Web framework
fastapi = "^0.104.0"
uvicorn = {extras = ["standard"], version = "^0.24.0"}

# Database
sqlalchemy = {extras = ["asyncio"], version = "^2.0.0"}
asyncpg = "^0.29.0"
alembic = "^1.13.0"

# Validation & settings
pydantic = {extras = ["email"], version = "^2.5.0"}
pydantic-settings = "^2.1.0"

# Auth
python-jose = {extras = ["cryptography"], version = "^3.3.0"}
passlib = {extras = ["bcrypt"], version = "^1.7.4"}

# Cache
redis = {extras = ["asyncio"], version = "^5.0.0"}

# Background tasks
celery = {extras = ["redis"], version = "^5.3.0"}
flower = "^2.0.0"                  # Celery monitoring

# Email
fastapi-mail = "^1.4.0"

# Logging & observability
structlog = "^23.3.0"
prometheus-fastapi-instrumentator = "^6.1.0"
opentelemetry-sdk = "^1.21.0"
opentelemetry-instrumentation-fastapi = "^0.42b0"
opentelemetry-exporter-otlp = "^1.21.0"
sentry-sdk = {extras = ["fastapi"], version = "^1.38.0"}

# File uploads
python-multipart = "^0.0.6"
aiofiles = "^23.2.0"
azure-storage-blob = {version = "^12.19.0", optional = true}
boto3 = {version = "^1.34.0", optional = true}

# HTTP client (for external calls)
httpx = "^0.25.0"

# Utilities
python-slugify = "^8.0.0"
pendulum = "^3.0.0"            # Better datetime handling

[tool.poetry.group.dev.dependencies]
pytest = "^7.4.0"
pytest-asyncio = "^0.23.0"
pytest-cov = "^4.1.0"
httpx = "^0.25.0"              # For TestClient
factory-boy = "^3.3.0"        # Test data factories
faker = "^21.0.0"
ruff = "^0.1.0"
mypy = "^1.7.0"
pre-commit = "^3.6.0"

# Type stubs
types-passlib = "*"
types-redis = "*"

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
addopts = "--cov=app --cov-report=term-missing --cov-fail-under=80"

[tool.ruff]
target-version = "py311"
line-length = 100
select = [
    "E",    # pycodestyle errors
    "W",    # pycodestyle warnings
    "F",    # pyflakes
    "I",    # isort
    "B",    # flake8-bugbear
    "C4",   # flake8-comprehensions
    "UP",   # pyupgrade
    "S",    # flake8-bandit (security)
]
ignore = [
    "S101", # Use of assert — allowed in tests
    "B008", # Do not perform function calls in default arguments (FastAPI does this)
]

[tool.ruff.per-file-ignores]
"tests/**/*.py" = ["S", "D"]   # No security/docstring checks in tests

[tool.mypy]
python_version = "3.11"
strict = true
ignore_missing_imports = true
plugins = ["pydantic.mypy"]

[tool.coverage.report]
exclude_lines = [
    "pragma: no cover",
    "if TYPE_CHECKING:",
    "raise NotImplementedError",
    "@overload",
]

[build-system]
requires = ["poetry-core"]
build-backend = "poetry.core.masonry.api"
```

---

## Environment Variables (.env.example)

```bash
# ─── Application ─────────────────────────────────────────────────
APP_ENV=development            # development | staging | production
APP_NAME="HRMS"
APP_VERSION="1.0.0"
DEBUG=true
LOG_LEVEL=INFO
SECRET_KEY=change-me-to-a-long-random-string-in-production

# ─── Database ─────────────────────────────────────────────────────
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=hrms
POSTGRES_USER=hrms_user
POSTGRES_PASSWORD=hrms_password
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=0

# ─── Redis ────────────────────────────────────────────────────────
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=

# ─── JWT Configuration ────────────────────────────────────────────
JWT_SECRET_KEY=change-me-to-another-long-random-string
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=15
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# ─── Email ────────────────────────────────────────────────────────
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
EMAIL_FROM=noreply@yourhrms.com
EMAIL_FROM_NAME="HRMS System"

# ─── File Storage ─────────────────────────────────────────────────
STORAGE_BACKEND=local          # local | azure | s3
LOCAL_STORAGE_PATH=./uploads

# Azure Blob Storage (if STORAGE_BACKEND=azure)
AZURE_STORAGE_ACCOUNT_NAME=
AZURE_STORAGE_ACCOUNT_KEY=
AZURE_STORAGE_CONTAINER_NAME=hrms-documents

# ─── Celery ───────────────────────────────────────────────────────
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_RESULT_BACKEND=redis://localhost:6379/2

# ─── Security ─────────────────────────────────────────────────────
ALLOWED_HOSTS=["localhost", "127.0.0.1"]
CORS_ORIGINS=["http://localhost:3000", "http://localhost:8080"]
MAX_LOGIN_ATTEMPTS=5
ACCOUNT_LOCKOUT_MINUTES=30

# ─── Observability ────────────────────────────────────────────────
SENTRY_DSN=
OTEL_ENDPOINT=http://localhost:4317
PROMETHEUS_ENABLED=true
```

---

## Docker Compose (Development)

```yaml
# docker-compose.yml
version: "3.9"

services:
  api:
    build:
      context: .
      dockerfile: docker/Dockerfile.dev
    ports:
      - "8000:8000"
    volumes:
      - .:/app
      - ./uploads:/app/uploads
    environment:
      - APP_ENV=development
    env_file:
      - .env
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

  worker:
    build:
      context: .
      dockerfile: docker/Dockerfile.dev
    env_file:
      - .env
    depends_on:
      - redis
      - postgres
    command: celery -A app.tasks.celery_app worker --loglevel=info --concurrency=2

  flower:
    build:
      context: .
      dockerfile: docker/Dockerfile.dev
    ports:
      - "5555:5555"
    env_file:
      - .env
    depends_on:
      - redis
    command: celery -A app.tasks.celery_app flower --port=5555

  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: hrms
      POSTGRES_USER: hrms_user
      POSTGRES_PASSWORD: hrms_password
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U hrms_user -d hrms"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  # ─── Observability Stack ───────────────────────────────────────
  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./docker/prometheus.yml:/etc/prometheus/prometheus.yml
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'

  grafana:
    image: grafana/grafana:latest
    ports:
      - "3001:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - grafana_data:/var/lib/grafana
    depends_on:
      - prometheus

volumes:
  postgres_data:
  redis_data:
  grafana_data:
```

---

## Pre-commit Configuration

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-json
      - id: check-merge-conflict
      - id: check-added-large-files
        args: ['--maxkb=500']
      - id: detect-private-key          # Never commit secrets

  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.1.6
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.7.1
    hooks:
      - id: mypy
        additional_dependencies:
          - pydantic
          - types-passlib
```

---

## Makefile

```makefile
.PHONY: help dev test lint format migrate docker-up docker-down seed clean

# Default target
help:
	@echo "HRMS Development Commands"
	@echo "========================="
	@echo "  make dev          Start development server with hot reload"
	@echo "  make test         Run all tests with coverage"
	@echo "  make test-unit    Run unit tests only"
	@echo "  make test-int     Run integration tests only"
	@echo "  make lint         Run ruff + mypy"
	@echo "  make format       Auto-format code with ruff"
	@echo "  make migrate      Apply pending Alembic migrations"
	@echo "  make migration    Generate new Alembic migration"
	@echo "  make docker-up    Start all services with docker-compose"
	@echo "  make docker-down  Stop all services"
	@echo "  make seed         Seed database with initial data"
	@echo "  make clean        Remove .pyc, __pycache__, .coverage"

dev:
	uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload --log-level debug

test:
	pytest tests/ -v --cov=app --cov-report=term-missing --cov-report=html

test-unit:
	pytest tests/unit/ -v

test-int:
	pytest tests/integration/ -v

lint:
	ruff check app/ tests/
	mypy app/

format:
	ruff format app/ tests/
	ruff check app/ tests/ --fix

migrate:
	alembic upgrade head

migration:
	@read -p "Migration message: " msg; \
	alembic revision --autogenerate -m "$$msg"

docker-up:
	docker-compose up -d
	@echo "Services started. API: http://localhost:8000"
	@echo "Grafana: http://localhost:3001 (admin/admin)"
	@echo "Flower (Celery): http://localhost:5555"

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f api worker

seed:
	python -m app.scripts.seed

shell:
	ipython -i -c "from app.core.database import *; from app.models import *"

clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name ".pytest_cache" -delete
	find . -name ".coverage" -delete
	find . -name "htmlcov" -type d -exec rm -rf {} +
```

---

## Initial Setup — Step by Step

### 1. Initialize the repository

```bash
mkdir hrms && cd hrms
git init
git checkout -b main

# Create .gitignore
curl -o .gitignore https://www.toptal.com/developers/gitignore/api/python,jetbrains,vscode

# Add secrets to .gitignore
echo ".env" >> .gitignore
echo "uploads/" >> .gitignore
echo "htmlcov/" >> .gitignore
```

### 2. Set up Python environment

```bash
# Using pyenv (recommended)
pyenv install 3.11.7
pyenv local 3.11.7

# Install poetry
pip install poetry

# Install dependencies
poetry install

# Activate the virtual environment
poetry shell
```

### 3. Configure pre-commit

```bash
pre-commit install
pre-commit install --hook-type commit-msg
```

### 4. Set up environment

```bash
cp .env.example .env
# Edit .env with your local values
```

### 5. Start services

```bash
make docker-up
```

### 6. Run migrations

```bash
make migrate
```

### 7. Seed initial data

```bash
make seed
```

### 8. Verify setup

```bash
curl http://localhost:8000/health
# Expected: {"status": "healthy", "database": "connected", "redis": "connected"}
```

---

## Alembic Configuration

```ini
# alembic.ini
[alembic]
script_location = migrations
file_template = %%(year)d%%(month).2d%%(day).2d_%%(hour).2d%%(minute).2d_%%(rev)s_%%(slug)s
prepend_sys_path = .
sqlalchemy.url = postgresql+asyncpg://%(DB_USER)s:%(DB_PASSWORD)s@%(DB_HOST)s/%(DB_NAME)s

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

---

> **Why all this setup work?** Because this is what separates a junior developer from a mid-level one. Anyone can write a FastAPI endpoint. Not everyone knows how to set up a project that a team of 10 can work on safely, with automated quality gates, reproducible environments, and proper separation of concerns.
