# Phase 13: Advanced Backend Topics

## What Separates a Basic Backend from a Production-Grade One?

Any developer who has completed a tutorial can spin up a FastAPI app, connect a database, add JWT auth, and deploy it. That is table stakes. What separates a junior developer from a senior one — and what separates a hobby project from a system that serves millions of users — is everything you are about to learn in this phase.

A basic backend breaks under load. A production backend is designed for load.  
A basic backend has a single point of failure. A production backend degrades gracefully.  
A basic backend treats every request the same. A production backend knows which work is synchronous, which is asynchronous, and which should never block a user at all.

This phase covers the topics that senior engineers spend most of their time thinking about. By the end, you will have the vocabulary, mental models, and hands-on code to participate in architecture discussions and build systems that actually survive contact with real users.

---

## Why This Phase Exists

You have already learned:

- **FastAPI** — how to build RESTful APIs
- **SQLAlchemy + PostgreSQL** — how to persist data
- **JWT Authentication** — how to secure endpoints
- **Project Architecture** — how to organize code

Those skills let you build a backend. This phase teaches you to build a backend that **stays up, stays fast, and stays correct under pressure**.

Every topic in this phase was added because of a real failure pattern that developers hit when they first deploy something to production:

| Problem | Solution covered in this phase |
|---|---|
| Database is slow under high reads | Caching with Redis |
| User clicks "send email" and waits 8 seconds | Background jobs with Celery |
| Users need live notifications without polling | WebSockets |
| Users need to upload profile photos | File upload + object storage |
| Search is returning wrong results or timing out | Full-text search strategies |
| One customer's traffic kills the whole API | Rate limiting + multi-tenancy |
| Deploying a breaking API change broke clients | API versioning |

---

## Module Map

```
Phase 13: Advanced Backend Topics
│
├── 01-caching.md
│   ├── Easy:        What is caching, Redis basics, key naming
│   ├── Intermediate: Cache-Aside, Write-Through, TTL strategy
│   └── Advanced:    Cache invalidation, Redis data structures, Cluster vs Sentinel
│
├── 02-background-jobs.md
│   ├── Easy:        What are background jobs, queue metaphor
│   ├── Intermediate: Celery setup, tasks, workers, beat scheduling
│   └── Advanced:    Task routing, chaining, Kafka, idempotency
│
├── 03-websockets.md
│   ├── Core:        HTTP vs WebSocket, FastAPI support
│   ├── Patterns:    Broadcasting, rooms, notifications
│   └── Production:  Redis Pub/Sub scaling, auth on connect
│
├── 04-file-storage.md
│   ├── Core:        Multipart uploads, file validation
│   ├── Cloud:       S3, Azure Blob, MinIO, boto3
│   └── Security:    Presigned URLs, proxy serving
│
├── 05-email-search-pagination.md
│   ├── Email:       SMTP, SendGrid, Jinja2 templates, async sending
│   ├── Search:      PostgreSQL FTS, Elasticsearch basics
│   └── Pagination:  Offset, cursor, keyset — when to use each
│
└── 06-advanced-patterns.md
    ├── Multi-tenancy: Shared schema, separate schema, separate DB
    ├── Rate Limiting: Token bucket, sliding window, Redis-backed
    ├── API Versioning: URI, header, Accept-header strategies
    └── Microservices: Overview, patterns, circuit breakers
```

---

## Code References

All working code for this phase lives in `code-refs/phase-13-advanced-backend/`:

| File | What it demonstrates |
|---|---|
| `cache_service.py` | Full async Redis caching service with decorator pattern |
| `celery_app.py` | Celery app config, task definitions, beat schedule |
| `websocket_router.py` | ConnectionManager, rooms, auth, notifications |
| `storage_service.py` | S3 and Azure Blob services via shared StorageProtocol |

---

## Prerequisites

Before starting this phase, you should be comfortable with:

- FastAPI route handlers, dependencies, middleware
- SQLAlchemy async sessions and repository pattern
- JWT authentication and role-based access control
- Docker basics (running Redis and other services locally)
- Python async/await

---

## How to Read This Phase

Each document is structured in three tiers:

**Easy** — The mental model. The "why." Read this before touching any code.  
**Intermediate** — Implementation. Working code patterns you will actually use.  
**Advanced** — Production edge cases, optimization, and architectural tradeoffs.

You do not need to master every advanced topic on first read. The goal is to know these topics exist so that when you hit a production problem, you know what to search for.

---

## Environment Setup for This Phase

Install the required packages before starting:

```bash
# Core caching
pip install "redis[asyncio]" hiredis

# Background jobs
pip install celery redis flower

# File storage
pip install boto3 azure-storage-blob python-multipart aiofiles

# Email
pip install sendgrid fastapi-mail jinja2

# Search
pip install elasticsearch

# Rate limiting
pip install slowapi

# WebSocket testing
pip install websockets
```

Docker services you will need running locally:

```yaml
# docker-compose.yml additions for this phase
services:
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    command: redis-server --save 60 1 --loglevel warning

  minio:
    image: minio/minio
    ports:
      - "9000:9000"
      - "9001:9001"
    environment:
      MINIO_ROOT_USER: minioadmin
      MINIO_ROOT_PASSWORD: minioadmin
    command: server /data --console-address ":9001"
```

---

## A Note on Complexity

Some of what you learn here will feel like over-engineering for the small projects you are building now. That feeling is correct — you should not add Redis caching to an app with 10 users.

The purpose of learning this now is **awareness and readiness**. When your app grows to 10,000 users and your database starts timing out, you will know exactly which chapter to re-read. When your team asks "should we use Celery or just asyncio for this?", you will have an informed opinion.

Start simple. Add complexity when the problem demands it. But understand the tools before you need them.

---

## Phase 14 Preview

After completing Phase 13, Phase 14 covers **Best Practices** — the discipline that ties everything together:

- Code quality and naming conventions
- Documentation and OpenAPI
- Production readiness checklists

These are not optional topics. Code that works but cannot be maintained, documented, or safely deployed is not production code.

---

*Phase 13 estimated study time: 3–4 days of focused reading and implementation.*
