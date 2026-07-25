# Backend & Full-Stack Engineering Learning Roadmap

> Designed for someone completely new to software development who wants to become a production-ready backend engineer.

---

## Start Here

| Document | What it is |
|---|---|
| [docs/00-getting-started/README.md](docs/00-getting-started/README.md) | **Read this first.** Sets up your complete dev environment (Git, Python, VS Code, Docker, PostgreSQL). |
| [docs/STUDY_PLANNER.md](docs/STUDY_PLANNER.md) | Week-by-week schedule — what to read and do each day. |
| [docs/GLOSSARY.md](docs/GLOSSARY.md) | Every technical term defined in plain English. Bookmark this. |
| [docs/debugging-guide.md](docs/debugging-guide.md) | Stuck on an error? Read this before asking for help. |
| [docs/INTERVIEW_PREP.md](docs/INTERVIEW_PREP.md) | Phase-by-phase interview questions with model answers. |

---

## Quick Reference Cheat Sheets

| Cheat Sheet | Contents |
|---|---|
| [docs/quick-reference/git-cheatsheet.md](docs/quick-reference/git-cheatsheet.md) | Every Git command you'll use daily |
| [docs/quick-reference/sql-cheatsheet.md](docs/quick-reference/sql-cheatsheet.md) | SQL syntax, JOINs, window functions |
| [docs/quick-reference/python-cheatsheet.md](docs/quick-reference/python-cheatsheet.md) | Python syntax, built-ins, common patterns |
| [docs/quick-reference/http-status-codes.md](docs/quick-reference/http-status-codes.md) | Every HTTP status code explained |
| [docs/quick-reference/fastapi-patterns.md](docs/quick-reference/fastapi-patterns.md) | FastAPI patterns, dependency injection, Pydantic |

---

## How to Use This Repository

Each phase has its own folder inside `docs/`. Every module is split into three difficulty levels:

| Level | Badge | Who it's for |
|---|---|---|
| **Easy** | 🟢 | Zero experience — learn the concept from scratch |
| **Intermediate** | 🟡 | You understand the basics — now add depth |
| **Advanced** | 🔴 | You're comfortable — learn production patterns |

Work through each level in order. Do **not** skip the Easy level even if you think you know the topic — it builds the mental model needed for the harder levels.

Code reference files live in `code-refs/`. These are runnable Python files you can experiment with.

---

## Roadmap Overview

```
Phase 0  ─ Software Engineering Fundamentals   (1 week)
Phase 1  ─ Frontend Overview                   (1 week)
Phase 2  ─ Python Fundamentals                 (1 week)
Phase 3  ─ REST API Fundamentals               (1 week)
Phase 4  ─ FastAPI Core                        (2 weeks)
Phase 5  ─ Database Design & Integration       (2 weeks)
Phase 6  ─ Authentication & JWT                (2 weeks)
Phase 7  ─ RBAC & Authorization                (2 weeks)
Phase 8  ─ Backend Architecture                (2 weeks)
Phase 9  ─ Security                            (2 weeks)
Phase 10 ─ Testing                             (1 week)
Phase 11 ─ Logging & Monitoring                (1 week)
Phase 12 ─ Docker & Deployment                 (1 week)
Phase 13 ─ Advanced Backend Topics             (3 weeks)
Phase 14 ─ Best Practices                      (ongoing)
Phase 15 ─ Production Project (HRMS)           (3–4 weeks)
```

---

## Directory Structure

```
docs/
├── phase-00-fundamentals/
│   ├── module-01-internet/
│   └── module-02-git/
├── phase-01-frontend/
│   ├── module-01-html/
│   ├── module-02-css/
│   ├── module-03-javascript/
│   └── module-04-react/
├── phase-02-python/
├── phase-03-api-fundamentals/
├── phase-04-fastapi/
├── phase-05-database/
├── phase-06-authentication/
├── phase-07-rbac/
├── phase-08-architecture/
├── phase-09-security/
├── phase-10-testing/
├── phase-11-logging-monitoring/
├── phase-12-docker/
├── phase-13-advanced-backend/
├── phase-14-best-practices/
└── phase-15-production-project/

code-refs/
├── phase-02-python/
├── phase-03-api-fundamentals/
├── phase-04-fastapi/
├── phase-05-database/
├── phase-06-authentication/
├── phase-07-rbac/
├── phase-08-architecture/
├── phase-09-security/
├── phase-10-testing/
├── phase-11-logging-monitoring/
├── phase-12-docker/
└── phase-13-advanced-backend/
```

---

## Learning Outcomes

By the end of this roadmap you will be able to:

- Explain the end-to-end lifecycle of a web request, from browser to database and back.
- Build secure, scalable REST APIs using FastAPI and Python.
- Design normalised relational databases and write efficient SQL queries.
- Implement JWT-based authentication with access and refresh tokens.
- Design and implement production-grade RBAC and policy-based authorisation.
- Structure applications using layered / clean architecture and common design patterns.
- Apply security best practices aligned with OWASP Top 10.
- Write unit, integration, and API tests with meaningful coverage.
- Containerise applications with Docker and ship them through a CI/CD pipeline.
- Configure structured logging, distributed tracing, and health checks.
- Integrate Redis caching, Celery background jobs, file storage, and messaging.
- Build and deliver a complete production-ready HRMS backend.

---

## Prerequisites

- A computer with Python 3.10+ installed
- Git installed
- A code editor (VS Code recommended)
- Curiosity and patience

No prior software experience required.
