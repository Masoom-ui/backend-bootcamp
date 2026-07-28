# Module 01 — Internet (Easy) — Exercises

**Roadmap:** `roadmap/intern/docs/phase-00-fundamentals/module-01-internet/01-easy.md`  
**Date started:** 2026-07-26

---

## Exercise 1 — DNS Lookup

### Commands run

```powershell
nslookup google.com
nslookup github.com
nslookup stackoverflow.com
ping thiswebsitedoesnotexist12345.com
```

### IP addresses found

| Domain | IP address(es) |
|--------|----------------|
| google.com | 142.251.126.101, 142.251.126.102, 142.251.126.138, 142.251.126.113, 142.251.126.139, 142.251.126.100 (+ IPv6 addresses) |
| github.com | 20.207.73.82 |
| stackoverflow.com | 198.252.206.1 |

**DNS server used:** reliance.reliance (ISP DNS)

### Questions answered

**Q1 — Does google.com always return the same IP?**

No. In one `nslookup`, google.com returned multiple IPv4 and IPv6 addresses. Large sites use load balancing, so DNS can return different IPs to spread traffic across servers.

**Q2 — What happens if you ping a domain that doesn't exist?**

DNS cannot find an IP for that name. Ping fails with an error:

```
Ping request could not find host thiswebsitedoesnotexist12345.com. Please check the name and try again.
```

---

## Exercise 2 — Inspect Cookies

**Site:** https://github.com (logged in as Masoom-ui)

**Steps:** F12 → Application → Cookies → expand → click `https://github.com`

### Questions answered

| Question | Answer |
|----------|--------|
| Session/auth cookie found? | Yes — e.g. `_gh_sess` or `logged_in` (keeps you signed in) |
| HttpOnly set? | Yes |
| Secure set? | Yes |
| Expires? | Yes (future date or session-based) |

**What I learned:** Cookies are stored in the browser and sent automatically with requests. HttpOnly stops JavaScript from reading them (safer). Secure means they only travel over HTTPS.

---

## Exercise 3 — JSON in Python

**File:** `exercises/phase-00-fundamentals/module-01-internet/json_practice.py`

### Requirements checklist

| # | Requirement | Done |
|---|-------------|------|
| 1 | Book dict with title, author, year, genres (list), available (bool) | [x] |
| 2 | Convert to JSON string and print | [x] |
| 3 | Write to `book.json` | [x] |
| 4 | Read back from file | [x] |
| 5 | Print author's name only | [x] |

### Run output

```
JSON string:
{ ... "author": "Robert C. Martin", ... }
Wrote book data to book.json
Author: Robert C. Martin
```

---

## Exercise 4 — Find Your IP Addresses

### Commands run

```powershell
ipconfig
curl.exe ifconfig.me
```

### Results

| Type | IP address | Adapter / source |
|------|------------|------------------|
| Private IP | `192.168.29.25` | Wi-Fi (home network) |
| Public IP | `49.36.72.192` | ISP (what the internet sees) |

**Note:** `172.30.224.1` and `172.24.80.1` are WSL/Docker virtual adapters — not the main private IP.

### Why are they different?

My laptop has private IP `192.168.29.25` inside my home network. When I visit a website, my router sends traffic using our public IP `49.36.72.192` from the ISP. Many devices at home share one public IP through the router (NAT).

---

## Exercise 5 — Check Listening Ports

### Command run

```powershell
netstat -ano | findstr "LISTENING" | findstr "5432 5433 6379 8000"
```

### Ports found

| Port | Address | Service | Notes |
|------|---------|---------|-------|
| 5432 | 0.0.0.0 | PostgreSQL | dev-lab-postgres (Docker) |
| 5433 | 0.0.0.0 | PostgreSQL | bootcamp-postgres (Docker) |
| 6379 | 0.0.0.0 | Redis | redis-dev (Docker) |
| 8000 | 127.0.0.1 | Local web server | localhost only — PID 21820 |

**Docker PID:** 13548 manages PostgreSQL and Redis containers.

### What I learned

LISTENING means a service is ready to accept connections on that port. `0.0.0.0` accepts from any interface; `127.0.0.1` is localhost only. My bootcamp database (5433) and Redis (6379) are running and ready for later phases.

---
