# Phase 15 — Build a Production HRMS

> **The Capstone Project** — Everything you've learned from Phase 0 through Phase 14 comes together here. This is not a tutorial. This is a real product.

---

## What You're Building

An **Enterprise HR Management System (HRMS)** — a multi-tenant, role-based, production-grade web application used by companies to manage their most important asset: their people.

This system handles authentication, authorization, organizational hierarchy, leave management, attendance tracking, project management, document storage, and real-time notifications. It is the kind of system that mid-size companies pay $50k–$200k/year for from vendors like BambooHR, Workday, or Zoho People.

You are building it from scratch. In Python. With FastAPI.

---

## Why This Project Matters

> **Career Impact:** A single, well-built, end-to-end production system is worth more on your resume than ten tutorial projects. Employers want to see that you can make architectural decisions, handle complexity, write tests, and ship something that actually works. This project proves all of that.

When you finish this project, you will be able to say in any interview:

- *"I designed and built a complete HRMS from scratch, covering auth, RBAC, async databases, background jobs, observability, and CI/CD."*
- *"I made database schema decisions and wrote the migration strategy."*
- *"I implemented JWT with refresh token rotation and secure email verification flows."*
- *"I set up Prometheus metrics, structured logging, and health checks."*

---

## Core Features

### 1. Authentication & User Management
- User registration with email verification
- Login with JWT access tokens (15-minute expiry)
- Refresh token rotation (7-day, single-use)
- Forgot password / reset password via email
- Account lockout after failed attempts
- Session management (logout all devices)

### 2. Role-Based Access Control (RBAC)
A four-tier hierarchy with fine-grained permissions:

```
Super Admin
    └── Admin
            └── Manager
                    └── Employee
```

Permissions are resource + action pairs: `(users, create)`, `(leave_requests, approve)`, `(documents, delete)`.

Users can have different roles in different departments (a user can be Manager in Engineering but Employee in HR).

### 3. Organizational Structure
- Departments with parent-child hierarchy (Engineering → Backend → Platform)
- Teams within departments
- Reporting chains (who reports to whom)
- Department-level settings

### 4. Leave Management
- Multiple leave types (Annual, Sick, Casual, Maternity, Paternity, Unpaid)
- Annual leave balance tracking with carry-forward rules
- Leave request workflow (Pending → Approved/Rejected)
- Manager approval flow
- Leave calendar with team visibility
- Overlap detection

### 5. Attendance Tracking
- Check-in / check-out timestamps
- Work hours calculation
- Daily/weekly/monthly reports
- Anomaly detection (missing check-outs)
- Manager view for team attendance

### 6. Project & Task Management
- Project creation with team members
- Task assignment with priority and due dates
- Status tracking (Todo → In Progress → Review → Done)
- Project-level reporting

### 7. Document Management
- File uploads (Azure Blob Storage / S3)
- Department-level document organization
- File type and size validation
- Access control (who can see what)

### 8. Notifications
- In-app notifications (real-time via WebSockets)
- Email notifications via Celery background jobs
- Notification preferences per user

---

## Technical Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| API Framework | FastAPI 0.100+ | Async HTTP API |
| ORM | SQLAlchemy 2.0 (async) | Database access |
| Database | PostgreSQL 15 | Primary data store |
| Cache / Session | Redis 7 | Token storage, caching |
| Task Queue | Celery + Redis | Background jobs (email) |
| Migrations | Alembic | Database versioning |
| Auth | python-jose + passlib | JWT + password hashing |
| Validation | Pydantic v2 | Request/response schemas |
| Settings | pydantic-settings | Environment config |
| Logging | structlog | Structured JSON logs |
| Metrics | prometheus-fastapi-instrumentator | HTTP metrics |
| Tracing | OpenTelemetry | Distributed tracing |
| Containerization | Docker + docker-compose | Local dev + deployment |
| CI/CD | GitHub Actions | Automated testing + deploy |
| Testing | pytest + httpx | Unit + integration tests |
| Linting | ruff + mypy | Code quality |

---

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                               │
│              (Web App / Mobile App / API Consumers)               │
└──────────────────────┬───────────────────────────────────────────┘
                       │ HTTPS
┌──────────────────────▼───────────────────────────────────────────┐
│                      NGINX / Load Balancer                        │
│              (TLS termination, rate limiting, routing)            │
└──────────────────────┬───────────────────────────────────────────┘
                       │
┌──────────────────────▼───────────────────────────────────────────┐
│                   FastAPI Application                             │
│  ┌─────────────────────────────────────────────────────────┐     │
│  │  Middleware Stack                                        │     │
│  │  [Request ID] → [Logging] → [Auth] → [Rate Limit]       │     │
│  │  → [CORS] → [Security Headers]                          │     │
│  └─────────────────────────────────────────────────────────┘     │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐    │
│  │  Auth    │ │  Users   │ │  Leave   │ │   Attendance     │    │
│  │  Router  │ │  Router  │ │  Router  │ │   Router         │    │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────────┬─────────┘    │
│       │            │            │                 │              │
│  ┌────▼────────────▼────────────▼─────────────────▼─────────┐    │
│  │                    Service Layer                          │    │
│  │  AuthService │ UserService │ LeaveService │ RBACService   │    │
│  └────┬─────────────────────────────────────────────────────┘    │
│       │                                                           │
│  ┌────▼─────────────────────────────────────────────────────┐    │
│  │              Repository / Database Layer                  │    │
│  │  UserRepo │ LeaveRepo │ AttendanceRepo │ ProjectRepo      │    │
│  └────┬─────────────────────────────────────────────────────┘    │
└───────┼──────────────────────────────────────────────────────────┘
        │
┌───────▼──────────────────────────────────────────────────────────┐
│                      DATA LAYER                                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐   │
│  │  PostgreSQL  │  │    Redis     │  │   Blob Storage       │   │
│  │  (Primary)   │  │  (Cache +    │  │   (Azure / S3)       │   │
│  │              │  │   Sessions)  │  │   (Documents)        │   │
│  └──────────────┘  └──────────────┘  └──────────────────────┘   │
└──────────────────────────────────────────────────────────────────┘
        │
┌───────▼──────────────────────────────────────────────────────────┐
│                   BACKGROUND WORKERS                              │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │  Celery Workers (email notifications, report generation)   │  │
│  └────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────┘
        │
┌───────▼──────────────────────────────────────────────────────────┐
│                   OBSERVABILITY STACK                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐   │
│  │  Prometheus  │  │   Grafana    │  │   Loki (Logs)        │   │
│  │  (Metrics)   │  │ (Dashboards) │  │                      │   │
│  └──────────────┘  └──────────────┘  └──────────────────────┘   │
└──────────────────────────────────────────────────────────────────┘
```

---

## Development Phases & Milestones

### Sprint 1 (Week 1): Foundation
**Goal:** A running FastAPI app with database connectivity

- [ ] Repository created, pre-commit hooks configured
- [ ] pyproject.toml with all dependencies
- [ ] Docker Compose with PostgreSQL + Redis
- [ ] SQLAlchemy async engine + session management
- [ ] All database models defined
- [ ] Alembic initial migration applied
- [ ] Health check endpoint returning 200

**Checkpoint:** `GET /health` returns `{"status": "healthy", "database": "connected", "redis": "connected"}`

---

### Sprint 2 (Week 2): Authentication
**Goal:** Full auth flow — register, login, logout, tokens, email verification

- [ ] User registration with hashed password
- [ ] Email verification token generation + flow
- [ ] Login returns access_token + refresh_token
- [ ] Refresh token rotation
- [ ] Logout (revoke token)
- [ ] Forgot password / reset password
- [ ] GET /me returns current user

**Checkpoint:** Can register, verify email, login, refresh, and logout via Postman/HTTPie

---

### Sprint 3 (Week 3): RBAC & Users
**Goal:** Complete role/permission system + user management APIs

- [ ] Seed system roles (Super Admin, Admin, Manager, Employee)
- [ ] Seed system permissions (all resource/action pairs)
- [ ] Assign roles to users
- [ ] Permission checking dependency
- [ ] User CRUD (admin only)
- [ ] Department CRUD
- [ ] Team management

**Checkpoint:** A Manager can view leave requests; an Employee cannot access admin endpoints

---

### Sprint 4 (Week 4): Core HR Features
**Goal:** Leave management + attendance tracking

- [ ] Leave type seeding
- [ ] Leave balance initialization per year
- [ ] Leave request create/cancel (employee)
- [ ] Leave approval/rejection (manager)
- [ ] Attendance check-in/check-out
- [ ] Work hours calculation
- [ ] Attendance reports

**Checkpoint:** An employee can submit a leave request, a manager can approve it, leave balance updates

---

### Sprint 5 (Week 5): Advanced Features
**Goal:** Redis caching, background jobs, WebSockets, search

- [ ] Redis-backed permission caching
- [ ] Celery worker for email notifications
- [ ] File upload endpoint (documents)
- [ ] WebSocket notification endpoint
- [ ] Full-text search on users and projects
- [ ] Project and task management APIs

**Checkpoint:** Leave approval sends email notification via Celery worker

---

### Sprint 6 (Week 6): Production Hardening
**Goal:** Security, observability, and reliability

- [ ] Rate limiting on auth endpoints
- [ ] Security headers middleware
- [ ] Audit log for all write operations
- [ ] Structured JSON logging (structlog)
- [ ] Prometheus metrics endpoint
- [ ] OpenTelemetry traces
- [ ] Health checks (readiness + liveness)
- [ ] Error tracking (Sentry)

**Checkpoint:** Every auth failure is logged with user IP; metrics visible in Prometheus

---

### Sprint 7 (Week 7): Testing & Deployment
**Goal:** Ship it

- [ ] 80%+ test coverage
- [ ] Integration tests for all critical flows
- [ ] Dockerfile (multi-stage)
- [ ] Production docker-compose
- [ ] GitHub Actions CI pipeline
- [ ] README with setup instructions
- [ ] API documentation polished

**Checkpoint:** `make test` passes; `docker-compose up` runs full stack; GitHub Actions green

---

## How to Use This as a Portfolio Project

### On GitHub
- Keep your commit history clean and meaningful
- Write descriptive commit messages: `feat(auth): implement refresh token rotation`
- Add a detailed README with screenshots and architecture diagram
- Use GitHub Projects to track your sprints
- Enable GitHub Actions and show the passing badge in your README

### In Interviews

**"Tell me about a project you're proud of":**
> "I built an enterprise HR management system from scratch. It handles authentication with JWT refresh token rotation, a role-based permission system where users have different roles per department, leave management workflows, and attendance tracking. The backend is FastAPI with async SQLAlchemy and PostgreSQL. I set up Celery for email notifications, Redis for caching, Prometheus for metrics, and deployed it with Docker and GitHub Actions CI."

**Talking points to prepare:**
1. Why did you choose PostgreSQL over MongoDB?
2. How does your refresh token rotation prevent token theft?
3. How does your RBAC system handle the case where a user is a Manager in one department but an Employee in another?
4. How did you handle database migrations in a zero-downtime deployment?
5. What would you do differently if you had to scale to 100,000 users?

### On Your Resume

```
Enterprise HR Management System | FastAPI, PostgreSQL, Redis, Celery, Docker
• Built full-stack API with JWT auth, RBAC, leave management, attendance tracking
• Implemented async database layer with SQLAlchemy 2.0 and Alembic migrations
• Designed permission system supporting 20+ resource/action pairs across 4 role tiers
• Set up Celery workers for async email notifications and Prometheus for metrics
• Achieved 85% test coverage with pytest; automated CI/CD via GitHub Actions
```

---

## File Index

| File | Description |
|------|-------------|
| [01-project-setup.md](./01-project-setup.md) | Repository structure, dependencies, Docker setup |
| [02-database-schema.md](./02-database-schema.md) | Complete ER diagram, SQL schema, design decisions |
| [03-api-design.md](./03-api-design.md) | All API endpoints with request/response schemas |
| [04-implementation-guide.md](./04-implementation-guide.md) | Sprint-by-sprint implementation walkthrough |
| [05-testing-strategy.md](./05-testing-strategy.md) | Test plan, fixtures, CI configuration |
| [06-deployment-guide.md](./06-deployment-guide.md) | Docker, CI/CD, monitoring, production checklist |
| [07-learning-outcomes.md](./07-learning-outcomes.md) | Skills demonstrated, interview prep, next steps |

---

## Prerequisites

Before starting, verify you have completed:

- [ ] Phase 1: Python fundamentals
- [ ] Phase 2: FastAPI basics
- [ ] Phase 3: SQLAlchemy + PostgreSQL
- [ ] Phase 4: Pydantic validation
- [ ] Phase 5: Authentication & JWT
- [ ] Phase 6: Testing with pytest
- [ ] Phase 7: Async Python
- [ ] Phase 8: Redis & Caching
- [ ] Phase 9: Celery background tasks
- [ ] Phase 10: Docker & containers
- [ ] Phase 11: CI/CD
- [ ] Phase 12: Observability
- [ ] Phase 13: Security hardening
- [ ] Phase 14: Advanced patterns (CQRS, repository pattern)

If any phase feels shaky, review it before starting. This project requires all of them.

---

> **This is it. No more hand-holding. Build the system. Ship it. Own it.**
