# Phase 5: Database Design & Integration

## Overview

Every real-world application needs to persist data somewhere. Whether you're building a social network, an HR system, or an e-commerce platform, the database is the single most critical component of your backend. Get it wrong and no amount of clever application code can save you.

This phase teaches you how to think about data, design schemas that scale, and connect them to your FastAPI application using professional-grade tools.

---

## Why Databases Matter So Much

Consider a simple scenario: your FastAPI app stores user data in a Python dictionary in memory. Everything works perfectly — until the server restarts. All data gone. Now you store it in a JSON file. That works until two requests arrive at the same time and corrupt the file. Then you need search, filtering, sorting. Then you need relationships between data. Then you need 1 million users.

This is why databases exist. They solve:
- **Persistence** — data survives restarts
- **Concurrency** — many users reading/writing safely at the same time
- **Integrity** — enforcing rules so bad data never gets in
- **Performance** — querying millions of records in milliseconds
- **Reliability** — ACID guarantees that partial failures don't corrupt data

---

## SQL vs NoSQL: The Brief Truth

You will hear endless debate about this. Here is the practical reality for backend engineers:

| Feature | SQL (Relational) | NoSQL (Document/Key-Value) |
|---------|-----------------|---------------------------|
| Data structure | Tables with fixed schema | Flexible JSON-like documents |
| Relationships | First-class (JOINs) | Manual / embedded |
| Consistency | Strong (ACID) | Often eventual |
| Query power | Very high (SQL) | Varies widely |
| Scaling | Vertical + horizontal (harder) | Horizontal (easier) |
| Best for | Complex queries, relationships | High write throughput, flexible schemas |

**Examples:**
- SQL: PostgreSQL, MySQL, SQLite, SQL Server
- NoSQL: MongoDB (document), Redis (key-value), Cassandra (wide-column), Neo4j (graph)

**This bootcamp uses PostgreSQL.** It is the most capable open-source relational database and is used heavily in production at major companies. Learning PostgreSQL well means you can handle 95% of real-world data requirements.

---

## Why PostgreSQL?

- **Open source and free** — no licensing costs
- **ACID compliant** — data integrity guaranteed
- **Extensible** — supports JSON, full-text search, geospatial data, custom types
- **Performance** — handles millions of rows with proper indexing
- **Active ecosystem** — excellent tooling, cloud support (AWS RDS, Azure Database, Neon, Supabase)
- **Async support** — works with Python's asyncpg driver for non-blocking I/O

---

## What This Module Covers

### 🟢 Easy — SQL Fundamentals ([01-easy.md](01-easy.md))
Start here. Even if you've seen SQL before, go through this to ensure your foundation is solid.
- Database concepts: tables, rows, columns, keys, constraints
- All basic SQL: CREATE, INSERT, SELECT, UPDATE, DELETE
- Relationships: one-to-many, many-to-many, junction tables
- All JOIN types with real examples
- Complete blog system schema

### 🟡 Intermediate — Advanced SQL & FastAPI Integration ([02-intermediate.md](02-intermediate.md))
The tools professional engineers use daily.
- GROUP BY, aggregations, subqueries, CTEs
- Window functions (these will impress interviewers)
- SQLAlchemy async ORM with FastAPI
- Defining models, relationships, sessions
- Alembic migrations — the professional way to manage schema changes

### 🔴 Advanced — Database Optimization & Patterns ([03-advanced.md](03-advanced.md))
What separates a junior from a senior engineer.
- N+1 problem and how to eliminate it
- Connection pooling configuration
- Pagination at scale (why OFFSET fails and what to use instead)
- Repository Pattern and Unit of Work
- Full HRMS database schema design
- Real schema design exercises

---

## Tools & Libraries

```bash
# Core database tools
pip install sqlalchemy          # ORM (Object-Relational Mapper)
pip install asyncpg             # Async PostgreSQL driver
pip install alembic             # Database migration tool
pip install psycopg2-binary     # Sync PostgreSQL driver (for scripts)

# For local development
# Install PostgreSQL: https://www.postgresql.org/download/
# Or use Docker: docker run -e POSTGRES_PASSWORD=pass -p 5432:5432 postgres
```

---

## Code References

All runnable code for this phase is in `code-refs/phase-05-database/`:

| File | Purpose |
|------|---------|
| [models.py](../../code-refs/phase-05-database/models.py) | SQLAlchemy ORM models |
| [database.py](../../code-refs/phase-05-database/database.py) | Engine, session, dependency |
| [repository.py](../../code-refs/phase-05-database/repository.py) | Repository pattern implementation |
| [migrations_guide.sql](../../code-refs/phase-05-database/migrations_guide.sql) | Raw SQL reference |

---

## Prerequisites

Before starting this phase, you should be comfortable with:
- Python classes and type hints
- FastAPI route handlers and dependencies
- Pydantic models
- Basic async/await syntax

---

## Learning Goals

By the end of Phase 5, you will be able to:
1. Design a normalized database schema from a set of requirements
2. Write complex SQL queries including JOINs, CTEs, and window functions
3. Set up SQLAlchemy with async support in a FastAPI application
4. Manage database schema changes with Alembic migrations
5. Implement the Repository pattern for clean data access code
6. Identify and fix N+1 query problems
7. Design the complete HRMS database schema

---

## The HRMS Context

Throughout this phase, you'll be building toward the **Human Resource Management System** project. The database we design here will power features like:
- Employee profiles and org hierarchy
- Department management
- Role-based access control
- Attendance and leave tracking
- Performance reviews

Keep this end goal in mind as you learn — every concept maps to a real feature you'll implement.
