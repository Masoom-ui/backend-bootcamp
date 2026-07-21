# Module 01 — The Internet

> **Phase 0: Software Engineering Fundamentals**

---

## What This Module Covers

This module teaches you how the internet actually works — from typing a URL in your browser to receiving a response from a server on the other side of the world. Before you write a single line of backend or frontend code, you need to understand the foundation everything else is built on.

By the end of this module you will understand:

- What happens when you visit a website
- How computers identify each other (IP addresses, DNS, ports)
- How data travels between a browser and a server (HTTP/HTTPS)
- The rules that govern web security (CORS, TLS, Same-Origin Policy)
- How to inspect real network traffic using browser developer tools

---

## Why This Matters

Every single thing you will build as a software engineer — APIs, web apps, microservices, data pipelines — communicates over a network. If you do not understand the network layer, debugging production issues becomes guesswork. When someone says "the API is returning 401" or "there's a CORS error" or "the SSL certificate expired", you need to know exactly what that means and how to fix it.

This is not optional knowledge. It is the foundation.

---

## Learning Path

```
🟢 EASY          → Start here if you're brand new to web development
🟡 INTERMEDIATE  → Move here once you're comfortable with the basics
🔴 ADVANCED      → Deep-dive into security, protocols, and performance
```

| Level | File | Topics |
|-------|------|---------|
| 🟢 Easy | [01-easy.md](./01-easy.md) | Internet basics, IP, DNS, HTTP vs HTTPS, JSON, Cookies |
| 🟡 Intermediate | [02-intermediate.md](./02-intermediate.md) | HTTP deep dive, methods, status codes, headers, auth |
| 🔴 Advanced | [03-advanced.md](./03-advanced.md) | TCP/UDP, TLS handshake, CORS, HTTP/2, caching, rate limiting |

---

## Quick Reference — All Topics Covered

### Easy Level Topics

| Topic | What You'll Learn |
|-------|-------------------|
| What is the Internet | Physical infrastructure, packets, routers |
| Client-Server Architecture | How browsers talk to servers |
| URL Walkthrough | 10-step journey of a web request |
| IP Addresses | How computers are identified on a network |
| Ports | How services are distinguished on one machine |
| DNS | How domain names map to IP addresses |
| HTTP vs HTTPS | Why security in transit matters |
| JSON & XML | Data formats used in web APIs |
| Cookies | How websites remember you |
| Browser Storage | LocalStorage vs SessionStorage vs Cookies |

### Intermediate Level Topics

| Topic | What You'll Learn |
|-------|-------------------|
| HTTP Request Anatomy | Method, URL, headers, body — all parts explained |
| HTTP Response Anatomy | Status line, headers, body |
| HTTP Methods | GET, POST, PUT, PATCH, DELETE, OPTIONS, HEAD |
| Status Codes | Full reference: 2xx, 3xx, 4xx, 5xx |
| Important Headers | Authorization, Accept, Content-Type, Cache-Control |
| Auth Patterns | Bearer tokens, API keys, Basic Auth |
| Content Types | JSON, multipart, XML |
| Sessions vs JWT | Two approaches to stateful auth |
| REST vs SOAP | Architectural style comparison |

### Advanced Level Topics

| Topic | What You'll Learn |
|-------|-------------------|
| TCP vs UDP | Transport protocols and when to use each |
| TLS Handshake | Step-by-step certificate exchange and key agreement |
| Certificate Authorities | Public key infrastructure |
| HTTP/1.1 vs HTTP/2 vs HTTP/3 | Protocol evolution and performance |
| CORS | Cross-origin resource sharing and preflight |
| Same-Origin Policy | Browser security model |
| DevTools Network Tab | Practical inspection of live traffic |
| Idempotency | Safe vs idempotent HTTP methods |
| Caching Headers | Cache-Control, ETag, Last-Modified |
| Rate Limiting | Throttling and back-pressure |

---

## Prerequisites

- No coding experience required for Easy level
- Basic familiarity with a terminal helps for Intermediate
- Understanding of encryption concepts helps for Advanced (but we explain everything)

---

## Estimated Time

| Level | Time |
|-------|------|
| 🟢 Easy | 2–3 hours |
| 🟡 Intermediate | 3–4 hours |
| 🔴 Advanced | 4–5 hours |

---

## How to Use This Module

1. Read each file top to bottom — do not skip sections
2. Type out every code example yourself (do not copy-paste)
3. Complete the "Try it yourself" exercises at the end of each file
4. If something is unclear, re-read it — the explanation is in here

Start with [01-easy.md](./01-easy.md) →
