# Study Planner — Week-by-Week Schedule

> This is your roadmap from zero to production engineer. Every day has a specific goal. Complete the reading AND the exercises — reading without doing is not learning.

**Estimated total time:** 16–20 weeks (part-time ~4 hours/day, or full-time in fewer weeks)  
**Daily commitment:** 4–6 hours (reading + exercises + coding)

---

## Before Week 1 — Day 0: Setup

Complete before anything else:

- [ ] Read [docs/00-getting-started/README.md](00-getting-started/README.md) fully
- [ ] Install Git, VS Code, Python 3.11, Docker Desktop, PostgreSQL
- [ ] Verify every tool: `git --version`, `python --version`, `docker --version`
- [ ] Create your GitHub account if you don't have one
- [ ] Create a repository called `intern-backend-bootcamp` on GitHub
- [ ] Bookmark [docs/GLOSSARY.md](GLOSSARY.md) and [docs/debugging-guide.md](debugging-guide.md)

---

## Week 1 — Software Engineering Fundamentals

**Phase:** 0 | **Goal:** Understand the environment your code will live in

### Day 1 — How the Internet Works (Easy)
- [ ] Read [phase-00-fundamentals/module-01-internet/01-easy.md](phase-00-fundamentals/module-01-internet/01-easy.md)
- [ ] Open Chrome DevTools → go to any website → explore Network tab
- [ ] Find: a request's headers, cookies, response body, status code
- [ ] **Exercise:** Write a short paragraph (your own words) explaining what happens when you type `https://github.com` and press Enter. List every step.

### Day 2 — HTTP Deep Dive (Intermediate)
- [ ] Read [phase-00-fundamentals/module-01-internet/02-intermediate.md](phase-00-fundamentals/module-01-internet/02-intermediate.md)
- [ ] Install Postman (desktop app) or use Bruno
- [ ] Make a GET request to `https://jsonplaceholder.typicode.com/users`
- [ ] Make a POST request to `https://jsonplaceholder.typicode.com/posts` with a JSON body
- [ ] **Exercise:** Create a table of all HTTP methods with: name, purpose, idempotent? (yes/no), safe? (yes/no)

### Day 3 — TLS, TCP, CORS (Advanced)
- [ ] Read [phase-00-fundamentals/module-01-internet/03-advanced.md](phase-00-fundamentals/module-01-internet/03-advanced.md)
- [ ] Look up: `openssl s_client -connect google.com:443` in terminal to see TLS handshake
- [ ] **Exercise:** Draw the TLS handshake from memory as a sequence diagram (can be on paper)

### Day 4 — Git Basics (Easy)
- [ ] Read [phase-00-fundamentals/module-02-git/01-easy.md](phase-00-fundamentals/module-02-git/01-easy.md)
- [ ] Run every command in the file: init, add, commit, push
- [ ] Make your first commit to `intern-backend-bootcamp`
- [ ] **Exercise:** Commit 3 files to your repo, each with a meaningful commit message

### Day 5 — Git Branching & Collaboration (Intermediate)
- [ ] Read [phase-00-fundamentals/module-02-git/02-intermediate.md](phase-00-fundamentals/module-02-git/02-intermediate.md)
- [ ] Create `feature/phase-0-notes` branch
- [ ] Add a file with your Phase 0 notes
- [ ] Open a Pull Request on GitHub and merge it
- [ ] **Exercise:** Create branches `feature/login`, `feature/dashboard`, merge both into `develop`

### Day 6 — Git Mastery (Advanced) + Review
- [ ] Read [phase-00-fundamentals/module-02-git/03-advanced.md](phase-00-fundamentals/module-02-git/03-advanced.md)
- [ ] Practice: create a merge conflict deliberately, then resolve it
- [ ] **Review:** Can you answer all questions from [phase-00-fundamentals README](phase-00-fundamentals/README.md)?

### Day 7 — Rest & Consolidation
- [ ] Review your notes from the week
- [ ] Look up any GLOSSARY terms from this week you weren't sure about
- [ ] Write 5 things you learned this week in your own words

---

## Week 2 — Frontend Overview

**Phase:** 1 | **Goal:** Understand what the frontend sends to your backend

> Note: You are a backend engineer. You don't need to master frontend. You need to understand it well enough to know what your API receives and how the frontend uses it.

### Day 1 — HTML Fundamentals
- [ ] Read [phase-01-frontend/module-01-html/01-easy.md](phase-01-frontend/module-01-html/01-easy.md)
- [ ] Build a login form in HTML with proper labels, inputs, and a submit button
- [ ] Open it in Chrome and inspect the DOM in DevTools

### Day 2 — HTML Intermediate + Advanced
- [ ] Read [phase-01-frontend/module-01-html/02-intermediate.md](phase-01-frontend/module-01-html/02-intermediate.md)
- [ ] **Exercise:** Build a registration form with: name, email, password, confirm password, date of birth, role (dropdown). Submit it to `http://localhost:8000/register` (pretend the server exists). What would the backend receive?

### Day 3 — CSS (Easy + Intermediate)
- [ ] Read [phase-01-frontend/module-02-css/01-easy.md](phase-01-frontend/module-02-css/01-easy.md)
- [ ] Read [phase-01-frontend/module-02-css/02-intermediate.md](phase-01-frontend/module-02-css/02-intermediate.md)
- [ ] Style your login form from Day 1 — make it look professional

### Day 4 — JavaScript Basics (Easy)
- [ ] Read [phase-01-frontend/module-03-javascript/01-easy.md](phase-01-frontend/module-03-javascript/01-easy.md)
- [ ] Open browser console (F12) and run every example
- [ ] **Exercise:** Write a function that takes a list of users (objects with name, age, email) and returns only users over 18, sorted alphabetically by name

### Day 5 — JavaScript Async (Intermediate)
- [ ] Read [phase-01-frontend/module-03-javascript/02-intermediate.md](phase-01-frontend/module-03-javascript/02-intermediate.md)
- [ ] **Exercise:** Use `fetch()` to call `https://jsonplaceholder.typicode.com/users`, display the names in the console. Then POST a new user. Handle errors.

### Day 6 — React Overview
- [ ] Read [phase-01-frontend/module-04-react/01-react-overview.md](phase-01-frontend/module-04-react/01-react-overview.md)
- [ ] Focus especially on the complete data flow diagram at the bottom
- [ ] **Key Question:** Trace a login request from the user clicking "Submit" to the JWT being stored in localStorage

### Day 7 — Review + Mini Project
- [ ] **Mini Project:** Build a static HTML page with a login form. Use JavaScript `fetch()` to simulate submitting it to a fake API (`https://jsonplaceholder.typicode.com/posts`). Display the response. No frameworks, just HTML + CSS + vanilla JavaScript.

---

## Week 3 — Python Fundamentals

**Phase:** 2 | **Goal:** Become comfortable in Python before writing APIs

### Day 1 — Python Basics (Variables, Control Flow, Functions)
- [ ] Read [phase-02-python/01-easy.md](phase-02-python/01-easy.md) — Sections 1-4
- [ ] Run `code-refs/phase-02-python/basics.py`
- [ ] **Exercise:** Solve [phase-02-python/exercises.md](phase-02-python/exercises.md) — Part 1 (Basic Exercises)

### Day 2 — Python Collections
- [ ] Read [phase-02-python/01-easy.md](phase-02-python/01-easy.md) — Sections 5-8
- [ ] **Exercise:** Solve [phase-02-python/exercises.md](phase-02-python/exercises.md) — Part 2 (Collections)

### Day 3 — Python Intermediate (Decorators, Lambda, Generators)
- [ ] Read [phase-02-python/02-intermediate.md](phase-02-python/02-intermediate.md) — Sections 1-3
- [ ] Run `code-refs/phase-02-python/intermediate.py`
- [ ] **Exercise:** Write a timing decorator. Write a retry decorator that retries a function 3 times on exception.

### Day 4 — Python Intermediate (Error Handling, Context Managers, File I/O)
- [ ] Read [phase-02-python/02-intermediate.md](phase-02-python/02-intermediate.md) — Sections 4-6
- [ ] **Exercise:** Write a context manager for a fake "database connection" that prints "Connected" on enter and "Disconnected" on exit. Write a script that reads a JSON file and handles `FileNotFoundError` and `json.JSONDecodeError`.

### Day 5 — Python Advanced (Type Hints, Dataclasses)
- [ ] Read [phase-02-python/03-advanced.md](phase-02-python/03-advanced.md) — Sections 1-2
- [ ] Run `code-refs/phase-02-python/advanced.py`
- [ ] **Exercise:** Rewrite yesterday's context manager exercise with full type hints. Run mypy on it.

### Day 6 — Python Async
- [ ] Read [phase-02-python/03-advanced.md](phase-02-python/03-advanced.md) — Section on Async Programming
- [ ] **Exercise:** Write an async function that "fetches" 5 users concurrently using `asyncio.gather()` (simulate with `asyncio.sleep()`). Compare time to sequential version.

### Day 7 — Python Tooling + Review
- [ ] Install and configure: `pip install ruff mypy black`
- [ ] Run ruff on your code from this week: `ruff check .`
- [ ] Fix any issues. Run mypy on your type-hinted files.
- [ ] Complete the quiz in [phase-02-python/01-easy.md](phase-02-python/01-easy.md)

---

## Week 4 — REST API Fundamentals

**Phase:** 3 | **Goal:** Know REST deeply before writing a single route

### Day 1 — What is REST?
- [ ] Read [phase-03-api-fundamentals/01-easy.md](phase-03-api-fundamentals/01-easy.md)
- [ ] **Exercise:** Design a REST API for a blog: posts, comments, tags, authors. List every endpoint with method + URL.

### Day 2 — API Design Best Practices
- [ ] Read [phase-03-api-fundamentals/02-intermediate.md](phase-03-api-fundamentals/02-intermediate.md)
- [ ] **Exercise:** Take your blog API from Day 1 and add: pagination params, filtering, sorting, proper status codes for each endpoint

### Day 3 — Advanced API Design
- [ ] Read [phase-03-api-fundamentals/03-advanced.md](phase-03-api-fundamentals/03-advanced.md)
- [ ] Run `code-refs/phase-03-api-fundamentals/api_design_examples.py`
- [ ] **Exercise:** Design the complete API for the HRMS (from Phase 15) — just the endpoints (method + URL + expected status codes), no code

### Day 4-5 — API Practice
- [ ] Complete [phase-03-api-fundamentals/exercises.md](phase-03-api-fundamentals/exercises.md)
- [ ] Use Postman to call public APIs (JSONPlaceholder, GitHub API, any public API)
- [ ] Study HTTP status codes using [quick-reference/http-status-codes.md](quick-reference/http-status-codes.md)

### Day 6-7 — Review + Cheat Sheets
- [ ] Study [quick-reference/git-cheatsheet.md](quick-reference/git-cheatsheet.md)
- [ ] Review all your notes from weeks 1-4

---

## Weeks 5–6 — FastAPI Core

**Phase:** 4 | **Goal:** Build real API endpoints with FastAPI

### Week 5

**Day 1:** Read [phase-04-fastapi/01-easy.md](phase-04-fastapi/01-easy.md) through section 5 (path params). Build the Todo CRUD App.

**Day 2:** Read [phase-04-fastapi/01-easy.md](phase-04-fastapi/01-easy.md) sections 6-12. Add Pydantic models to your Todo app.

**Day 3:** Read [phase-04-fastapi/02-intermediate.md](phase-04-fastapi/02-intermediate.md) — Pydantic deep dive. Refactor your Todo app's schemas.

**Day 4:** Read about APIRouter and project structure. Split your app into `main.py`, `routers/todos.py`, `schemas/todo.py`.

**Day 5:** Read Dependency Injection section. Add a pagination dependency.

**Day 6-7:** Complete [phase-04-fastapi/exercises.md](phase-04-fastapi/exercises.md) — Part 1 (CRUD exercises).

### Week 6

**Day 1:** Read [phase-04-fastapi/03-advanced.md](phase-04-fastapi/03-advanced.md) — Lifespan, exception handlers.

**Day 2:** Read about Settings (pydantic-settings). Add a `.env`-based config to your app.

**Day 3:** Add global exception handlers, CORS middleware, and request logging to your app.

**Day 4:** Read `code-refs/phase-04-fastapi/` — study the complete example app.

**Day 5-6:** Complete [phase-04-fastapi/exercises.md](phase-04-fastapi/exercises.md) — Part 2 (advanced exercises).

**Day 7:** Review. Can you build a FastAPI app from scratch in 30 minutes?

---

## Weeks 7–8 — Database Design & Integration

**Phase:** 5 | **Goal:** Store data in PostgreSQL, use SQLAlchemy

### Week 7

**Day 1:** Read [phase-05-database/01-easy.md](phase-05-database/01-easy.md) — SQL basics through JOINs. Use pgAdmin or DBeaver to run SQL.

**Day 2:** Practice SQL: solve `code-refs/phase-05-database/exercises/01-library-system.sql`

**Day 3:** Read [phase-05-database/02-intermediate.md](phase-05-database/02-intermediate.md) — window functions, CTEs.

**Day 4:** Solve `code-refs/phase-05-database/exercises/02-ecommerce-system.sql`

**Day 5:** Read about SQLAlchemy + FastAPI integration. Study `code-refs/phase-05-database/models.py` and `database.py`.

**Day 6-7:** Add PostgreSQL to your FastAPI Todo app. Replace in-memory dict with real database.

### Week 8

**Day 1:** Set up Alembic in your project. Study `code-refs/phase-05-database/alembic/`.

**Day 2:** Create your first migration. Run it. Verify the table was created in PostgreSQL.

**Day 3:** Read [phase-05-database/03-advanced.md](phase-05-database/03-advanced.md) — N+1 problem, connection pooling.

**Day 4:** Study `code-refs/phase-05-database/repository.py` — implement repository pattern for your Todo app.

**Day 5:** Solve `code-refs/phase-05-database/exercises/03-hospital-system.sql`

**Day 6-7:** Review. Your Todo app should now have: FastAPI routes → service layer → repository → PostgreSQL + Alembic migrations.

---

## Weeks 9–10 — Authentication & JWT

**Phase:** 6 | **Goal:** Implement production-grade auth in your app

### Week 9

**Day 1:** Read [phase-06-authentication/01-easy.md](phase-06-authentication/01-easy.md) — auth concepts, password hashing.

**Day 2:** Read [phase-06-authentication/02-intermediate.md](phase-06-authentication/02-intermediate.md) — JWT deep dive.

**Day 3:** Study `code-refs/phase-06-authentication/auth_utils.py`. Add JWT utility functions to your app.

**Day 4:** Implement POST /auth/register and POST /auth/login. Study `code-refs/phase-06-authentication/auth_router.py`.

**Day 5:** Add `get_current_user` dependency. Protect your Todo endpoints.

**Day 6-7:** Test your auth with Postman — register, login, get JWT, access protected endpoint.

### Week 10

**Day 1:** Implement refresh token rotation. Store refresh tokens in PostgreSQL.

**Day 2:** Implement forgot password / reset password flow (email optional — log token to console).

**Day 3:** Read [phase-06-authentication/03-advanced.md](phase-06-authentication/03-advanced.md) — advanced auth patterns.

**Day 4:** Add Redis for token blacklisting (logout). Study `code-refs/phase-06-authentication/dependencies.py`.

**Day 5-7:** Review. Your app should have: register, login, logout, refresh tokens, protected routes.

---

## Weeks 11–12 — RBAC & Authorization

**Phase:** 7 | **Goal:** Control what users can do, not just who they are

**Day 1-2:** Read [phase-07-rbac/01-easy.md](phase-07-rbac/01-easy.md) and [02-intermediate.md](phase-07-rbac/02-intermediate.md).

**Day 3:** Study `code-refs/phase-07-rbac/rbac_models.py`. Add Role/Permission tables to your app.

**Day 4:** Add `require_permission()` and `require_role()` dependencies from `code-refs/phase-07-rbac/rbac_dependencies.py`.

**Day 5:** Seed your database with roles (admin, manager, employee) and permissions.

**Day 6:** Protect your Todo endpoints with permissions: only admin can delete, only owner can update their todos.

**Day 7-8:** Read [phase-07-rbac/03-advanced.md](phase-07-rbac/03-advanced.md) — hierarchical roles, policy engine.

---

## Weeks 13–14 — Backend Architecture

**Phase:** 8 | **Goal:** Understand how production code is structured

**Day 1-2:** Read [phase-08-architecture/01-easy.md](phase-08-architecture/01-easy.md) — layered architecture. Refactor your app to have proper service and repository layers.

**Day 3-4:** Read [phase-08-architecture/02-intermediate.md](phase-08-architecture/02-intermediate.md) — Clean Architecture + SOLID. Apply SOLID fixes to your code.

**Day 5-6:** Read [phase-08-architecture/03-advanced.md](phase-08-architecture/03-advanced.md) — design patterns. Identify which patterns you're already using.

**Day 7:** Run `code-refs/phase-08-architecture/design_patterns.py` and study each pattern.

---

## Weeks 15–16 — Security & Testing

### Week 15 — Security

**Day 1-2:** Read [phase-09-security/01-easy.md](phase-09-security/01-easy.md) — OWASP Top 10. Find a vulnerability in your own code for each category.

**Day 3-4:** Read [phase-09-security/02-intermediate.md](phase-09-security/02-intermediate.md). Add rate limiting, security headers, and input validation to your app.

**Day 5-7:** Study `code-refs/phase-09-security/` — apply security middleware to your app.

### Week 16 — Testing

**Day 1-2:** Read [phase-10-testing/01-easy.md](phase-10-testing/01-easy.md). Write unit tests for your service functions.

**Day 3-4:** Read [phase-10-testing/02-intermediate.md](phase-10-testing/02-intermediate.md). Write FastAPI integration tests with TestClient.

**Day 5:** Study `code-refs/phase-10-testing/` — write tests for your auth router.

**Day 6-7:** Get your test coverage to 70%+. Run `pytest --cov=app`.

---

## Week 17 — Logging, Monitoring & Docker

**Phase:** 11 + 12

**Day 1-2:** Read [phase-11-logging-monitoring/01-easy.md](phase-11-logging-monitoring/01-easy.md) + [02-intermediate.md](phase-11-logging-monitoring/02-intermediate.md). Add structured logging and correlation IDs.

**Day 3:** Add health check endpoints from `code-refs/phase-11-logging-monitoring/health.py`.

**Day 4:** Read [phase-12-docker/01-easy.md](phase-12-docker/01-easy.md). Write a Dockerfile for your app.

**Day 5:** Read [phase-12-docker/02-intermediate.md](phase-12-docker/02-intermediate.md). Write `docker-compose.yml` with app + PostgreSQL + Redis.

**Day 6-7:** Study `code-refs/phase-12-docker/`. Make your full app run with `docker-compose up`.

---

## Weeks 18–20 — Advanced Backend Topics

**Phase:** 13 + 14

**Week 18:** Redis caching (`01-caching.md`) + Celery background jobs (`02-background-jobs.md`). Add caching to your user profile endpoint. Add a Celery task for welcome emails.

**Week 19:** WebSockets (`03-websockets.md`) + File uploads (`04-file-storage.md`) + Read `06-advanced-patterns.md` (rate limiting, API versioning).

**Week 20:** Read all of Phase 14 Best Practices. Apply the production checklist (`03-production-checklist.md`) to your app.

---

## Weeks 21–24 — Production HRMS Project

**Phase:** 15

Follow the sprint-by-sprint guide in [phase-15-production-project/04-implementation-guide.md](phase-15-production-project/04-implementation-guide.md).

**Sprint 1 (Week 21):** Foundation — project setup, database models, alembic, config.
**Sprint 2 (Week 21-22):** Authentication — full auth flow with email verification.
**Sprint 3 (Week 22):** RBAC & User management.
**Sprint 4 (Week 23):** Leave management, attendance, departments.
**Sprint 5 (Week 23-24):** Redis, Celery, file uploads, WebSockets.
**Sprint 6-7 (Week 24):** Testing (80% coverage), Docker, CI/CD, hardening.

---

## Daily Routine

```
Morning (2 hours):   Read the day's documentation carefully
Afternoon (2 hours): Code the exercises
Evening (1 hour):    Review what you built, commit to GitHub, note questions
```

**When you're stuck:**
1. Re-read the relevant section
2. Check [docs/debugging-guide.md](debugging-guide.md)
3. Check [docs/GLOSSARY.md](GLOSSARY.md) for unfamiliar terms
4. Search the error message on Google/StackOverflow
5. After 20 minutes of trying, ask for help — describe what you tried

---

## Weekly Check-in Questions

At the end of each week, answer these:
1. What did I build this week?
2. What concept is still unclear?
3. What would I do differently if I started the week again?
4. What is one thing I'm proud of this week?

---

## Milestone Checkpoints

| Milestone | You should be able to... |
|---|---|
| End of Week 3 | Write Python scripts with classes, decorators, async functions, and type hints |
| End of Week 6 | Build a complete CRUD FastAPI app with Pydantic, dependency injection, and middleware |
| End of Week 8 | Connect FastAPI to PostgreSQL with SQLAlchemy, write migrations with Alembic |
| End of Week 10 | Implement JWT auth with register, login, refresh, logout |
| End of Week 14 | Explain SOLID principles with code examples; identify layered architecture components |
| End of Week 16 | Write unit + integration tests with 70%+ coverage |
| End of Week 20 | Run the full stack locally with Docker Compose; have Redis caching and Celery tasks working |
| End of Week 24 | Present the complete HRMS to the team and explain every architectural decision |
