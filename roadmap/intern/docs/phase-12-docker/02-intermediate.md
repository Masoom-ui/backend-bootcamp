# 🟡 Intermediate — Docker Compose & Multi-Container Apps

> **Difficulty:** Intermediate | **Time:** ~4 hours | **Prerequisites:** Phase 12 Easy completed

---

## Table of Contents

1. [What is Docker Compose?](#what-is-docker-compose)
2. [docker-compose.yml Structure](#structure)
3. [Complete FastAPI + PostgreSQL + Redis Stack](#complete-stack)
4. [Essential Compose Commands](#commands)
5. [Environment Variables](#env-vars)
6. [Production vs Development Overrides](#overrides)
7. [Debugging Multi-Container Issues](#debugging)
8. [Exercises](#exercises)

---

## 1. What is Docker Compose? {#what-is-docker-compose}

Docker Compose is a tool for defining and running **multi-container** Docker applications.

Without Compose, running a modern web stack requires running many `docker run` commands:

```bash
# Without Compose — manual chaos:
docker network create myapp-network

docker run -d \
  --name postgres \
  --network myapp-network \
  -e POSTGRES_DB=mydb \
  -e POSTGRES_USER=admin \
  -e POSTGRES_PASSWORD=secret \
  -v postgres_data:/var/lib/postgresql/data \
  postgres:16

docker run -d \
  --name redis \
  --network myapp-network \
  redis:7-alpine

docker run -d \
  --name fastapi \
  --network myapp-network \
  -p 8000:8000 \
  -e DATABASE_URL=postgresql://admin:secret@postgres/mydb \
  -e REDIS_URL=redis://redis:6379 \
  myapp:latest
```

This is fragile. If you restart your computer, you have to re-run all of this, in the right order.

With Compose:

```bash
# With Compose — one command:
docker compose up -d
```

Everything is defined in `docker-compose.yml` — services, networks, volumes, environment, health checks, dependencies. One file, one command, reproducible every time.

### When to Use Docker Compose

| Use Case | Docker Compose | Kubernetes |
|----------|----------------|-----------|
| Local development | ✅ Perfect | ❌ Too complex |
| Small production deployments (1–2 servers) | ✅ Good | ⚠️ Overkill |
| Large-scale production (many servers) | ❌ Not designed for this | ✅ Right tool |
| CI/CD integration testing | ✅ Excellent | ❌ Heavyweight |

---

## 2. docker-compose.yml Structure {#structure}

```yaml
# docker-compose.yml

# Top-level sections:
version: "3.9"        # Compose file format version

services:             # Your containers
  servicename:
    image: ...        # Use an existing image
    build: ...        # Or build from Dockerfile
    ports: ...        # Port mappings
    environment: ...  # Environment variables
    volumes: ...      # Mount points
    networks: ...     # Which networks to join
    depends_on: ...   # Start order dependencies
    healthcheck: ...  # Health check configuration
    restart: ...      # Restart policy

volumes:              # Named volumes (persistent storage)
  myvolume:

networks:             # Custom networks
  mynetwork:
    driver: bridge
```

### Services: `image` vs `build`

```yaml
services:
  # Option 1: Use a pre-built image from a registry
  redis:
    image: redis:7-alpine    # Pulled from Docker Hub

  # Option 2: Build from a Dockerfile in the current directory
  fastapi:
    build: .                 # Uses ./Dockerfile

  # Option 3: Build with specific options
  fastapi:
    build:
      context: .             # Build context directory
      dockerfile: Dockerfile.prod  # Which Dockerfile to use
      args:
        APP_VERSION: "1.0.0" # Build arguments
      target: final          # For multi-stage: which stage to use
```

---

## 3. Complete FastAPI + PostgreSQL + Redis Stack {#complete-stack}

This is the `docker-compose.yml` you'll use throughout this bootcamp:

```yaml
# docker-compose.yml
# ──────────────────────────────────────────────────────────────────────────────
# Complete development stack: FastAPI + PostgreSQL + Redis + pgAdmin
# ──────────────────────────────────────────────────────────────────────────────

version: "3.9"

services:

  # ── FastAPI Application ────────────────────────────────────────────────────
  app:
    build:
      context: .
      dockerfile: Dockerfile
      target: final              # Use the final stage of our multi-stage build
    container_name: fastapi-app
    ports:
      - "8000:8000"
    environment:
      # App configuration
      - APP_NAME=My FastAPI App
      - APP_VERSION=1.0.0
      - ENV=development
      - LOG_LEVEL=INFO

      # Database (host = postgres service name)
      - DATABASE_URL=postgresql+asyncpg://admin:${POSTGRES_PASSWORD:-secret}@postgres:5432/appdb

      # Redis (host = redis service name)
      - REDIS_URL=redis://redis:6379/0

      # Secrets (loaded from .env file)
      - SECRET_KEY=${SECRET_KEY:-changeme-in-production-please}
    volumes:
      # Hot reload: mount source code for development
      # Remove this in production!
      - ./app:/app/app:ro
    depends_on:
      postgres:
        condition: service_healthy  # Wait for postgres to be ready
      redis:
        condition: service_healthy  # Wait for redis to be ready
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health/live"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 15s            # Give the app time to start up
    restart: unless-stopped
    networks:
      - app-network
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "5"

  # ── PostgreSQL Database ────────────────────────────────────────────────────
  postgres:
    image: postgres:16-alpine
    container_name: postgres-db
    environment:
      POSTGRES_DB: appdb
      POSTGRES_USER: admin
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-secret}
      # Performance tuning for development
      POSTGRES_INITDB_ARGS: "--encoding=UTF8 --locale=en_US.UTF-8"
    volumes:
      # Named volume for persistent database storage
      - postgres_data:/var/lib/postgresql/data
      # SQL scripts to run on first init
      - ./scripts/db/init.sql:/docker-entrypoint-initdb.d/01-init.sql:ro
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U admin -d appdb"]
      interval: 10s
      timeout: 5s
      retries: 5
      start_period: 10s
    restart: unless-stopped
    networks:
      - app-network
    # Expose port for direct access (remove in production)
    ports:
      - "5432:5432"
    logging:
      driver: "json-file"
      options:
        max-size: "5m"
        max-file: "3"

  # ── Redis Cache ────────────────────────────────────────────────────────────
  redis:
    image: redis:7-alpine
    container_name: redis-cache
    command: >
      redis-server
      --appendonly yes
      --appendfsync everysec
      --maxmemory 256mb
      --maxmemory-policy allkeys-lru
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped
    networks:
      - app-network
    ports:
      - "6379:6379"   # Remove in production

  # ── pgAdmin (development only) ─────────────────────────────────────────────
  # A web UI for browsing and querying PostgreSQL
  pgadmin:
    image: dpage/pgadmin4:latest
    container_name: pgadmin
    environment:
      PGADMIN_DEFAULT_EMAIL: ${PGADMIN_EMAIL:-admin@example.com}
      PGADMIN_DEFAULT_PASSWORD: ${PGADMIN_PASSWORD:-pgadmin}
      PGADMIN_LISTEN_PORT: 5050
    ports:
      - "5050:5050"
    volumes:
      - pgadmin_data:/var/lib/pgadmin
    depends_on:
      - postgres
    restart: unless-stopped
    networks:
      - app-network
    profiles:
      - dev              # Only starts when: docker compose --profile dev up

# ── Named Volumes ──────────────────────────────────────────────────────────────
# Docker manages these — data survives container restarts and `docker compose down`
# Data is ONLY deleted by `docker compose down -v` or `docker volume rm`
volumes:
  postgres_data:
    name: myapp_postgres_data
  redis_data:
    name: myapp_redis_data
  pgadmin_data:
    name: myapp_pgadmin_data

# ── Networks ───────────────────────────────────────────────────────────────────
networks:
  app-network:
    name: myapp-network
    driver: bridge
```

### Understanding `depends_on` with Health Checks

Without health checks, `depends_on` only waits for the container to START, not for the service to be READY:

```yaml
# ❌ BAD: app starts as soon as postgres container starts
# But postgres takes 3-5 seconds to be ready for connections
depends_on:
  - postgres

# ✅ GOOD: app waits until postgres health check passes
depends_on:
  postgres:
    condition: service_healthy  # Waits for healthcheck: to pass
  redis:
    condition: service_healthy
```

Conditions:
- `service_started` — container has started (default)
- `service_healthy` — health check is passing
- `service_completed_successfully` — container exited with code 0 (for init containers)

### Named Volumes Explained

```
Named volume: postgres_data
    │
    ├── Managed by Docker (stored in /var/lib/docker/volumes/ on Linux)
    ├── Survives: docker compose down, container restart, container removal
    └── Destroyed by: docker compose down -v, docker volume rm myapp_postgres_data
```

```bash
# List all volumes
docker volume ls

# Inspect a volume (find its path on host)
docker volume inspect myapp_postgres_data

# Backup a volume
docker run --rm \
  -v myapp_postgres_data:/data:ro \
  -v $(pwd):/backup \
  alpine tar czf /backup/postgres-backup.tar.gz /data
```

---

## 4. Essential Compose Commands {#commands}

```bash
# ── Starting and Stopping ──────────────────────────────────────────────────────

# Start all services in the background
docker compose up -d

# Start only specific services
docker compose up -d postgres redis

# Start with profiles (include pgadmin)
docker compose --profile dev up -d

# Rebuild images and start (when you change Dockerfile or code)
docker compose up -d --build

# Stop containers (preserves data volumes)
docker compose down

# Stop and REMOVE volumes (destroys all database data!)
docker compose down -v

# Restart a specific service
docker compose restart app

# ── Viewing Status and Logs ────────────────────────────────────────────────────

# Show running services
docker compose ps
# NAME           IMAGE            COMMAND            SERVICE   STATUS    PORTS
# fastapi-app    myapp:latest     "uvicorn ..."      app       running   0.0.0.0:8000->8000
# postgres-db    postgres:16      "docker-entryp..." postgres  healthy
# redis-cache    redis:7-alpine   "redis-server ..." redis     healthy

# Show ALL services (including stopped)
docker compose ps -a

# Follow logs for all services
docker compose logs -f

# Follow logs for specific service
docker compose logs -f app

# Show last 100 lines for app
docker compose logs --tail 100 app

# ── Executing Commands ────────────────────────────────────────────────────────

# Get a shell in the app container
docker compose exec app bash

# Run database migrations
docker compose exec app alembic upgrade head

# Access PostgreSQL interactive shell
docker compose exec postgres psql -U admin -d appdb

# Access Redis CLI
docker compose exec redis redis-cli

# Run a one-off command (starts a new container, runs, then exits)
docker compose run --rm app python -c "from app.main import app; print('OK')"
docker compose run --rm app pytest tests/

# ── Building ──────────────────────────────────────────────────────────────────

# Build all services
docker compose build

# Build specific service
docker compose build app

# Build without cache
docker compose build --no-cache app

# ── Scaling ───────────────────────────────────────────────────────────────────

# Run 3 instances of the app service (requires load balancer)
docker compose up -d --scale app=3
```

### Real Terminal Session

```bash
$ docker compose up -d
[+] Running 4/4
 ✔ Network myapp-network    Created
 ✔ Container postgres-db    Healthy
 ✔ Container redis-cache    Healthy
 ✔ Container fastapi-app    Started

$ docker compose ps
NAME           SERVICE   STATUS          PORTS
fastapi-app    app       running         0.0.0.0:8000->8000/tcp
postgres-db    postgres  running(healthy) 0.0.0.0:5432->5432/tcp
redis-cache    redis     running(healthy) 0.0.0.0:6379->6379/tcp

$ curl http://localhost:8000/health
{"status": "ok", "service": "My FastAPI App", "version": "1.0.0"}

$ docker compose logs -f app
fastapi-app  | INFO:     Started server process [1]
fastapi-app  | INFO:     Waiting for application startup.
fastapi-app  | INFO:     Application startup complete.
fastapi-app  | INFO:     127.0.0.1:45678 - "GET /health HTTP/1.1" 200 OK
^C

$ docker compose down
[+] Running 3/3
 ✔ Container fastapi-app  Removed
 ✔ Container redis-cache  Removed
 ✔ Container postgres-db  Removed
 ✔ Network myapp-network  Removed
```

---

## 5. Environment Variables {#env-vars}

### The .env File

Docker Compose automatically reads `.env` from the same directory as `docker-compose.yml`. Variables in `.env` are available as `${VARIABLE_NAME}` substitutions in the Compose file.

```bash
# .env (local development — NEVER commit to Git!)
POSTGRES_PASSWORD=my-super-secret-password
SECRET_KEY=dev-secret-key-not-for-production-12345
PGADMIN_EMAIL=admin@mycompany.com
PGADMIN_PASSWORD=pgadmin-password
```

```yaml
# docker-compose.yml uses ${VARIABLE}
environment:
  POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-default-fallback}
  #                  ^ env var      ^ default if not set
```

```bash
# .env.example (COMMIT THIS — shows what variables are needed, with fake values)
POSTGRES_PASSWORD=change-me
SECRET_KEY=generate-with-openssl-rand-hex-32
PGADMIN_EMAIL=admin@example.com
PGADMIN_PASSWORD=change-me
```

**.gitignore should contain:**
```
.env
.env.local
.env.production
# But NOT .env.example
```

### Passing Environment Variables

```yaml
# Method 1: Inline values (plain text, fine for non-secrets)
environment:
  - LOG_LEVEL=INFO
  - APP_NAME=My App

# Method 2: Reference from .env or shell
environment:
  - POSTGRES_PASSWORD=${POSTGRES_PASSWORD}

# Method 3: env_file (load an entire file)
env_file:
  - .env
  - .env.local  # Overrides for local development

# Method 4: Pass from shell (docker compose reads your shell environment)
$ export SECRET_KEY="my-secret"
$ docker compose up -d
# SECRET_KEY is now available inside the container
```

### Secrets in Docker Compose

For production-grade secret management, Docker Compose supports secrets:

```yaml
# docker-compose.yml
services:
  app:
    secrets:
      - db_password
      - secret_key

secrets:
  db_password:
    file: ./secrets/db_password.txt  # Or use: external: true for Docker Swarm
  secret_key:
    file: ./secrets/secret_key.txt
```

Secrets are mounted as files at `/run/secrets/secret_name` inside the container:

```python
# In your FastAPI app
import pathlib

def get_db_password() -> str:
    secret_path = pathlib.Path("/run/secrets/db_password")
    if secret_path.exists():
        return secret_path.read_text().strip()
    return os.getenv("POSTGRES_PASSWORD", "")  # Fallback for dev
```

---

## 6. Production vs Development Overrides {#overrides}

Compose supports **override files** that merge on top of the base `docker-compose.yml`.

### Base Configuration (`docker-compose.yml`)
Contains settings common to all environments.

### Development Override (`docker-compose.override.yml`)
Automatically loaded by `docker compose up` — no flag needed.

```yaml
# docker-compose.override.yml  (automatically loaded in development)
version: "3.9"

services:
  app:
    build:
      target: final
    environment:
      - ENV=development
      - LOG_LEVEL=DEBUG
    volumes:
      # Hot reload in development — mount source code
      - ./app:/app/app
    command: >
      uvicorn app.main:app
      --host 0.0.0.0
      --port 8000
      --reload            # Auto-reload on code changes
      --reload-dir /app/app

  # Expose database ports for direct access in development
  postgres:
    ports:
      - "5432:5432"
  redis:
    ports:
      - "6379:6379"
```

### Production Override (`docker-compose.prod.yml`)

```yaml
# docker-compose.prod.yml (used in production)
version: "3.9"

services:
  app:
    # Use pre-built image from registry instead of building
    image: ghcr.io/myorg/myapp:${APP_VERSION:-latest}
    environment:
      - ENV=production
      - LOG_LEVEL=INFO
    # No code mounts in production
    volumes: []
    # Production start command
    command: >
      gunicorn app.main:app
      --workers 4
      --worker-class uvicorn.workers.UvicornWorker
      --bind 0.0.0.0:8000
      --timeout 120
      --access-logfile -
    deploy:
      resources:
        limits:
          cpus: "2.0"
          memory: 1G
        reservations:
          cpus: "0.5"
          memory: 256M
    restart: always   # Always restart (not just unless-stopped)

  postgres:
    ports: []         # Don't expose in production!
    restart: always

  redis:
    ports: []         # Don't expose in production!
    restart: always
```

### Using Override Files

```bash
# Development (uses docker-compose.yml + docker-compose.override.yml)
docker compose up -d

# Production (uses docker-compose.yml + docker-compose.prod.yml)
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# CI/CD (build and test only)
docker compose -f docker-compose.yml -f docker-compose.ci.yml run --rm test
```

---

## 7. Debugging Multi-Container Issues {#debugging}

### Container Won't Start

```bash
# Check logs for the failing container
docker compose logs app

# Check all logs with timestamps
docker compose logs -t

# Inspect the container's exit code
docker compose ps -a
# STATUS: exited (1) → non-zero exit = error
```

### Container Restarts Repeatedly

```bash
# See events (restart loop)
docker events --filter container=fastapi-app

# Check restart count
docker inspect fastapi-app | python -m json.tool | grep -A3 RestartCount
```

### "Connection refused" to Database

```bash
# Is postgres actually healthy?
docker compose ps postgres
# STATUS: running (healthy) → good
# STATUS: starting → wait more
# STATUS: unhealthy → check postgres logs

# Run the healthcheck manually
docker compose exec postgres pg_isready -U admin -d appdb
# /var/run/postgresql:5432 - accepting connections

# Try connecting from the app container
docker compose exec app python -c "
import asyncio
import asyncpg

async def test():
    conn = await asyncpg.connect('postgresql://admin:secret@postgres:5432/appdb')
    result = await conn.fetchval('SELECT 1')
    print('DB connection OK, result:', result)
    await conn.close()

asyncio.run(test())
"
```

### Checking Network Connectivity

```bash
# Enter app container and try to reach postgres
docker compose exec app bash

# Inside container:
$ apt-get install -y netcat-openbsd  # or use: python -c "import socket..."
$ nc -zv postgres 5432
# Connection to postgres (172.18.0.2) 5432 port [tcp/postgresql] succeeded!
$ exit

# Check which network the containers are on
docker network inspect myapp-network
```

---

## 8. Exercises {#exercises}

### Exercise 1 — First Compose
Create a `docker-compose.yml` with just FastAPI + Redis. Start it and verify both services are healthy.

### Exercise 2 — Add PostgreSQL
Add PostgreSQL to your Compose file with:
- Named volume for data persistence
- Health check
- `depends_on` with `condition: service_healthy` in the app service

Verify the database persists after `docker compose down && docker compose up -d`.

### Exercise 3 — Environment Variables
Create a `.env` file with database credentials. Use `${VARIABLE}` references in `docker-compose.yml`. Verify the app connects to the database.

### Exercise 4 — .env.example
Create `.env.example` with placeholder values. Add `.env` to `.gitignore`. Verify that `git status` does not show `.env`.

### Exercise 5 — Dev Override
Create `docker-compose.override.yml` that adds `--reload` to the uvicorn command. Change a line of code in your FastAPI app and verify it reloads automatically without rebuilding.

### Exercise 6 — Production Override
Create `docker-compose.prod.yml` that removes exposed database ports and uses gunicorn. Run it with:
```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```
Verify you can no longer connect directly to `localhost:5432`.

---

## Summary

| Concept | Key Takeaway |
|---------|-------------|
| `docker compose up -d` | Start all services in background |
| `depends_on` + `condition: service_healthy` | Wait for DB/Redis to be ready before starting app |
| Named volumes | Data persists across `docker compose down` restarts |
| `.env` file | Store local secrets, never commit to Git |
| Override files | Separate dev and prod concerns cleanly |
| `docker compose exec` | Debug by running commands inside running containers |

---

> **Next:** [03-advanced.md — CI/CD Pipeline](./03-advanced.md)
