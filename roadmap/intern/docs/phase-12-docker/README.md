# Phase 12: Docker & Deployment

> "It works on my machine" — famously the last words before a production outage.

## Overview

You've built an observable FastAPI backend. Now you need to ship it. Docker solves the single biggest problem in software deployment: the difference between your machine and production.

Without Docker, deploying means:
- "Install Python 3.11 on this server"
- "Install these 47 packages from requirements.txt"
- "Set these 12 environment variables"
- "Hope the server's OS is compatible"
- "Debug for 3 hours when it works locally but not in production"

With Docker:
- Package **your app + Python + all dependencies + config** into one artifact
- Run it identically on your laptop, staging, and production
- Deploy in seconds, roll back in seconds

---

## Containers vs Virtual Machines

```
VIRTUAL MACHINE                    CONTAINER
┌────────────────────────┐        ┌────────────────────────┐
│    App A    App B       │        │    App A    App B       │
├────────────┬───────────┤        ├────────────┬───────────┤
│  Guest OS  │  Guest OS  │        │   Libs A   │   Libs B  │
│ (full copy)│ (full copy)│        │ (just your │ (just your│
├────────────┴───────────┤        │  deps)     │  deps)    │
│    Hypervisor           │        ├────────────┴───────────┤
├────────────────────────┤        │   Container Runtime     │
│    Host OS              │        ├────────────────────────┤
└────────────────────────┘        │   Host OS               │
                                   └────────────────────────┘

VMs: 5–20 GB each, minutes to start    Containers: 50–500 MB, seconds to start
     Full OS = lots of overhead               Shared kernel = lightweight
     Good isolation between tenants           Perfect for microservices
```

| | Virtual Machine | Container |
|--|--|--|
| Startup time | 30 seconds – 3 minutes | < 2 seconds |
| Image size | 5–20 GB | 50–500 MB |
| Isolation | Strong (separate OS) | Process-level |
| Overhead | High (runs full OS) | Minimal (shared kernel) |
| Use case | Run different OS, security-critical | Microservices, dev/test parity |

---

## What This Module Covers

### 🟢 Easy — Docker Fundamentals
**File:** [01-easy.md](./01-easy.md)

- What Docker is and core concepts (image, container, registry, volume, network)
- Essential Docker CLI commands
- Writing your first Dockerfile for a FastAPI app
- Multi-stage builds — why they matter
- `.dockerignore`

**Time:** ~3 hours | **Difficulty:** Beginner

---

### 🟡 Intermediate — Docker Compose & Multi-Container Apps
**File:** [02-intermediate.md](./02-intermediate.md)

- What Docker Compose is
- `docker-compose.yml` structure
- Complete stack: FastAPI + PostgreSQL + Redis + pgAdmin
- Health checks and service dependencies
- Environment variables and `.env` files
- Production vs Development overrides

**Time:** ~4 hours | **Difficulty:** Intermediate

---

### 🔴 Advanced — CI/CD Pipeline
**File:** [03-advanced.md](./03-advanced.md)

- Gunicorn + Uvicorn for production
- Nginx as a reverse proxy
- GitHub Actions CI/CD pipeline (lint → test → build → push → deploy)
- Docker registries (Docker Hub, GHCR)
- Docker security best practices

**Time:** ~6 hours | **Difficulty:** Advanced

---

## Prerequisites

- [ ] Docker Desktop installed ([download here](https://www.docker.com/products/docker-desktop/))
- [ ] Docker Compose (included with Docker Desktop)
- [ ] FastAPI application from Phase 8–10
- [ ] GitHub account (for CI/CD)

### Verify Installation

```bash
docker --version
# Docker version 24.0.6, build ed223bc

docker compose version
# Docker Compose version v2.23.0

docker run hello-world
# Hello from Docker!
# This message shows that your installation appears to be working correctly.
```

---

## Learning Objectives

By the end of Phase 12, you will be able to:

- [ ] Write a production-ready multi-stage Dockerfile
- [ ] Build, tag, and push a Docker image to a registry
- [ ] Write a `docker-compose.yml` for a multi-service application
- [ ] Debug container issues with `docker logs` and `docker exec`
- [ ] Set up a complete GitHub Actions CI/CD pipeline
- [ ] Configure Nginx as a reverse proxy for FastAPI
- [ ] Understand Docker security best practices

---

## Quick Reference — Essential Commands

```bash
# Build an image
docker build -t myapp:latest .

# Run a container
docker run -d -p 8000:8000 --name myapp myapp:latest

# List running containers
docker ps

# View logs
docker logs -f myapp

# Execute command in running container
docker exec -it myapp bash

# Stop and remove
docker stop myapp && docker rm myapp

# Docker Compose
docker compose up -d          # Start all services detached
docker compose down           # Stop and remove containers
docker compose logs -f        # Follow all service logs
docker compose build --no-cache  # Rebuild without cache
docker compose exec app bash  # Shell into the app container
```

---

## Code References

| File | Description |
|------|-------------|
| [`Dockerfile`](../../code-refs/phase-12-docker/Dockerfile) | Production multi-stage Dockerfile |
| [`docker-compose.yml`](../../code-refs/phase-12-docker/docker-compose.yml) | Full development stack |
| [`docker-compose.prod.yml`](../../code-refs/phase-12-docker/docker-compose.prod.yml) | Production override |
| [`.github/workflows/ci.yml`](../../code-refs/phase-12-docker/.github/workflows/ci.yml) | GitHub Actions CI/CD |
| [`nginx.conf`](../../code-refs/phase-12-docker/nginx.conf) | Nginx reverse proxy config |

---

> **Start here:** [01-easy.md — Docker Fundamentals](./01-easy.md)
