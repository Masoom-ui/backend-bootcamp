# Phase 3: REST API Fundamentals

## What This Module Is About

Before writing a single line of FastAPI code, you need to understand **what you are building and why**. This module teaches you the theory and design principles behind REST APIs — the architectural style that powers the majority of modern web services.

---

## Why APIs Exist

Applications rarely live in isolation. A mobile app needs data from a server. A payment service needs to talk to a bank. A data pipeline needs to pull records from a CRM. The interface that lets these systems talk to each other is called an **API** — Application Programming Interface.

REST (Representational State Transfer) is the dominant architectural style for building HTTP-based APIs. Understanding REST means understanding:

- How the web works at a fundamental level
- Why certain design decisions are made (and what goes wrong when they aren't)
- How to write APIs that other developers can use without confusion

---

## Module Structure

| File | Level | Topic |
|------|-------|-------|
| [01-easy.md](./01-easy.md) | 🟢 Easy | What is a REST API? HTTP basics, methods, status codes, your first API design |
| [02-intermediate.md](./02-intermediate.md) | 🟡 Intermediate | API design best practices, pagination, filtering, authentication headers, all status codes |
| [03-advanced.md](./03-advanced.md) | 🔴 Advanced | Complete e-commerce API design, error standards, caching, rate limiting, REST vs GraphQL vs gRPC |

---

## Learning Goals

By the end of Phase 3, you will be able to:

1. Explain what REST is and its 6 architectural constraints
2. Design a RESTful API for any domain using proper nouns-not-verbs conventions
3. Choose the correct HTTP method and status code for any operation
4. Read and write JSON request/response bodies confidently
5. Understand how pagination, filtering, and sorting work in practice
6. Know what authentication headers look like and why they exist
7. Spot bad API design and articulate why it is bad
8. Produce OpenAPI-compatible API designs before writing any code

---

## Prerequisites

- Python basics (variables, functions, dicts, lists)
- Basic understanding of how a browser makes requests
- No prior API experience needed

---

## Key Vocabulary

| Term | Meaning |
|------|---------|
| **API** | Application Programming Interface — a contract for how systems communicate |
| **REST** | Representational State Transfer — architectural style for APIs |
| **Resource** | The "thing" the API manages (users, products, orders) |
| **Endpoint** | A specific URL + HTTP method combination |
| **HTTP Method** | GET, POST, PUT, PATCH, DELETE — the verb of the request |
| **Status Code** | 3-digit number indicating the result (200 OK, 404 Not Found) |
| **Request Body** | Data sent to the server (usually JSON) |
| **Response Body** | Data returned by the server (usually JSON) |
| **Headers** | Key-value metadata attached to requests and responses |
| **URI** | Uniform Resource Identifier — the address of a resource |
| **JSON** | JavaScript Object Notation — the standard format for API data |
| **Idempotent** | Calling the same operation multiple times has the same effect as calling it once |
| **CRUD** | Create, Read, Update, Delete — the four basic data operations |

---

## Code References

The companion code for this module lives in:

```
code-refs/phase-03-api-fundamentals/api_design_examples.py
```

It demonstrates how to make API calls using the `requests` library — run it as you read the docs.

---

## What Comes Next

After completing Phase 3, you move to **Phase 4: FastAPI Core**, where you implement everything you designed here using Python and FastAPI. All the concepts you learn here directly map to FastAPI features:

- Resources → FastAPI routers
- Request body → Pydantic models
- Status codes → `status.HTTP_*` constants
- Headers → `Response` object
- Authentication → FastAPI security schemes
