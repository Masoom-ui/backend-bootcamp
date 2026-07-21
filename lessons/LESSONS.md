# Lessons Journal

> Write what **you** learned — in your own words.  
> This file helps you study, make team videos, and remember concepts later.  
> **Rule:** Understand first, then write. Do not copy-paste from the roadmap.

---

## How to add a new lesson

Copy this template for each topic you finish:

```markdown
## Lesson X — [Topic name]

**Date:** YYYY-MM-DD  
**Phase / Module:** e.g. Phase 0 → Internet → Easy  
**Status:** Reading done / Exercise done / Video recorded

### What is this topic? (1–2 sentences, simple words)

### What I learned (bullet points)

-

### Real example I tried

-

### What confused me / questions for later

-

### How I would explain this to my team (30-second version)

>
```

---

## Lesson 0 — Day 0: What we set up (for your team update)

**Date:** 2026-07-21  
**Phase / Module:** Before Phase 0 — Environment Setup  
**Status:** Setup complete · Video not recorded yet

---

### What is "setup" and why did we do it?

Before writing any backend code, a developer needs **tools** on their computer — like a carpenter needs a hammer and workbench.

**Setup** means installing and connecting those tools so when we start learning Python and building APIs, everything works on the first try.

Think of it as preparing your **workshop** before building furniture.

---

### What I learned — the big picture

Your bootcamp project now has **4 layers**:

```
┌─────────────────────────────────────────────┐
│  YOU (learner)                              │
│  Read roadmap → Do exercises → Record video │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  PROJECT FOLDER (backend-bootcamp)          │
│  notes/  exercises/  lessons/  PROGRESS.md  │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  PYTHON ENV (.venv)                         │
│  Isolated Python + libraries for THIS project│
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  SERVICES (Docker containers)               │
│  PostgreSQL (database) + Redis (cache)      │
└─────────────────────────────────────────────┘
```

---

### Tool-by-tool — baby steps

#### 1. Git (version control)

**What it is:** Git tracks every change to your files. Like "Save" with unlimited undo and a history of who changed what.

**Why we need it:** Your team asked you to use GitHub. Git is the tool; GitHub is the website where your code lives online.

**What we verified:** `git version 2.55.0` — already installed.

**One sentence for team:** *"I use Git to save my learning work step by step on GitHub."*

---

#### 2. Python 3.11 (programming language)

**What it is:** Python is the language we will use to build backend APIs in this bootcamp.

**Why 3.11 specifically:** The roadmap recommends 3.11 — not too old, not too new. Most libraries work well with it.

**What we did:** Created a **virtual environment** (`.venv` folder). This is a private copy of Python just for this project so packages don't clash with other projects.

**Activate it every session:**
```powershell
cd c:\Development\backend-bootcamp
.\.venv\Scripts\Activate.ps1
```
When active, your terminal shows `(.venv)` at the start.

**One sentence for team:** *"I set up Python 3.11 in an isolated virtual environment so my bootcamp dependencies stay separate."*

---

#### 3. Python packages (libraries)

**What they are:** Pre-built code other people wrote. We install them with `pip` instead of writing everything from scratch.

**What we installed (main ones):**

| Package | Simple purpose |
|---------|----------------|
| **FastAPI** | Build web APIs (later phases) |
| **Uvicorn** | Runs the FastAPI server |
| **SQLAlchemy** | Talk to the database using Python |
| **Pydantic** | Validate data (e.g. "email must look like an email") |
| **pytest** | Run automated tests |
| **httpx** | Send HTTP requests from Python (for testing APIs) |
| **redis** | Connect to Redis cache |
| **asyncpg** | Connect to PostgreSQL asynchronously |

Full list is frozen in `requirements.txt`.

**One sentence for team:** *"I installed the core Python libraries the roadmap needs — FastAPI, database tools, and testing tools."*

---

#### 4. Docker (runs services in containers)

**What it is:** Docker runs apps in **containers** — small, isolated boxes on your computer. Same app behaves the same everywhere.

**Why we need it:** PostgreSQL and Redis are separate programs. Docker lets us run them without a complicated Windows install.

**What we run:**

| Container name | What it does | Port |
|----------------|--------------|------|
| `bootcamp-postgres` | Stores data (users, records, etc.) | **5433** |
| `redis-dev` | Fast in-memory storage (cache, later phases) | **6379** |

**Why PostgreSQL is on 5433, not 5432:** You already had another PostgreSQL container (`dev-lab-postgres`) on port 5432. We created a **separate** bootcamp database so we don't break your other project.

**One sentence for team:** *"I run PostgreSQL and Redis in Docker containers dedicated to my bootcamp work."*

---

#### 5. `.env` file (secrets and settings)

**What it is:** A file that stores configuration — database password, API keys — **outside** your code.

**Why it matters:** If passwords live inside code and you push to GitHub, everyone can see them. `.env` stays on your machine only (gitignored).

**What's inside (conceptually):**
- Where the database is (`DATABASE_URL`)
- Where Redis is (`REDIS_URL`)
- A secret key for future auth (`SECRET_KEY`)

**One sentence for team:** *"Sensitive settings live in a local .env file that never gets committed to Git."*

---

#### 6. `check_setup.py` (health check)

**What it is:** A small Python script that tests everything at once.

**What it checks:** Python version, installed packages, PostgreSQL connection, Redis connection, Git, Docker.

**Result when we ran it:** **14/14 passed** — environment is ready.

**Run anytime:**
```powershell
.\.venv\Scripts\Activate.ps1
python check_setup.py
```

**One sentence for team:** *"I have an automated checklist that confirms my dev environment is working before I start learning."*

---

#### 7. Project folder structure

| Folder / file | Purpose |
|---------------|---------|
| `roadmap/intern/docs/` | Team's learning material (15 phases) |
| `roadmap/intern/code-refs/` | Example code to run and experiment with |
| `lessons/LESSONS.md` | **This file** — your learning journal |
| `PROGRESS.md` | Checklist — where you left off |
| `notes/` | Quick notes per module |
| `exercises/` | **Your** practice code (you write this) |
| `videos/log.md` | Google Drive links for team videos |
| `.cursor/rules.md` | How your AI mentor should teach you |

**One sentence for team:** *"I organized my repo so roadmap materials, my notes, exercises, and progress tracking are all in one place."*

---

#### 8. GitHub repository

**What it is:** Online backup and sharing for your code.

**Your repo:** [Masoom-ui/backend-bootcamp](https://github.com/Masoom-ui/backend-bootcamp)

**Status:** Connected locally. Setup files are ready to commit when you choose.

**One sentence for team:** *"My bootcamp work is linked to a GitHub repo for version control and visibility."*

---

### How I would explain Day 0 to my team (1-minute script)

> "This week I completed my development environment setup for the backend bootcamp.
>
> I extracted the team's roadmap, created a Python 3.11 virtual environment, and installed the libraries we'll use — FastAPI, SQLAlchemy, pytest, and others.
>
> I'm running PostgreSQL and Redis in Docker containers so I have a real database and cache on my machine.
>
> I added a `.env` file for local secrets, a setup checker script that passed all 14 tests, and progress/lesson files so I always know where I left off.
>
> I haven't started Phase 0 content yet — my next step is Module 1: How the Internet Works."

---

### What confused me / questions for later

- *(Add your own questions here as they come up)*

---

## Lesson 1 — [Your next lesson goes here]

**Date:**  
**Phase / Module:** Phase 0 → Internet → Easy  
**Status:** Not started

### What is this topic?

*(Fill after reading `module-01-internet/01-easy.md`)*

### What I learned

-

### Real example I tried

*(e.g. opened Chrome DevTools → Network tab on github.com)*

### What confused me

-

### How I would explain this to my team

>

---

## Glossary (add terms as you learn them)

| Term | My definition in simple words |
|------|------------------------------|
| **Backend** | The server-side part of an app — logic, database, APIs. Users don't see it directly. |
| **API** | A way for programs to talk to each other over the internet (like a menu at a restaurant). |
| **Database** | Organized storage for data that persists (users, posts, orders). |
| **Docker** | Tool to run apps in isolated containers on your machine. |
| **Virtual environment (.venv)** | A private Python setup for one project only. |
| **Git / GitHub** | Git tracks file changes; GitHub hosts your Git repos online. |
| **Redis** | Very fast in-memory store — often used for caching. |
| **PostgreSQL** | A powerful relational database used in production apps. |

*(More terms in `roadmap/intern/docs/GLOSSARY.md`)*
