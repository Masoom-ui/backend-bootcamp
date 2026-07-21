# Phase 4: FastAPI Core

## What is FastAPI?

FastAPI is a modern, high-performance Python web framework for building APIs. It is built on top of **Starlette** (the ASGI framework) and **Pydantic** (the data validation library). First released in 2018, it has rapidly become one of the most popular Python frameworks due to its combination of developer experience and production performance.

---

## Why FastAPI for Production?

### Performance

FastAPI is one of the fastest Python frameworks available — competitive with NodeJS and Go. This is because:

1. **ASGI (Asynchronous Server Gateway Interface)** — unlike Django/Flask which use WSGI (synchronous), FastAPI is built on ASGI, enabling true async I/O
2. **Uvicorn** — powered by uvloop and httptools, the fastest Python async server
3. **No overhead** — Starlette has minimal abstraction layers

Benchmark: FastAPI handles **~60,000 requests/second** on a single core (vs Flask's ~15,000)

### Automatic Documentation

Write your API once and get two documentation UIs for free:

- **Swagger UI** at `/docs` — interactive, test endpoints directly in the browser
- **ReDoc** at `/redoc` — clean, read-only reference docs

Both generated automatically from your code — no separate YAML or documentation files.

### Type Safety End-to-End

FastAPI uses Python type hints to:
- Validate request data automatically (Pydantic)
- Serialize response data automatically
- Generate the OpenAPI specification
- Provide IDE autocompletion throughout

```python
# This single function definition does ALL of:
# ✅ Validates that user_id is an integer
# ✅ Validates that skip and limit are non-negative integers  
# ✅ Validates that active is a boolean
# ✅ Documents all parameters in Swagger UI
# ✅ Returns 422 with detailed errors if validation fails
@app.get("/users/{user_id}")
async def get_user(
    user_id: int,
    skip: int = 0,
    limit: int = 20,
    active: bool = True,
) -> UserResponse:
    ...
```

---

## FastAPI vs Flask vs Django REST Framework

| Feature | FastAPI | Flask | Django REST Framework |
|---------|---------|-------|----------------------|
| **Performance** | ⭐⭐⭐⭐⭐ Fastest | ⭐⭐⭐ Good | ⭐⭐⭐ Good |
| **Async support** | ✅ Native (ASGI) | ⚠️ Limited | ⚠️ Limited |
| **Auto documentation** | ✅ Swagger + ReDoc | ❌ Manual | ⚠️ Requires drf-spectacular |
| **Data validation** | ✅ Pydantic built-in | ❌ Manual or plugins | ✅ Serializers |
| **Type hints** | ✅ First-class | ❌ Optional | ❌ Optional |
| **Dependency injection** | ✅ Built-in | ❌ Manual | ❌ Manual |
| **Learning curve** | Medium | Low | High |
| **Maturity** | 2018, fast-growing | 2010, very mature | 2011, mature |
| **Admin panel** | ❌ Not included | ❌ Not included | ✅ Built-in |
| **ORM** | ❌ Your choice | ❌ Your choice | ✅ Django ORM |
| **Best for** | New APIs | Simple apps | Full-stack web |

### When to Choose FastAPI

✅ Building a REST API from scratch  
✅ Performance is critical  
✅ Team uses Python type hints (modern Python)  
✅ You want automatic documentation  
✅ Microservices architecture  
✅ ML/AI model serving (FastAPI is extremely popular in ML)  

### When to Choose Django REST Framework

✅ You need Django's admin panel  
✅ Complex ORM requirements  
✅ Large existing Django codebase  

### When to Choose Flask

✅ Very simple, small API  
✅ Maximum flexibility (no opinions)  
✅ Team already knows Flask  

---

## Module Structure

| File | Level | Topic |
|------|-------|-------|
| [01-easy.md](./01-easy.md) | 🟢 Easy | Installation, first app, path/query params, Pydantic, CRUD Todo app |
| [02-intermediate.md](./02-intermediate.md) | 🟡 Intermediate | Project structure, Pydantic deep dive, APIRouter, Dependency Injection, Middleware |
| [03-advanced.md](./03-advanced.md) | 🔴 Advanced | Lifespan, exception handlers, settings, OpenAPI customization, production setup |

---

## Learning Goals

By the end of Phase 4, you will be able to:

1. Set up a FastAPI project with virtual environments
2. Create path parameters, query parameters, and request body endpoints
3. Use Pydantic models for request validation and response serialization
4. Structure a FastAPI app using APIRouter for modularity
5. Implement Dependency Injection for database sessions, pagination, and auth
6. Write custom middleware
7. Handle exceptions with global handlers
8. Configure the app from environment variables using pydantic-settings
9. Customise the OpenAPI documentation
10. Deploy with uvicorn + gunicorn in production

---

## Code References

The companion code lives in:

```
code-refs/phase-04-fastapi/
    main.py                      — Complete FastAPI app with all features wired up
    routers/
        users.py                 — Full CRUD router for users
    schemas/
        user.py                  — Pydantic schemas (UserCreate, UserUpdate, UserResponse)
    dependencies/
        common.py                — Reusable dependencies (pagination, auth, db)
```

---

## Key Vocabulary

| Term | Meaning |
|------|---------|
| **ASGI** | Asynchronous Server Gateway Interface — Python async server standard |
| **Uvicorn** | Production ASGI server for FastAPI |
| **Pydantic** | Data validation library — powers FastAPI's request/response handling |
| **BaseModel** | Pydantic's base class for data schemas |
| **APIRouter** | FastAPI's way to split routes across files |
| **Depends()** | FastAPI's dependency injection system |
| **HTTPException** | FastAPI's exception for returning HTTP error responses |
| **Lifespan** | Startup/shutdown event handler for the application |
| **Middleware** | Code that runs before/after every request |
| **pydantic-settings** | Extension for loading config from environment variables |
