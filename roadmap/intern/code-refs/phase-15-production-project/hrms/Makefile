# HRMS Developer Makefile
# Run 'make help' to see all available commands

.PHONY: help dev dev-reload test test-unit test-int test-cov lint format \
        typecheck migrate migration migrate-down migration-history \
        docker-up docker-down docker-logs docker-build \
        seed shell clean worker flower

# ─── Shell & environment ───────────────────────────────────────────────────────

SHELL := /bin/bash
PYTHON := poetry run python
PYTEST := poetry run pytest
RUFF   := poetry run ruff
MYPY   := poetry run mypy
ALEMBIC := poetry run alembic

# ─── Help ─────────────────────────────────────────────────────────────────────

help:
	@echo ""
	@echo "  HRMS — Developer Commands"
	@echo "  ========================="
	@echo ""
	@echo "  Development"
	@echo "    make dev            Start API server with hot reload (port 8000)"
	@echo "    make worker         Start Celery worker"
	@echo "    make flower         Start Celery task monitor (port 5555)"
	@echo "    make shell          Open Python REPL with app context"
	@echo ""
	@echo "  Testing"
	@echo "    make test           Run all tests with coverage (requires 80%)"
	@echo "    make test-unit      Run unit tests only (fast)"
	@echo "    make test-int       Run integration tests only"
	@echo "    make test-cov       Open HTML coverage report in browser"
	@echo ""
	@echo "  Code Quality"
	@echo "    make lint           Check code with ruff + mypy"
	@echo "    make format         Auto-format code with ruff"
	@echo "    make typecheck      Run mypy type checker only"
	@echo ""
	@echo "  Database"
	@echo "    make migrate        Apply all pending migrations"
	@echo "    make migration      Generate new migration (prompts for message)"
	@echo "    make migrate-down   Roll back last migration"
	@echo "    make migration-history  Show migration history"
	@echo ""
	@echo "  Docker"
	@echo "    make docker-up      Start all services (API, DB, Redis, monitoring)"
	@echo "    make docker-down    Stop all services"
	@echo "    make docker-logs    Tail API + worker logs"
	@echo "    make docker-build   Rebuild Docker images"
	@echo ""
	@echo "  Utilities"
	@echo "    make seed           Seed database with initial data"
	@echo "    make clean          Remove build artifacts and cache files"
	@echo ""

# ─── Development ──────────────────────────────────────────────────────────────

dev:
	@echo "Starting HRMS API server on http://localhost:8000"
	@echo "Swagger UI: http://localhost:8000/docs"
	uvicorn app.main:app \
		--host 0.0.0.0 \
		--port 8000 \
		--reload \
		--reload-dir app \
		--log-level debug

dev-reload: dev   # Alias

worker:
	@echo "Starting Celery worker..."
	$(PYTHON) -m celery -A app.tasks.celery_app worker \
		--loglevel=info \
		--concurrency=2 \
		--autoscale=4,2

flower:
	@echo "Starting Flower at http://localhost:5555"
	$(PYTHON) -m celery -A app.tasks.celery_app flower \
		--port=5555 \
		--broker_api=redis://localhost:6379/1

shell:
	@echo "Opening IPython with app context..."
	$(PYTHON) -c "\
from app.core.database import *; \
from app.models import *; \
from app.core.config import get_settings; \
settings = get_settings(); \
print('HRMS shell. Available: Base, User, Department, LeaveRequest, settings'); \
import IPython; IPython.embed()"

# ─── Testing ──────────────────────────────────────────────────────────────────

test:
	@echo "Running full test suite with coverage..."
	$(PYTEST) tests/ -v \
		--cov=app \
		--cov-report=term-missing \
		--cov-report=html:htmlcov \
		--cov-report=xml:coverage.xml \
		--cov-fail-under=80

test-unit:
	@echo "Running unit tests..."
	$(PYTEST) tests/unit/ -v --tb=short

test-int:
	@echo "Running integration tests..."
	$(PYTEST) tests/integration/ -v --tb=short

test-cov:
	@echo "Opening coverage report..."
	@make test 2>&1 | tail -5
	@python -c "import webbrowser; webbrowser.open('htmlcov/index.html')"

test-watch:
	@echo "Running tests in watch mode (requires pytest-watch)..."
	poetry run ptw tests/ -- -v --tb=short

# ─── Code Quality ─────────────────────────────────────────────────────────────

lint: ruff-check typecheck
	@echo "All checks passed!"

ruff-check:
	@echo "Running ruff linter..."
	$(RUFF) check app/ tests/
	@echo "Running ruff format check..."
	$(RUFF) format --check app/ tests/

format:
	@echo "Auto-formatting code..."
	$(RUFF) format app/ tests/
	$(RUFF) check app/ tests/ --fix
	@echo "Formatting complete."

typecheck:
	@echo "Running mypy type checker..."
	$(MYPY) app/

# ─── Database Migrations ──────────────────────────────────────────────────────

migrate:
	@echo "Applying all pending migrations..."
	$(ALEMBIC) upgrade head
	@echo "Migrations complete."

migration:
	@read -p "Migration message: " msg; \
	$(ALEMBIC) revision --autogenerate -m "$$msg"
	@echo "Migration file created in migrations/versions/"

migrate-down:
	@echo "Rolling back last migration..."
	$(ALEMBIC) downgrade -1

migrate-base:
	@echo "Rolling back ALL migrations (WARNING: destructive)..."
	@read -p "Are you sure? (yes/no): " confirm; \
	if [ "$$confirm" = "yes" ]; then $(ALEMBIC) downgrade base; fi

migration-history:
	$(ALEMBIC) history --verbose

migration-current:
	$(ALEMBIC) current

# ─── Docker ───────────────────────────────────────────────────────────────────

docker-up:
	@echo "Starting all services..."
	docker-compose up -d
	@echo ""
	@echo "  Services running:"
	@echo "    API:           http://localhost:8000"
	@echo "    API Docs:      http://localhost:8000/docs"
	@echo "    Grafana:       http://localhost:3001  (admin/admin)"
	@echo "    Prometheus:    http://localhost:9090"
	@echo "    Flower:        http://localhost:5555"
	@echo ""
	@echo "  Run 'make docker-logs' to follow logs"

docker-down:
	@echo "Stopping all services..."
	docker-compose down

docker-down-v:
	@echo "Stopping all services and removing volumes (WARNING: data loss)..."
	@read -p "Are you sure? This deletes all data. (yes/no): " confirm; \
	if [ "$$confirm" = "yes" ]; then docker-compose down -v; fi

docker-logs:
	docker-compose logs -f api worker

docker-build:
	@echo "Rebuilding Docker images..."
	docker-compose build --no-cache api worker

docker-ps:
	docker-compose ps

docker-exec:
	@echo "Opening shell in API container..."
	docker-compose exec api bash

# ─── Utilities ────────────────────────────────────────────────────────────────

seed:
	@echo "Seeding database with initial data..."
	$(PYTHON) -m app.scripts.seed
	@echo "Seeding complete."

seed-demo:
	@echo "Seeding database with demo data..."
	$(PYTHON) -m app.scripts.seed_demo
	@echo "Demo data seeded."

clean:
	@echo "Cleaning build artifacts..."
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name ".pytest_cache" -delete
	find . -type d -name ".mypy_cache" -delete
	find . -type d -name ".ruff_cache" -delete
	find . -name ".coverage" -delete
	find . -name "coverage.xml" -delete
	rm -rf htmlcov/
	@echo "Clean complete."

# Check that required environment variables are set
check-env:
	@test -f .env || (echo "ERROR: .env file not found. Run: cp .env.example .env" && exit 1)
	@echo ".env file found."
	@$(PYTHON) -c "from app.core.config import get_settings; s = get_settings(); print(f'Environment: {s.app_env}')"

# Install pre-commit hooks
install-hooks:
	poetry run pre-commit install
	poetry run pre-commit install --hook-type commit-msg
	@echo "Pre-commit hooks installed."

# Run pre-commit on all files
pre-commit:
	poetry run pre-commit run --all-files
