# Phase 14: Best Practices

## Best Practices Are Not Optional

There is a common misconception among new developers: best practices are a nice-to-have polish layer that you apply after things are working. This is wrong.

Best practices are **load-bearing structure**. When you ignore them, you accumulate technical debt — invisible weight that slows every future change. The codebase that ignores naming conventions becomes the codebase that nobody wants to touch. The API that ships without versioning becomes the API that cannot evolve without breaking clients. The application that deploys without a checklist becomes the application that leaks data at 3 AM on a Friday.

The difference between a professional and an amateur is not what they know how to build. It is **how they build it and whether it survives contact with reality**.

This phase gives you a framework — opinionated, specific, and actionable — for writing code that you and your team will not regret later.

---

## What This Phase Covers

```
Phase 14: Best Practices
│
├── 01-code-quality.md
│   ├── Python naming conventions (with anti-patterns)
│   ├── FastAPI/backend-specific naming
│   ├── Configuration management with pydantic-settings
│   ├── Custom exception hierarchy
│   ├── Code review guidelines
│   └── Git commit conventions
│
├── 02-documentation-and-versioning.md
│   ├── OpenAPI/Swagger documentation in FastAPI
│   ├── Semantic versioning (MAJOR.MINOR.PATCH)
│   └── README best practices
│
└── 03-production-checklist.md
    ├── Security checklist (20+ items)
    ├── Performance checklist (15+ items)
    ├── Reliability checklist (15+ items)
    ├── Observability checklist (10+ items)
    ├── Documentation checklist (10+ items)
    ├── Deployment checklist (15+ items)
    ├── Retry and backoff strategies
    ├── Idempotency keys
    ├── Circuit breakers
    └── Graceful shutdown
```

---

## Code References

| File | What it demonstrates |
|---|---|
| `code-refs/phase-14-best-practices/config.py` | pydantic-settings BaseSettings with validation |
| `code-refs/phase-14-best-practices/exceptions.py` | Custom exception hierarchy for a FastAPI app |
| `code-refs/phase-14-best-practices/error_handlers.py` | Global exception handlers with structured responses |

---

## The Cost of Ignoring Best Practices

To understand why these practices matter, consider the real-world costs of ignoring each category:

**Ignoring naming conventions:**
- Developers spend 30%+ of their time reading code. Inconsistent naming forces mental translation at every line.
- New team members cannot predict what functions or classes are called. Onboarding takes weeks instead of days.

**Ignoring documentation:**
- Frontend engineers cannot build against your API without accurate documentation.
- You cannot deprecate old endpoints cleanly without version history.
- Six months later, even you will not remember what `process_item(x, f=True)` does.

**Ignoring configuration management:**
- Production credentials in source code get committed and leaked.
- "Works on my machine" becomes a weekly incident.
- A config change requires a code deploy instead of an environment variable update.

**Skipping the production checklist:**
- OWASP reports that 94% of web applications tested had some form of security vulnerability.
- Most production outages are caused by missing timeouts, missing retries, or missing circuit breakers.
- Without observability (logging, metrics, tracing), you are blind when things go wrong.

---

## How to Use This Phase

Unlike Phase 13 (which introduced new technical topics), Phase 14 is about **discipline** — applying practices consistently across everything you already know.

**Practical approach:**
1. Read each document once for the overview.
2. Create a personal checklist from the items that resonate.
3. Apply the checklist to the project you are currently building.
4. Reference it again every time you ship a new endpoint or service.

---

## A Note on Opinionation

Software engineering has many areas where reasonable people disagree. This phase is **opinionated** — it picks specific conventions and recommends them clearly.

You will encounter teams that do things differently. That is fine. The point is not that these specific conventions are the only right answer. The point is that **having a consistent convention and following it** is almost always better than having multiple conventions or none at all.

Read the reasoning behind each recommendation. If you understand why, you can judge when exceptions make sense.

---

*Phase 14 estimated study time: 1–2 days of reading + ongoing practice.*
