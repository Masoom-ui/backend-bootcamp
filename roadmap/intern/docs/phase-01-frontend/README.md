# Phase 1 — Frontend Overview

> **Duration:** 1 week | **Difficulty:** Beginner–Intermediate | **Prerequisite:** Phase 0

---

## Why Backend Engineers Must Know Frontend

You are primarily a backend engineer — but the frontend is your customer. Understanding how the frontend works, how it builds HTTP requests, and what it expects in responses makes you a dramatically better backend engineer.

Specifically, you need this phase to:

| Situation | Why Frontend Knowledge Matters |
|---|---|
| Debugging a `422 Unprocessable Entity` | You need to see how the request was built in JavaScript |
| Fixing a CORS error | The browser enforces CORS — you must understand what the browser is doing |
| Reviewing a frontend PR | You will need to read JSX, hooks, and fetch calls |
| Designing an API | You should understand what data the frontend actually needs |
| Explaining JWT to a frontend dev | They're storing and sending your tokens |
| Debugging "why is my API called twice?" | React Strict Mode behaviour |

This phase is NOT a full frontend course. It is a focused crash course to give you enough knowledge to work effectively with a frontend team.

---

## Modules in This Phase

### Module 1 — HTML
[→ Go to Module 1](./module-01-html/README.md)

| File | Level | What You'll Learn |
|---|---|---|
| [01-easy.md](./module-01-html/01-easy.md) | 🟢 Easy | DOM, semantic HTML, forms, input types, meta tags |
| [02-intermediate.md](./module-01-html/02-intermediate.md) | 🟡 Intermediate | Form validation, GET vs POST, multipart/form-data, accessibility |
| [03-advanced.md](./module-01-html/03-advanced.md) | 🔴 Advanced | Critical rendering path, SEO, lazy loading, Web Components |

---

### Module 2 — CSS
[→ Go to Module 2](./module-02-css/README.md)

| File | Level | What You'll Learn |
|---|---|---|
| [01-easy.md](./module-02-css/01-easy.md) | 🟢 Easy | Box model, selectors, display, positioning, units |
| [02-intermediate.md](./module-02-css/02-intermediate.md) | 🟡 Intermediate | Flexbox, Grid, responsive design, media queries |
| [03-advanced.md](./module-02-css/03-advanced.md) | 🔴 Advanced | BEM, specificity, animations, dark mode |

---

### Module 3 — JavaScript
[→ Go to Module 3](./module-03-javascript/README.md)

| File | Level | What You'll Learn |
|---|---|---|
| [01-easy.md](./module-03-javascript/01-easy.md) | 🟢 Easy | Variables, functions, objects, arrays, control flow |
| [02-intermediate.md](./module-03-javascript/02-intermediate.md) | 🟡 Intermediate | Event Loop, Promises, async/await, Fetch API, CORS |
| [03-advanced.md](./module-03-javascript/03-advanced.md) | 🔴 Advanced | Prototypes, event delegation, debounce, modules |

> **Key file for backend engineers:** [02-intermediate.md](./module-03-javascript/02-intermediate.md) — this explains exactly how the browser sends HTTP requests to your API.

---

### Module 4 — React Overview
[→ Go to Module 4](./module-04-react/README.md)

| File | What You'll Learn |
|---|---|
| [01-react-overview.md](./module-04-react/01-react-overview.md) | Components, state, hooks, API calls with Axios, complete data flow diagram |

---

## The Big Picture — What You're Building Toward

```
User fills a login form in React
        │
        │  onClick → form submit
        ▼
Axios sends: POST /api/v1/auth/login
  Headers: { Content-Type: application/json }
  Body:    { "email": "...", "password": "..." }
        │
        │  HTTP request over the network
        ▼
FastAPI receives the request (Phase 4)
        │
        │  Pydantic validates the body (Phase 4)
        │  Service layer runs business logic (Phase 8)
        │  Repository queries PostgreSQL (Phase 5)
        │  Returns JWT tokens (Phase 6)
        ▼
Response: { "access_token": "...", "token_type": "bearer" }
        │
        │  HTTP response back to browser
        ▼
React stores access_token in memory (not localStorage!)
React stores refresh_token in HttpOnly cookie
React redirects user to dashboard
        │
        │  Every subsequent request:
        ▼
Axios sends: GET /api/v1/users/me
  Headers: { Authorization: "Bearer <access_token>" }
```

Understanding this full flow is the goal of Phases 1–6.

---

## Learning Goals for This Phase

By the end of Phase 1, you should be able to:

- [ ] Understand what the DOM is and how HTML becomes a visual page
- [ ] Read and write basic HTML forms
- [ ] Understand what form encoding types mean for your backend
- [ ] Read CSS and understand how layouts are built
- [ ] Read JavaScript code that makes HTTP requests to an API
- [ ] Understand Promises, async/await, and why they exist
- [ ] Understand what CORS is and where the error comes from
- [ ] Read a React component and trace the data flow to your backend

---

## Navigation

| Previous | Next |
|---|---|
| [← Phase 0: Fundamentals](../phase-00-fundamentals/README.md) | [→ Phase 2: Python Fundamentals](../phase-02-python/README.md) |
