# Phase 8: Backend Architecture & Design Patterns

## Why Architecture Matters

Writing code that works is easy. Writing code that your team can maintain, extend, and test six months from now — that is architecture.

Bad architecture is invisible at first. The problems compound slowly:

```
Month 1:  "This works fine, ship it."
Month 3:  "Why is this taking so long to add?"
Month 6:  "We can't change this without breaking that."
Month 12: "We need to rewrite this from scratch."
```

The root cause is almost always the same: **responsibilities mixed together in ways that cannot be separated later**.

---

## The Cost of Bad Architecture

| Problem | Symptom | Root Cause |
|---------|---------|-----------|
| Slow feature development | Every small change requires touching 10 files | No separation of concerns |
| Untestable code | Tests need a running database | Business logic mixed with DB queries |
| Brittle code | Changing a library breaks unrelated features | Tight coupling to external dependencies |
| Duplicate logic | Same validation in 5 places, inconsistently | No service layer |
| Security gaps | Auth checks scattered, easy to miss | No centralized middleware/dependency |

---

## The Architecture Spectrum

```
┌─────────────────────────────────────────────────────────────────────┐
│                     ARCHITECTURE SPECTRUM                           │
│                                                                     │
│  SIMPLE                                          COMPLEX            │
│  ◄───────────────────────────────────────────────────────►         │
│                                                                     │
│  Monolith     Layered      Clean         Hexagonal   Microservices  │
│  (no layers)  (3 layers)   Architecture  (Ports &    (distributed)  │
│                            (4 circles)   Adapters)                 │
│                                                                     │
│  Small        Most         SaaS/         Complex     Large teams    │
│  prototypes   enterprise   Enterprise    domains     Netflix/Uber   │
│               apps ← you   apps                                     │
│               are here                                              │
└─────────────────────────────────────────────────────────────────────┘
```

For most intern-to-mid-level work, **Layered Architecture** with **Clean Architecture principles** is the target. That is exactly what this module teaches.

---

## Module Structure

| File | Difficulty | Topic |
|------|-----------|-------|
| [01-easy.md](./01-easy.md) | 🟢 Easy | Layered Architecture — the 3-tier pattern |
| [02-intermediate.md](./02-intermediate.md) | 🟡 Intermediate | Clean Architecture & SOLID Principles |
| [03-advanced.md](./03-advanced.md) | 🔴 Advanced | Design Patterns — Factory, Strategy, Observer, etc. |

## Code References

| Path | Description |
|------|-------------|
| [routers/users.py](../../code-refs/phase-08-architecture/routers/users.py) | FastAPI router — routing and schema conversion only |
| [services/user_service.py](../../code-refs/phase-08-architecture/services/user_service.py) | Business logic layer |
| [repositories/user_repository.py](../../code-refs/phase-08-architecture/repositories/user_repository.py) | Database access layer |
| [schemas/user_schemas.py](../../code-refs/phase-08-architecture/schemas/user_schemas.py) | Pydantic request/response schemas |
| [models/user_model.py](../../code-refs/phase-08-architecture/models/user_model.py) | SQLAlchemy ORM model |
| [design_patterns.py](../../code-refs/phase-08-architecture/design_patterns.py) | All design patterns with FastAPI use cases |

---

## Learning Outcomes

By the end of this module you will be able to:

1. Structure a FastAPI project in proper layers with clear boundaries
2. Apply all five SOLID principles with Python examples
3. Implement Repository and Unit of Work patterns
4. Explain Clean Architecture and map it to a real FastAPI project
5. Implement Factory, Strategy, Observer, Command, and Facade patterns
6. Identify architectural anti-patterns and know how to fix them
7. Write unit tests that do not require a database (because of proper layering)
