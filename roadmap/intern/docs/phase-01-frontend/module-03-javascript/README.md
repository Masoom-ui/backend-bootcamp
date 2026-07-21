# Module 03 — JavaScript

## What This Module Covers

**JavaScript** is the programming language of the web. It runs in browsers and (via Node.js) on servers. This module teaches you enough JavaScript to understand how frontend applications communicate with backend APIs.

---

## Why Does a Backend Engineer Need to Know JavaScript?

This is the most important module for a backend engineer who works on a full-stack product. Here's why:

| Scenario | Why JS matters |
|---|---|
| Debugging "why isn't my API being called?" | The fetch/axios call is in JS |
| Understanding CORS errors | The browser enforces CORS — you need to know what the browser is doing |
| Reading bug reports from frontend team | "The POST to /api/login fails with 422" — you need to understand how the request was built |
| Writing Node.js scripts | Migrations, data processing, automation |
| Code reviews | You'll review JS PRs |
| Building internal tools | Quick scripts, admin tools |
| Understanding JWT flow | Token storage, authorization header — all JS |
| Event-driven architecture | WebSockets, Server-Sent Events — JS on the client side |

---

## Learning Path

```
01-easy.md         → Variables, data types, functions, objects, arrays, loops
02-intermediate.md → Event loop, promises, async/await, closures, fetch API, CORS
03-advanced.md     → Prototypes, event delegation, debounce, modules, memory management
```

---

## Module Goals

By the end of this module you will:

- [ ] Write basic JavaScript with variables, functions, and control flow
- [ ] Understand how async code works in JavaScript
- [ ] Write fetch() calls to make HTTP requests to your backend
- [ ] Understand what CORS is, why it happens, and how to fix it in FastAPI
- [ ] Read and understand any JavaScript code that makes API calls
- [ ] Know common patterns: closures, callbacks, event delegation

---

## Prerequisites

- Module 01 — HTML (you need to understand forms and the DOM)

---

## Tools

- Browser DevTools Console (`F12` → Console tab) — run JavaScript directly here
- `console.log()` — your best friend for debugging

---

## Quick Start

Open your browser's Developer Tools Console right now and type:

```javascript
console.log("Hello, World!");
1 + 1
typeof "hello"
[1, 2, 3].map(x => x * 2)
```

That's JavaScript. You'll learn all of these in this module.

---

*Next: [01-easy.md — JavaScript Basics](./01-easy.md)*
