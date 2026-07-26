# Lesson 01 — Day 0 to Day 2

**Phase:** 0 — Software Engineering Fundamentals  
**Study planner:** Day 0 · Week 1 Day 1 · Week 1 Day 2  
**Video #1 topics:** Setup summary + How the Internet works + HTTP basics

---

## Roadmap docs to read

| Day | Read this file |
|-----|----------------|
| Day 0 | `roadmap/intern/docs/00-getting-started/README.md` |
| Day 1 | `roadmap/intern/docs/phase-00-fundamentals/module-01-internet/01-easy.md` |
| Day 2 | `roadmap/intern/docs/phase-00-fundamentals/module-01-internet/02-intermediate.md` |

---

## Day 0 — Setup

### Checklist (from STUDY_PLANNER)

- [x] Install Git, VS Code, Python 3.11, Docker Desktop, PostgreSQL
- [x] Verify tools — `check_setup.py` passed 14/14
- [x] GitHub repo created — [Masoom-ui/backend-bootcamp](https://github.com/Masoom-ui/backend-bootcamp)
- [ ] Read `00-getting-started/README.md` fully
- [ ] Bookmark `GLOSSARY.md` and `debugging-guide.md`

### My notes — Day 0

*(Write in your own words what you set up)*

-

### Team video — Day 0 setup (30-second script)

*(Practice explaining: venv, Docker postgres/redis, check_setup.py)*

>

---

## Day 1 — How the Internet Works (Easy)

**Date started:** 2026-07-21  
**Status:** In progress

### Checklist (from STUDY_PLANNER)

- [ ] Read `module-01-internet/01-easy.md`
- [ ] Open Chrome DevTools → Network tab on any website
- [ ] Find: request headers, cookies, response body, status code
- [ ] **Exercise:** Write a paragraph — what happens when you type `https://github.com` and press Enter?

### My notes — Day 1

*(Fill after reading — use your own words)*

#### 1. What is the internet?

- The internet is a worldwide network of connected devices and computers.
- A **packet** is a small chunk of data sent over the internet. Large data is split into many packets before sending.
- **Bandwidth** = how much data can pass through a connection per second (like width of a pipe).
- **Latency** = how long it takes for data to travel from source to destination.

#### 2. Client vs server

- A **client** is the one who asks for data from the server (e.g. Chrome browser).
- A **server** is the one who responds to the client with data (e.g. GitHub's computers).
- The **client** always sends the request first; the server only responds.

#### 3. What happens when you type a URL?

1. I type the URL in the browser.
2. The browser asks DNS for the IP address of that website.
3. DNS replies with an IP address (e.g. 140.82.121.4).
4. The browser connects to that IP on port 443 (HTTPS).
5. The browser and server encrypt the connection (TLS).
6. The browser sends a request: "GET me the homepage."
7. The server sends back an HTTP response (HTML, CSS, JS).
8. The browser builds the page we see on screen.

#### 4. IP address, port, DNS

- An **IP address** is a unique ID for a device on a network (e.g. 140.82.121.4). Each number is 0–255.
- A **port** is a number that identifies which application or service on a computer should receive the traffic (e.g. 443 for HTTPS).
- **DNS** converts a human-readable domain name (e.g. github.com) into an IP address.

#### 5. HTTP vs HTTPS

-

#### 6. JSON, cookies, browser storage

-

### My exercise — URL journey

*(Your paragraph for github.com — YOU write this)*

-

### DevTools observations

| Field | What I found |
|-------|--------------|
| Status code | |
| Request headers | |
| Response body (type) | |
| Cookies | |

---

## Day 2 — HTTP Deep Dive (Intermediate)

**Status:** Not started

### Checklist (from STUDY_PLANNER)

- [ ] Read `module-01-internet/02-intermediate.md`
- [ ] Install Postman or Bruno
- [ ] GET `https://jsonplaceholder.typicode.com/users`
- [ ] POST `https://jsonplaceholder.typicode.com/posts` with JSON body
- [ ] **Exercise:** Table of HTTP methods (name, purpose, idempotent?, safe?)

### My notes — Day 2

-

### My exercise — HTTP methods table

| Method | Purpose | Idempotent? | Safe? |
|--------|---------|-------------|-------|
| | | | |

---

## Questions I have

-

## Team video #1 notes

**Drive link:** *(add to `videos/log.md` when uploaded)*

>
