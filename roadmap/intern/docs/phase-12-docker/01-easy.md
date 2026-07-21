# 🟢 Easy — Docker Fundamentals

> **Difficulty:** Beginner | **Time:** ~3 hours | **Prerequisites:** Docker Desktop installed

---

## Table of Contents

1. [What is Docker?](#what-is-docker)
2. [Core Concepts](#core-concepts)
3. [Installing Docker](#installing-docker)
4. [Essential Docker Commands](#essential-commands)
5. [Your First Dockerfile for FastAPI](#first-dockerfile)
6. [Multi-Stage Builds](#multi-stage)
7. [.dockerignore](#dockerignore)
8. [Building and Running](#building-and-running)
9. [Debugging Containers](#debugging)
10. [Exercises](#exercises)

---

## 1. What is Docker? {#what-is-docker}

Docker packages your application and **everything it needs** — the runtime, system libraries, configuration, and code — into a single portable unit called a **container**.

Think of it like this:

> **Without Docker:** You ship your app's source code and hope the server has the right Python version, the right OS libraries, and all the right packages installed.
>
> **With Docker:** You ship a complete, self-contained environment. It runs the same way everywhere.

A classic developer experience:

```
Developer builds FastAPI app on macOS, Python 3.11.4, pydantic 2.5.0
          ↓
Deploys to Ubuntu 20.04 server with Python 3.9, pydantic 1.x
          ↓
💥 Everything breaks
```

With Docker, the server doesn't need Python installed at all. The container has everything:

```
Container = Python 3.11.4 + pydantic 2.5.0 + your code + all libraries
          ↓
Runs on Ubuntu 20.04 server with no Python installed
          ↓
✅ Works exactly the same as your MacBook
```

---

## 2. Core Concepts {#core-concepts}

### Image — The Blueprint

A Docker image is a read-only template that contains:
- The base OS layer (e.g., Ubuntu, Alpine Linux, Debian)
- Your runtime (Python, Node.js, Java)
- Your application code
- All dependencies

**Analogy:** An image is like a **class** in programming. It defines the blueprint.

```bash
# Images you might use:
python:3.11-slim     # Python 3.11 on slim Debian
python:3.11-alpine   # Python 3.11 on tiny Alpine Linux
node:20-alpine       # Node.js 20 on Alpine
postgres:16          # PostgreSQL 16
redis:7-alpine       # Redis 7 on Alpine
nginx:1.25-alpine    # Nginx on Alpine
```

### Container — The Running Instance

A container is a **running instance of an image**. You can run many containers from one image.

**Analogy:** A container is like an **object** instantiated from a class.

```bash
# Same image, 3 containers:
docker run -p 8001:8000 myapp:latest
docker run -p 8002:8000 myapp:latest
docker run -p 8003:8000 myapp:latest
# All running the same image, isolated from each other
```

### Dockerfile — Build Instructions

A `Dockerfile` is a text file containing instructions to build a Docker image. Each instruction creates a new **layer**.

```dockerfile
FROM python:3.11-slim       # Start from this base image
WORKDIR /app                # Set working directory
COPY requirements.txt .     # Copy dependency file
RUN pip install -r requirements.txt  # Install dependencies
COPY . .                    # Copy application code
CMD ["python", "main.py"]   # Default command to run
```

### Registry — Image Storage

A registry is where Docker images are stored and shared.

| Registry | URL | Use Case |
|----------|-----|---------|
| Docker Hub | `docker.io` | Default public registry |
| GitHub Container Registry | `ghcr.io` | Free with GitHub |
| AWS ECR | `*.dkr.ecr.*.amazonaws.com` | AWS deployments |
| Google Artifact Registry | `*.pkg.dev` | GCP deployments |
| Azure Container Registry | `*.azurecr.io` | Azure deployments |

```bash
# Pull from Docker Hub (default)
docker pull python:3.11-slim

# Pull from GHCR
docker pull ghcr.io/myorg/myapp:latest

# Push to Docker Hub
docker tag myapp:latest myusername/myapp:latest
docker push myusername/myapp:latest
```

### Volume — Persistent Storage

Containers are ephemeral — data written inside is lost when the container stops. **Volumes** provide persistent storage that survives container restarts.

```bash
# Named volume (managed by Docker, persists across restarts)
docker run -v postgres_data:/var/lib/postgresql/data postgres:16

# Bind mount (maps a host directory into the container — great for dev)
docker run -v $(pwd)/app:/app myapp:latest
```

### Network — Container Communication

By default, containers are isolated. Networks let them communicate.

```bash
# Create a network
docker network create my-app-network

# Connect containers to the same network
docker run --network my-app-network --name db postgres:16
docker run --network my-app-network --name app myapp:latest
# Now "app" can reach "db" by hostname "db"
```

---

## 3. Installing Docker {#installing-docker}

### macOS / Windows
Download **Docker Desktop** from [docker.com/products/docker-desktop](https://www.docker.com/products/docker-desktop/)

This includes:
- Docker Engine
- Docker Compose
- Docker CLI
- A GUI for managing containers

### Linux (Ubuntu)

```bash
# Update package index
sudo apt-get update

# Install prerequisites
sudo apt-get install -y ca-certificates curl gnupg

# Add Docker's official GPG key
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | \
  sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg

# Add Docker repository
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] \
  https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# Install Docker
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

# Add your user to docker group (avoid needing sudo)
sudo usermod -aG docker $USER
newgrp docker

# Verify
docker run hello-world
```

### Verify Installation

```bash
$ docker --version
Docker version 24.0.6, build ed223bc

$ docker compose version
Docker Compose version v2.23.0

$ docker run hello-world

Hello from Docker!
This message shows that your installation appears to be working correctly.
```

---

## 4. Essential Docker Commands {#essential-commands}

### Building Images

```bash
# Build an image from a Dockerfile in the current directory
docker build -t myapp:latest .

# Build with a specific Dockerfile
docker build -f Dockerfile.prod -t myapp:prod .

# Build with build arguments
docker build --build-arg APP_VERSION=1.2.3 -t myapp:1.2.3 .

# Build without cache (force fresh rebuild)
docker build --no-cache -t myapp:latest .

# List all local images
docker images
# REPOSITORY   TAG       IMAGE ID       CREATED        SIZE
# myapp        latest    abc123def456   2 minutes ago   245MB
# python       3.11-slim def456ghi789   2 weeks ago     130MB
```

### Running Containers

```bash
# Run a container (foreground, stops when Ctrl+C)
docker run myapp:latest

# Run detached (background)
docker run -d myapp:latest

# Run with port mapping (host:container)
docker run -d -p 8000:8000 myapp:latest

# Run with a name
docker run -d -p 8000:8000 --name my-fastapi myapp:latest

# Run with environment variables
docker run -d -p 8000:8000 \
  -e DATABASE_URL=postgresql://user:pass@db/mydb \
  -e LOG_LEVEL=INFO \
  myapp:latest

# Run with a .env file
docker run -d --env-file .env -p 8000:8000 myapp:latest

# Run with a volume mount (persist data or mount code for dev)
docker run -d \
  -p 8000:8000 \
  -v $(pwd):/app \         # Mount current dir into container
  myapp:latest

# Run and get a shell (great for debugging)
docker run -it myapp:latest bash
docker run -it python:3.11-slim python  # Interactive Python REPL
```

### Managing Running Containers

```bash
# List running containers
docker ps
# CONTAINER ID   IMAGE          COMMAND        CREATED        STATUS        PORTS                    NAMES
# a1b2c3d4e5f6   myapp:latest   "uvicorn..."   2 minutes ago  Up 2 minutes  0.0.0.0:8000->8000/tcp   my-fastapi

# List ALL containers (including stopped)
docker ps -a

# View container logs
docker logs my-fastapi

# Follow logs in real time (like tail -f)
docker logs -f my-fastapi

# Show last 50 lines
docker logs --tail 50 my-fastapi

# Execute a command in a running container
docker exec my-fastapi ls /app
docker exec my-fastapi cat /app/main.py

# Get an interactive shell in a running container
docker exec -it my-fastapi bash

# Stop a container (SIGTERM, then SIGKILL after 10 seconds)
docker stop my-fastapi

# Kill immediately (SIGKILL)
docker kill my-fastapi

# Remove a stopped container
docker rm my-fastapi

# Stop and remove in one line
docker rm -f my-fastapi

# View resource usage (CPU, memory, network)
docker stats my-fastapi

# Inspect full container details (JSON)
docker inspect my-fastapi

# Copy files to/from a container
docker cp my-fastapi:/app/logs/app.log ./local-app.log
docker cp ./new-config.json my-fastapi:/app/config.json
```

### Cleanup Commands

```bash
# Remove all stopped containers
docker container prune

# Remove unused images
docker image prune

# Remove everything unused (containers, images, networks, build cache)
docker system prune

# Nuclear option — removes EVERYTHING including volumes
docker system prune --volumes -a

# Check disk usage
docker system df
# TYPE            TOTAL     ACTIVE    SIZE      RECLAIMABLE
# Images          12        4         2.5GB     1.8GB (72%)
# Containers      5         2         45MB      30MB (66%)
# Local Volumes   3         2         4.2GB     1.1GB (26%)
# Build Cache     0         0         0B        0B
```

---

## 5. Your First Dockerfile for FastAPI {#first-dockerfile}

### Anatomy of a Dockerfile

Every instruction in a Dockerfile creates a new layer. Layers are cached — if a layer hasn't changed, Docker reuses it. **Layer ordering matters:** put things that change rarely near the top, things that change often near the bottom.

```dockerfile
# WRONG: Copy code before installing deps — cache busted on every code change
FROM python:3.11-slim
WORKDIR /app
COPY . .                          # ← Code changes every time
RUN pip install -r requirements.txt  # ← Must reinstall every time (slow!)
CMD ["uvicorn", "main:app"]
```

```dockerfile
# RIGHT: Install deps first, then copy code
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .           # ← Rarely changes
RUN pip install -r requirements.txt  # ← Only reruns when requirements.txt changes
COPY . .                          # ← Code changes often — but cache for pip is preserved
CMD ["uvicorn", "main:app"]
```

### Complete FastAPI Dockerfile (Single Stage)

```dockerfile
# syntax=docker/dockerfile:1
# Single-stage Dockerfile for development or simple deployments

FROM python:3.11-slim

# Install system packages needed by some Python libraries
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \          
    curl \              
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Set Python environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \  
    PYTHONUNBUFFERED=1 \         
    PYTHONPATH=/app

# Upgrade pip and install dependencies
# Do this BEFORE copying your code — maximizes Docker cache usage
COPY requirements.txt .
RUN pip install --upgrade pip --no-cache-dir && \
    pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY . .

# Expose the port FastAPI will listen on
EXPOSE 8000

# Health check — Docker will monitor the container's health
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Default command — can be overridden in docker-compose.yml
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Dockerfile Instructions Reference

| Instruction | Purpose | Example |
|-------------|---------|---------|
| `FROM` | Base image | `FROM python:3.11-slim` |
| `WORKDIR` | Set working directory | `WORKDIR /app` |
| `COPY` | Copy files | `COPY requirements.txt .` |
| `ADD` | Copy + unpack tar, supports URLs | `ADD app.tar.gz /app` |
| `RUN` | Execute during build | `RUN pip install -r requirements.txt` |
| `ENV` | Set environment variable | `ENV PYTHONUNBUFFERED=1` |
| `ARG` | Build-time variable | `ARG APP_VERSION=1.0.0` |
| `EXPOSE` | Document port (informational) | `EXPOSE 8000` |
| `HEALTHCHECK` | Configure health check | `HEALTHCHECK CMD curl -f http://localhost:8000/health` |
| `USER` | Switch to non-root user | `USER appuser` |
| `CMD` | Default run command | `CMD ["uvicorn", "main:app"]` |
| `ENTRYPOINT` | Fixed run command | `ENTRYPOINT ["gunicorn"]` |
| `VOLUME` | Declare mount point | `VOLUME ["/app/logs"]` |
| `LABEL` | Add metadata | `LABEL version="1.0.0"` |

### IMPORTANT: Non-Root User

Running containers as root is a security risk. Always create and use a non-root user:

```dockerfile
# Create a non-root user
RUN groupadd --gid 1000 appgroup && \
    useradd --uid 1000 --gid appgroup --shell /bin/bash --create-home appuser

# Switch to non-root user AFTER installing packages
USER appuser

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## 6. Multi-Stage Builds {#multi-stage}

### The Problem: Fat Images

A naive Dockerfile might produce a 1 GB image because it includes:
- Build tools (gcc, build-essential) — only needed during `pip install`
- Development dependencies (pytest, mypy, black)
- Build cache artifacts

But in production you only need the runtime.

### Multi-Stage Solution

Multi-stage builds use multiple `FROM` instructions. Each stage starts fresh. You only copy what you need from one stage to the next.

```
Stage 1: builder    Stage 2: final
────────────────    ───────────────────────────────────
python:3.11-slim    python:3.11-slim
apt-get: gcc etc.   (no build tools)
pip install         python packages from /venv (copied from stage 1)
                    your app code
                    non-root user
                    
Image size: ~800 MB   Image size: ~180 MB  ← 78% smaller!
```

### Complete Multi-Stage Dockerfile

```dockerfile
# syntax=docker/dockerfile:1
# ──────────────────────────────────────────────────────────────────────────────
# Stage 1: builder
# Install all dependencies into a virtual environment.
# This stage has build tools and is discarded after Stage 2 copies the venv.
# ──────────────────────────────────────────────────────────────────────────────
FROM python:3.11-slim AS builder

# Install build dependencies (needed to compile some Python packages)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Create a virtual environment inside the container
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy and install dependencies
COPY requirements.txt .
RUN pip install --upgrade pip --no-cache-dir && \
    pip install --no-cache-dir -r requirements.txt

# ──────────────────────────────────────────────────────────────────────────────
# Stage 2: final (production image)
# Starts from a clean base — no build tools, no build cache.
# Only copies the virtual environment from the builder stage.
# ──────────────────────────────────────────────────────────────────────────────
FROM python:3.11-slim AS final

# Install only runtime system dependencies (not build tools)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \       # PostgreSQL client library (runtime only)
    curl \         # For health check
    && rm -rf /var/lib/apt/lists/*

# Create a non-root user for security
RUN groupadd --gid 1000 appgroup && \
    useradd --uid 1000 --gid appgroup --shell /bin/bash --create-home appuser

WORKDIR /app

# Copy virtual environment from builder (contains all Python packages)
COPY --from=builder /opt/venv /opt/venv

# Copy application source code
COPY --chown=appuser:appgroup . .

# Set Python environment
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

# Add image metadata
LABEL maintainer="your-team@company.com" \
      version="1.0.0" \
      description="FastAPI application"

# Switch to non-root user
USER appuser

# Expose the application port
EXPOSE 8000

# Health check — Docker monitors this
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8000/health/live || exit 1

# Default start command
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
```

### Build and Compare Sizes

```bash
# Build single-stage image
docker build -f Dockerfile.simple -t myapp:single .
# Size: ~780 MB

# Build multi-stage image
docker build -f Dockerfile -t myapp:multi .
# Size: ~180 MB

docker images
# REPOSITORY   TAG      IMAGE ID       SIZE
# myapp        multi    abc123         180MB  ← 78% smaller!
# myapp        single   def456         780MB
```

---

## 7. .dockerignore {#dockerignore}

Just like `.gitignore`, a `.dockerignore` file tells Docker what NOT to copy into the image. Without it, `COPY . .` copies everything — including things you definitely don't want:

```
.git/                ← 500 MB of git history
.venv/               ← Local virtual env (wrong Python version, different OS)
node_modules/        ← If you have a frontend
__pycache__/         ← Compiled Python bytecode (wrong paths)
*.pyc                ← Compiled bytecode
.env                 ← Your local secrets! NEVER in the image!
.env.local
*.log                ← Local log files
.DS_Store            ← macOS junk
tests/               ← Test files (not needed in production)
docs/                ← Documentation
```

### Your `.dockerignore`

```
# Version control
.git
.gitignore

# Python artifacts
__pycache__
*.py[cod]
*$py.class
*.so
.Python
build/
dist/
*.egg-info/
.eggs/

# Virtual environments
.venv
venv
env
ENV

# Test artifacts
.pytest_cache
.coverage
coverage.xml
htmlcov/
.mypy_cache
.ruff_cache

# Environment files (NEVER copy secrets into image!)
.env
.env.*
!.env.example  # But DO copy the example (it has no real secrets)

# IDE files
.vscode
.idea
*.swp

# OS files
.DS_Store
Thumbs.db

# Logs
*.log
logs/

# Docker files (not needed inside the image)
Dockerfile*
docker-compose*.yml
.dockerignore
```

---

## 8. Building and Running {#building-and-running}

### Build the Image

```bash
$ docker build -t myapp:latest .

[+] Building 45.2s (14/14) FINISHED
 => [internal] load build definition from Dockerfile                      0.0s
 => [internal] load .dockerignore                                         0.0s
 => [builder 1/6] FROM python:3.11-slim                                  12.3s
 => [builder 2/6] RUN apt-get update && apt-get install -y build-essential 8.7s
 => [builder 3/6] WORKDIR /app                                            0.0s
 => [builder 4/6] RUN python -m venv /opt/venv                           2.1s
 => [builder 5/6] COPY requirements.txt .                                 0.0s
 => [builder 6/6] RUN pip install -r requirements.txt                    18.4s
 => [final 1/6] FROM python:3.11-slim                                     0.1s (cached)
 => [final 2/6] RUN apt-get update && apt-get install -y libpq5 curl     4.2s
 => [final 3/6] RUN groupadd --gid 1000 appgroup && useradd ...           0.3s
 => [final 4/6] WORKDIR /app                                              0.0s
 => [final 5/6] COPY --from=builder /opt/venv /opt/venv                  0.8s
 => [final 6/6] COPY --chown=appuser:appgroup . .                        0.1s
 => exporting to image                                                    0.2s

# Image built in 45 seconds (subsequent builds are ~5s due to caching)
```

### Run the Container

```bash
$ docker run -d \
    --name myapp \
    -p 8000:8000 \
    -e DATABASE_URL=postgresql://user:pass@localhost/db \
    -e LOG_LEVEL=INFO \
    myapp:latest

abc123def456ghi789jkl

$ curl http://localhost:8000/health
{"status": "ok", "service": "myapp", "version": "1.0.0"}

$ docker ps
CONTAINER ID   IMAGE          COMMAND         CREATED        STATUS
abc123         myapp:latest   "uvicorn ..."   5 seconds ago  Up 5 seconds (healthy)
```

---

## 9. Debugging Containers {#debugging}

### Reading Logs

```bash
# All logs
docker logs myapp

# Follow in real-time
docker logs -f myapp

# Last 100 lines
docker logs --tail 100 myapp

# With timestamps
docker logs -t myapp

# Since specific time
docker logs --since "2024-01-15T14:00:00" myapp
```

### Entering a Container

```bash
# Get a bash shell in running container
docker exec -it myapp bash

# Or use sh if bash is not available (Alpine images)
docker exec -it myapp sh

# Inside the container:
$ ls /app
$ cat /app/app/main.py
$ pip list
$ env | grep DATABASE
$ python -c "import app.main; print('import works')"
$ exit
```

### Checking Container Health

```bash
# See health status
docker inspect --format='{{.State.Health.Status}}' myapp
# Output: healthy / unhealthy / starting

# See health check history
docker inspect --format='{{json .State.Health}}' myapp | python -m json.tool
```

### Checking Resource Usage

```bash
docker stats myapp
# CONTAINER ID  NAME   CPU %   MEM USAGE / LIMIT   MEM %   NET I/O      BLOCK I/O
# abc123        myapp  0.12%   45.2MiB / 7.77GiB   0.57%   1.2kB / 980B 0B / 0B
```

---

## 10. Exercises {#exercises}

### Exercise 1 — Hello Docker
Run the `hello-world` container, then run an interactive Python REPL:
```bash
docker run hello-world
docker run -it python:3.11-slim python
```

### Exercise 2 — Build Your Image
Write a single-stage `Dockerfile` for your FastAPI app and build it. Run it and verify `curl http://localhost:8000/health` returns 200.

### Exercise 3 — Multi-Stage
Convert your Dockerfile to multi-stage. Compare the image sizes before and after:
```bash
docker images | grep myapp
```

### Exercise 4 — .dockerignore
Check what files get copied without `.dockerignore`:
```bash
docker build -t test-no-ignore .
docker run -it test-no-ignore bash
ls -la /app  # See everything that got in
```
Add a proper `.dockerignore` and rebuild. Notice the build context size difference.

### Exercise 5 — Debug
Run your container, then:
1. Use `docker exec -it` to get a shell
2. Check the Python version inside: `python --version`
3. List installed packages: `pip list`
4. View your running app's code: `cat /app/app/main.py`
5. Check environment variables: `env`

---

## Summary

| Concept | Description |
|---------|-------------|
| Image | Blueprint containing app + all dependencies |
| Container | Running instance of an image |
| Dockerfile | Instructions to build an image |
| Registry | Storage for images (Docker Hub, GHCR) |
| Volume | Persistent storage for containers |
| Multi-stage build | Separate build and runtime stages for small images |
| `.dockerignore` | Exclude files from build context |

---

> **Next:** [02-intermediate.md — Docker Compose & Multi-Container Apps](./02-intermediate.md)
