# 🔴 Advanced — SSL/TLS, TCP/UDP, and Web Security Foundations

> **Module 01 | Phase 0: Software Engineering Fundamentals**

---

## Table of Contents

1. [TCP vs UDP](#1-tcp-vs-udp)
2. [SSL/TLS — The Handshake Explained](#2-ssltls--the-handshake-explained)
3. [Certificate Authority, Keys, and Certificate Chains](#3-certificate-authority-keys-and-certificate-chains)
4. [HTTP/1.1 vs HTTP/2 vs HTTP/3](#4-http11-vs-http2-vs-http3)
5. [CORS — Cross-Origin Resource Sharing](#5-cors--cross-origin-resource-sharing)
6. [Same-Origin Policy](#6-same-origin-policy)
7. [Chrome DevTools — Network Tab Walkthrough](#7-chrome-devtools--network-tab-walkthrough)
8. [Idempotency in HTTP](#8-idempotency-in-http)
9. [Caching Headers](#9-caching-headers)
10. [Rate Limiting](#10-rate-limiting)
11. [Try It Yourself — Exercises](#try-it-yourself--exercises)

---

## 1. TCP vs UDP

### What Are Transport Protocols?

IP (Internet Protocol) gets data to the right machine. But there need to be rules about **how** data is sent — in what order, whether to retry, whether to confirm delivery. That is the job of **transport layer protocols**. The two main ones are **TCP** and **UDP**.

### TCP — Transmission Control Protocol

TCP is a **connection-oriented, reliable** protocol. Before any data is sent, a connection is established. TCP guarantees:

1. All data arrives (retransmits lost packets)
2. Data arrives in the correct order
3. No duplicate data

#### The TCP Three-Way Handshake

Before any HTTP data flows, TCP establishes a connection:

```
Client                          Server
  │                               │
  │──── SYN (seq=100) ───────────►│   "I want to connect, my seq number is 100"
  │                               │
  │◄─── SYN-ACK (seq=200,        │   "OK, my seq is 200, I acknowledge your 100"
  │           ack=101) ──────────│
  │                               │
  │──── ACK (ack=201) ───────────►│   "Acknowledged. Connection open."
  │                               │
  │     [DATA CAN NOW FLOW]       │
```

- **SYN** = "Synchronize" — I want to start a connection
- **ACK** = "Acknowledge" — I received what you sent
- **SYN-ACK** = Both simultaneously

#### TCP Features

| Feature | Description |
|---------|-------------|
| **Connection** | Required before data transfer (3-way handshake) |
| **Reliability** | Lost packets are retransmitted |
| **Ordering** | Packets arrive in order (reordered if needed) |
| **Flow control** | Adjusts sending speed based on receiver capacity |
| **Congestion control** | Reduces speed when network is congested |
| **Error checking** | Checksums on every segment |
| **Overhead** | Higher (due to all the above) |

### UDP — User Datagram Protocol

UDP is a **connectionless, fire-and-forget** protocol. No handshake, no guarantees. You send data and hope it arrives. If packets are lost or arrive out of order, UDP does nothing about it.

**Why would anyone use something that might lose data?**

Because it is **much faster** and **lower latency**. For some applications, speed matters more than perfect delivery:

- In a video call, if one frame is lost, it is better to drop it and move on than to retransmit the old frame (by the time it arrives, it is useless)
- In a game, you need to know where players are *right now*, not where they were 2 seconds ago

### Comparison Table

| Feature | TCP | UDP |
|---------|-----|-----|
| **Connection** | Connection-oriented | Connectionless |
| **Reliability** | Guaranteed delivery | No guarantee |
| **Ordering** | In-order delivery | No ordering |
| **Speed** | Slower (overhead) | Faster (low overhead) |
| **Error recovery** | Yes (retransmission) | No |
| **Use case** | When data correctness is critical | When speed is critical |
| **Header size** | 20 bytes | 8 bytes |

### When to Use Each

| Protocol | Real-World Uses |
|----------|----------------|
| **TCP** | HTTP/HTTPS (web browsing), SMTP (email), FTP (file transfer), SSH (remote login), any API call |
| **UDP** | DNS (quick lookups), video streaming (Netflix, YouTube — they use UDP underneath QUIC), live video calls (Zoom, Teams), online gaming, IoT sensor data |

```
TCP Analogy: Certified mail with tracking + signature confirmation.
             You know the letter arrived. You know it was received.
             But it takes longer.

UDP Analogy: Dropping a message in a mailbox with no tracking.
             You hope it arrives but don't wait to confirm.
             Much faster to drop and go.
```

### DNS Uses UDP

When you do a DNS lookup, it uses UDP port 53. This is why DNS queries are so fast — no 3-way handshake, just a quick send and receive. If the response exceeds 512 bytes (very large DNS responses), it falls back to TCP.

---

## 2. SSL/TLS — The Handshake Explained

### What is TLS?

**TLS (Transport Layer Security)** is the protocol that provides encryption for HTTPS. It sits between HTTP and TCP, encrypting all data before it enters the TCP layer.

> **Terminology note:** "SSL" (Secure Sockets Layer) was the original name. SSL 3.0 was deprecated due to vulnerabilities. TLS is its replacement. But people still say "SSL" colloquially when they mean TLS. "SSL certificate" = "TLS certificate."

### Goals of TLS

1. **Confidentiality** — Data is encrypted. Even if intercepted, it cannot be read.
2. **Integrity** — Data cannot be tampered with in transit without detection.
3. **Authentication** — Proves the server is who it claims to be (via certificates).

### TLS Handshake — Step-by-Step (TLS 1.3)

```
Client (Browser)                           Server (api.example.com)
      │                                           │
      │──── 1. ClientHello ──────────────────────►│
      │    (TLS version, cipher suites,            │
      │     random bytes, key share)               │
      │                                           │
      │◄─── 2. ServerHello ──────────────────────│
      │    (chosen cipher, random bytes,           │
      │     key share, certificate, signature)    │
      │                                           │
      │─── 3. Client verifies certificate ───────►│
      │    (checks CA signature, expiry,          │
      │     domain name matches)                  │
      │                                           │
      │─── 4. Both sides derive session keys ─────│
      │    (using Diffie-Hellman key exchange,    │
      │     no keys are transmitted!)             │
      │                                           │
      │──── 5. Finished (encrypted) ─────────────►│
      │                                           │
      │◄─── 6. Finished (encrypted) ─────────────│
      │                                           │
      │     [ENCRYPTED DATA FLOWS NOW]            │
      │──── HTTP GET / (encrypted) ──────────────►│
      │◄─── HTTP 200 OK (encrypted) ─────────────│
```

### Detailed Walkthrough

**Step 1 — ClientHello**

The browser says:
- "I support TLS 1.3 and TLS 1.2"
- "Here are the cipher suites I support: AES-256-GCM, ChaCha20, etc."
- "Here is my random number (used in key derivation)"
- "Here is my key share (Diffie-Hellman public value)"

**Step 2 — ServerHello**

The server responds:
- "Let's use TLS 1.3"
- "Let's use AES-256-GCM-SHA384"
- "Here is my random number"
- "Here is my key share"
- "Here is my certificate (public key + domain name + CA signature)"
- "Here is my signature proving I hold the private key matching the certificate"

**Step 3 — Certificate Verification**

The browser checks the certificate:
1. Is it signed by a Certificate Authority my browser trusts?
2. Has it expired?
3. Does the domain name in the certificate match `api.example.com`?
4. Has it been revoked (OCSP check)?

If any check fails → browser shows "Your connection is not private" warning.

**Step 4 — Key Derivation (Diffie-Hellman)**

This is the clever part. Both sides compute the same session key **without ever transmitting it**. This is called **Diffie-Hellman key exchange**:

```
Client has:  a (private), g^b (server's public value from ServerHello)
Server has:  b (private), g^a (client's public value from ClientHello)

Both compute: g^(a×b) — the same shared secret, without exchanging a or b
```

Even if someone recorded the entire TLS handshake, they cannot compute the session key without knowing `a` or `b`.

**Steps 5 & 6 — Finished**

Both sides send a "Finished" message encrypted with the new session key. This confirms the handshake succeeded.

---

## 3. Certificate Authority, Keys, and Certificate Chains

### Public Key Cryptography

TLS is built on **asymmetric cryptography** — two mathematically linked keys:

- **Private key** — kept secret on the server. Never shared. Used to sign data and decrypt.
- **Public key** — embedded in the certificate. Given to everyone. Used to verify signatures and encrypt.

What one key encrypts, only the other can decrypt.

```
Server signs with private key → Client verifies with public key
Client encrypts with public key → Server decrypts with private key
```

### X.509 Certificate

A certificate is a digital document that contains:

```
┌────────────────────────────────────────────────────────┐
│  Subject:    api.example.com                           │
│  Issuer:     Let's Encrypt Authority X3               │
│  Valid from: 2026-01-01                                │
│  Valid to:   2026-04-01                                │
│  Public Key: [2048-bit RSA key / 256-bit EC key]       │
│  Signature:  [Let's Encrypt's signature over above]    │
└────────────────────────────────────────────────────────┘
```

The certificate is signed by the issuing CA. This signature is what your browser verifies.

### Certificate Authorities (CAs)

A CA is a trusted organization that issues certificates after verifying ownership. Your browser ships with a list of ~150 trusted root CAs (Mozilla, DigiCert, Let's Encrypt, etc.).

**Certificate Chain:**

```
Root CA (DigiCert Global Root G2)
    │
    └── Intermediate CA (DigiCert SHA2 Secure Server CA)
            │
            └── End-entity cert (api.example.com)
```

Browsers trust Root CAs. Root CAs sign Intermediate CAs. Intermediate CAs sign end-entity certificates. This chain delegation allows Root CAs to stay offline (safer) while Intermediates issue certs.

### Viewing a Certificate in Your Browser

1. Navigate to any HTTPS site
2. Click the padlock icon in the address bar
3. Click "Connection is secure" → "Certificate is valid"
4. You can see: who issued it, when it expires, and the public key

### Let's Encrypt

Let's Encrypt is a free, automated, open CA run by a non-profit. It changed the web by making HTTPS certificates free and automatable. Before Let's Encrypt, certificates cost $100-$1000/year.

```bash
# Install certbot (Let's Encrypt client) on Ubuntu
sudo apt install certbot python3-certbot-nginx

# Get a certificate for your domain
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com

# Certificates auto-renew via cron job
# Expires every 90 days, auto-renewed at 60 days
```

---

## 4. HTTP/1.1 vs HTTP/2 vs HTTP/3

### The Problem HTTP/2 Solved

HTTP/1.1 (1997) had a major performance problem: **head-of-line blocking**. Each request had to wait for the previous one to complete. Browsers worked around this by opening 6 parallel TCP connections per server, but this was wasteful.

### HTTP/1.1 (1997)

```
Connection 1:  GET /index.html ──► response ──► GET /style.css ──► response
Connection 2:  GET /script.js  ──► response ──► GET /image.png ──► response
Connection 3:  (empty, wasting resources)
```

| Feature | HTTP/1.1 |
|---------|----------|
| Connections | Multiple TCP connections (6 per origin) |
| Multiplexing | No — one request per connection at a time |
| Header compression | No — headers sent in plain text each time |
| Server push | No |
| Text-based | Yes |

### HTTP/2 (2015)

HTTP/2 introduced **multiplexing** — multiple requests can be in-flight simultaneously over a **single TCP connection**.

```
Single TCP Connection:
  ──► Request 1 ──────────────────────────────────── Response 1 ─────►
  ──► Request 2 ──────────────────── Response 2 ──────────────────────►
  ──► Request 3 ──── Response 3 ──────────────────────────────────────►
  ──► Request 4 ──────────────────── Response 4 ──────────────────────►
```

| Feature | HTTP/2 |
|---------|--------|
| Connections | Single TCP connection |
| Multiplexing | Yes — many streams in parallel |
| Header compression | Yes — HPACK algorithm |
| Server push | Yes — server can push assets before browser asks |
| Binary protocol | Yes (not human-readable, but faster to parse) |
| TLS required | De facto (not technically required, but all browsers require it) |

**Still had a problem:** TCP-level head-of-line blocking. If one TCP packet is lost, all HTTP/2 streams on that connection stall.

### HTTP/3 (2022)

HTTP/3 moves from TCP to **QUIC** (Quick UDP Internet Connections) — built on UDP. QUIC provides the reliability of TCP but eliminates TCP-level head-of-line blocking by implementing independent streams at the QUIC layer.

| Feature | HTTP/3 / QUIC |
|---------|---------------|
| Transport | UDP (via QUIC) |
| Multiplexing | Yes — independent streams (no TCP head-of-line blocking) |
| Connection setup | 0-RTT or 1-RTT (faster than TLS over TCP) |
| Connection migration | Yes — connections survive IP changes (mobile handoff) |
| Built-in TLS 1.3 | Yes |
| Adoption | ~30% of the web (2026) |

### Comparison Table

| Feature | HTTP/1.1 | HTTP/2 | HTTP/3 |
|---------|----------|--------|--------|
| Year | 1997 | 2015 | 2022 |
| Transport | TCP | TCP | UDP/QUIC |
| Format | Text | Binary | Binary |
| Multiplexing | No | Yes | Yes (better) |
| Header compression | No | HPACK | QPACK |
| Server push | No | Yes | Yes |
| 0-RTT reconnect | No | No | Yes |
| Head-of-line blocking | TCP + HTTP | TCP only | None |

---

## 5. CORS — Cross-Origin Resource Sharing

### What is CORS?

CORS is a browser security mechanism that restricts web pages from making HTTP requests to a **different origin** than the one that served the web page.

### What is an "Origin"?

An origin is defined by three things:
- **Scheme** (http vs https)
- **Host** (domain)
- **Port**

```
https://app.example.com:443  ─── Origin A
https://api.example.com:443  ─── Different origin (different subdomain)
http://app.example.com:443   ─── Different origin (different scheme)
https://app.example.com:8080 ─── Different origin (different port)
```

### Why Does CORS Exist?

Without CORS restrictions, any website could make API calls to your bank:

```javascript
// Imagine you're logged into bank.com
// You visit evil.com
// evil.com runs this:
fetch("https://bank.com/api/transfer", {
    method: "POST",
    credentials: "include",  // sends your bank session cookie!
    body: JSON.stringify({ to: "attacker", amount: 10000 })
})
// Without CORS, this would succeed!
```

CORS (combined with the Same-Origin Policy) prevents this attack.

### How CORS Works — Simple Requests

For "simple" requests (GET, POST with basic headers), the browser adds an `Origin` header:

```http
GET /api/data HTTP/1.1
Host: api.example.com
Origin: https://frontend.example.com
```

The server must respond with `Access-Control-Allow-Origin`:

```http
HTTP/1.1 200 OK
Access-Control-Allow-Origin: https://frontend.example.com
Content-Type: application/json

{"data": "..."}
```

If the server does NOT include `Access-Control-Allow-Origin`, or if it does not match the request's `Origin`, the browser **blocks the response** from JavaScript.

> **Important:** The server still processes the request. CORS is a browser enforcement mechanism. The server's response is blocked from JavaScript, but the request was made. This is why CORS alone is not enough for security — your API must validate tokens too.

### Preflight Requests (OPTIONS)

For requests that could modify data (non-GET methods, or non-simple headers), the browser first sends a **preflight** OPTIONS request:

```http
OPTIONS /api/users HTTP/1.1
Host: api.example.com
Origin: https://frontend.example.com
Access-Control-Request-Method: POST
Access-Control-Request-Headers: Content-Type, Authorization
```

The server must respond with appropriate CORS headers:

```http
HTTP/1.1 200 OK
Access-Control-Allow-Origin: https://frontend.example.com
Access-Control-Allow-Methods: GET, POST, PUT, PATCH, DELETE, OPTIONS
Access-Control-Allow-Headers: Content-Type, Authorization
Access-Control-Max-Age: 86400
```

If the server's response approves the CORS request, the browser then sends the actual request.

### CORS Headers Reference

| Header | Direction | Description |
|--------|-----------|-------------|
| `Access-Control-Allow-Origin` | Response | Which origin is allowed. `*` = any, but cannot be used with credentials. |
| `Access-Control-Allow-Methods` | Response | Which HTTP methods are allowed |
| `Access-Control-Allow-Headers` | Response | Which request headers are allowed |
| `Access-Control-Max-Age` | Response | How long (seconds) to cache the preflight result |
| `Access-Control-Allow-Credentials` | Response | `true` if cookies/auth can be sent cross-origin |
| `Access-Control-Expose-Headers` | Response | Which response headers can be read by JS |
| `Origin` | Request | The origin of the page making the request |
| `Access-Control-Request-Method` | Preflight request | The method that will be used in actual request |
| `Access-Control-Request-Headers` | Preflight request | The headers that will be used in actual request |

### Configuring CORS in FastAPI (Python)

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://frontend.example.com",
        "https://staging.example.com",
        "http://localhost:3000",    # Local React dev server
        "http://localhost:5173",    # Vite dev server
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

@app.get("/api/data")
def get_data():
    return {"data": "hello"}
```

> **Security Note:** Never use `allow_origins=["*"]` in production for authenticated endpoints. The `*` wildcard cannot be combined with `allow_credentials=True`.

---

## 6. Same-Origin Policy

### What is the Same-Origin Policy?

The **Same-Origin Policy (SOP)** is a browser security rule that restricts JavaScript from reading data from a different origin. It is the broader principle; CORS is the mechanism to selectively relax it.

### What the SOP Blocks

| Action | Blocked by SOP? |
|--------|----------------|
| JavaScript reading response from different origin | Yes |
| Sending a form POST to a different origin | No (no JS reading, but CSRF can exploit this) |
| Loading an image from a different origin | No |
| Loading a CSS stylesheet from a different origin | No |
| Loading a `<script>` from a different origin | No (but JS cannot inspect cross-origin script content) |
| Reading a cookie from a different origin | Yes |
| Making an XHR/fetch request to a different origin and reading the response | Blocked unless CORS allows it |

### CORS vs SOP

```
Same-Origin Policy: The rule (you can't cross origins by default)
CORS:               The exception mechanism (server can opt-in to allow it)
```

---

## 7. Chrome DevTools — Network Tab Walkthrough

The Network tab is one of the most powerful debugging tools available. Here is how to use it effectively.

### Opening DevTools

```
Keyboard shortcut: F12
or: Right-click anywhere on page → Inspect
or: Chrome menu → More Tools → Developer Tools
```

### Network Tab Overview

```
┌─────────────────────────────────────────────────────────┐
│ [Elements] [Console] [Sources] [Network] [Performance]  │
├─────────────────────────────────────────────────────────┤
│ [●Record] [🚫Clear] [🔍Filter] [📥Preserve log] [...]   │
├─────────────────────────────────────────────────────────┤
│ All | Fetch/XHR | JS | CSS | Img | Media | Font | Doc   │
├──────┬──────┬────────┬──────────┬──────┬────────────────┤
│ Name │Status│  Type  │ Initiator│ Size │   Time         │
├──────┼──────┼────────┼──────────┼──────┼────────────────┤
│ /    │  200 │document│ Other    │ 54KB │ 203ms          │
│ api..│  200 │fetch   │ script.js│ 2.1KB│  45ms          │
│ err  │  401 │fetch   │ script.js│ 0.2KB│  12ms          │
└──────┴──────┴────────┴──────────┴──────┴────────────────┘
```

### Key Things to Inspect

**1. Filter by type:**
- Click "Fetch/XHR" to see only API calls (most useful for debugging API issues)
- Click "Doc" to see the main HTML document request
- Click "JS"/"CSS" for static assets

**2. Click any request to inspect it:**

```
Headers tab:
  ├── General (URL, method, status code, remote address)
  ├── Response Headers (what the server sent back)
  └── Request Headers (what your browser sent)

Preview tab:
  └── Nicely formatted version of the response

Response tab:
  └── Raw response body (JSON, HTML, etc.)

Timing tab:
  ├── DNS Lookup: 1ms
  ├── Initial Connection: 45ms (TCP handshake)
  ├── SSL: 23ms (TLS handshake)
  ├── Time to First Byte (TTFB): 120ms (server processing)
  └── Content Download: 15ms

Cookies tab:
  ├── Request Cookies (sent to server)
  └── Response Cookies (Set-Cookie headers)
```

**3. Waterfall view:**

The waterfall column shows the timing of each request visually. Look for:
- Sequential requests that could be parallelized
- Long TTFB (server is slow)
- Long DNS lookups (cold cache)
- Blocking render requests (large JS files loaded before HTML renders)

**4. Preserve log:**

Check "Preserve log" to keep network entries across page navigations. Essential when debugging login flows or redirects.

**5. Throttling:**

Use the throttling dropdown (default: "No throttling") to simulate slow connections:
- "Fast 4G" — simulates mobile on LTE
- "Slow 4G" — simulates poor mobile connection
- "3G" — older mobile networks

**6. Right-click a request → "Copy as cURL"**

This copies the exact curl command to reproduce the request in your terminal — headers, cookies, and body included. Invaluable for debugging API issues:

```bash
# Copied from DevTools:
curl 'https://api.example.com/users/42' \
  -H 'accept: application/json' \
  -H 'authorization: Bearer eyJhbGci...' \
  -H 'user-agent: Mozilla/5.0 ...' \
  --compressed
```

---

## 8. Idempotency in HTTP

### Definitions

- **Safe** method: Does not modify server state. Can be called freely without side effects. (GET, HEAD, OPTIONS)
- **Idempotent** method: Calling it multiple times has the same effect as calling it once. `f(f(x)) = f(x)` (GET, HEAD, OPTIONS, PUT, DELETE)

### Why Idempotency Matters

Network errors happen. When a request fails, your code often retries. If your retry creates a second record because the first request actually succeeded (you just didn't receive the response), you have a bug.

```
Scenario: POST /api/orders
1. Your code sends the request
2. Server processes it, creates order #1234, prepares response
3. Network hiccup — response is lost
4. Your code times out, retries
5. Server creates order #1235
6. User is charged twice

Solution: Make your POST idempotent using an idempotency key:

POST /api/orders
Idempotency-Key: f47ac10b-58cc-4372-a567-0e02b2c3d479

Server: "I've seen this key before, return the same response as before"
(Does not create a second order)
```

### Method Idempotency Table

| Method | Safe | Idempotent | Notes |
|--------|------|-----------|-------|
| GET | Yes | Yes | Read-only; identical calls return same data |
| HEAD | Yes | Yes | Same as GET but no body |
| OPTIONS | Yes | Yes | Only asks about capabilities |
| PUT | No | Yes | Replacing a resource with same data = same result |
| DELETE | No | Yes | Deleting something that's already deleted = still "deleted" |
| POST | No | No | Creates a new resource each time (unless idempotency key) |
| PATCH | No | Depends | Depends on implementation |

### Practical Example

```python
import httpx
import uuid

# POST is NOT idempotent — use idempotency key for safe retries
def create_order_safely(order_data: dict) -> dict:
    idempotency_key = str(uuid.uuid4())
    
    for attempt in range(3):
        try:
            response = httpx.post(
                "https://api.example.com/orders",
                json=order_data,
                headers={"Idempotency-Key": idempotency_key},
                timeout=10.0
            )
            return response.json()
        except httpx.TimeoutException:
            if attempt == 2:
                raise
            # Retry with same idempotency key — safe!

# PUT is idempotent — safe to retry without idempotency key
def update_profile(user_id: int, profile_data: dict) -> dict:
    for attempt in range(3):
        try:
            response = httpx.put(
                f"https://api.example.com/users/{user_id}",
                json=profile_data,
                timeout=10.0
            )
            return response.json()
        except httpx.TimeoutException:
            if attempt == 2:
                raise
            # Retry safely — PUT is idempotent
```

---

## 9. Caching Headers

Caching is storing a copy of a response so you do not have to fetch it again. Done correctly, it dramatically improves performance.

### Cache-Control

The most important caching header. Controls where and how long responses are cached.

**Common Cache-Control values:**

| Value | Meaning |
|-------|---------|
| `max-age=3600` | Cache for 3600 seconds (1 hour) |
| `no-cache` | Must revalidate with server before using cache (still can cache) |
| `no-store` | Do not cache this at all |
| `private` | Only the user's browser can cache (not CDN or proxy) |
| `public` | Any cache (browser + CDN + proxy) can cache |
| `must-revalidate` | Once stale, must revalidate. Do not serve stale data. |
| `immutable` | This response will never change. Don't even check. (Use with content-hashed filenames) |
| `s-maxage=86400` | Overrides max-age for shared caches (CDNs) only |

**Examples by resource type:**

```http
# HTML pages — short cache, revalidate
Cache-Control: no-cache, must-revalidate

# API responses — don't cache sensitive data
Cache-Control: no-cache, no-store, private

# Static assets with hashed filenames (e.g., main.abc123.js)
Cache-Control: public, max-age=31536000, immutable

# Images that rarely change
Cache-Control: public, max-age=86400

# User-specific data
Cache-Control: private, max-age=300
```

### ETag (Entity Tag)

An ETag is a unique identifier (like a hash) for a specific version of a resource. Used for **conditional requests** — only send the full response if the content has changed.

**First request:**
```http
GET /api/users/42 HTTP/1.1
```

```http
HTTP/1.1 200 OK
ETag: "abc123def456"
Cache-Control: max-age=60

{"id": 42, "name": "Alice"}
```

**After 60 seconds, browser revalidates:**
```http
GET /api/users/42 HTTP/1.1
If-None-Match: "abc123def456"
```

If user hasn't changed:
```http
HTTP/1.1 304 Not Modified
ETag: "abc123def456"
```

The browser uses its cached copy. Zero data transferred! If the user changed, server returns 200 with new ETag and new data.

### Last-Modified

Similar to ETag but uses a timestamp instead of a hash.

**First request:**
```http
HTTP/1.1 200 OK
Last-Modified: Sun, 20 Jul 2026 08:00:00 GMT
Cache-Control: max-age=3600

{"id": 42, "name": "Alice"}
```

**Revalidation request:**
```http
GET /api/users/42 HTTP/1.1
If-Modified-Since: Sun, 20 Jul 2026 08:00:00 GMT
```

If not modified:
```http
HTTP/1.1 304 Not Modified
```

**ETag vs Last-Modified:**

| | ETag | Last-Modified |
|-|------|---------------|
| **Precision** | Exact (content hash) | 1-second granularity |
| **Multiple changes** | Always different | Same if changed and changed back within 1s |
| **Preferred** | Yes | Fallback if ETag too expensive |

---

## 10. Rate Limiting

### What is Rate Limiting?

Rate limiting restricts how many requests a client can make in a given time window. It protects APIs from:
- **Abuse** — scrapers, bots, bad actors
- **Accidental overload** — buggy client code in infinite loops
- **DDoS** — distributed denial-of-service attacks

### Common Rate Limiting Algorithms

**Fixed Window:**
```
Allow 100 requests per minute.
Window resets at :00, :01, :02, etc.
Problem: 100 at :59 + 100 at :00 = 200 requests in 1 second.
```

**Sliding Window:**
```
Count requests in the last 60 seconds from now.
More accurate. Prevents burst at window boundary.
```

**Token Bucket:**
```
Bucket holds N tokens. Each request consumes 1 token.
Tokens refill at a fixed rate (e.g., 10/second).
Allows burst up to bucket size, then limits to refill rate.
Used by: AWS, most cloud providers.
```

**Leaky Bucket:**
```
Requests flow in at any rate but drain out at a fixed rate.
Guarantees a steady output rate.
Used for: traffic shaping.
```

### Rate Limit Response Headers

When a server rate limits you, it returns **429 Too Many Requests** and typically includes:

```http
HTTP/1.1 429 Too Many Requests
Content-Type: application/json
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1721474460
Retry-After: 47

{
  "error": "Rate limit exceeded",
  "message": "Too many requests. Retry after 47 seconds.",
  "retry_after": 47
}
```

| Header | Value | Meaning |
|--------|-------|---------|
| `X-RateLimit-Limit` | `100` | Max requests allowed per window |
| `X-RateLimit-Remaining` | `0` | Requests remaining in current window |
| `X-RateLimit-Reset` | `1721474460` | Unix timestamp when window resets |
| `Retry-After` | `47` | Seconds to wait before retrying |

### Handling Rate Limits in Python

```python
import requests
import time

def make_request_with_retry(url, headers, max_retries=3):
    """Make a request, respecting rate limits with exponential backoff."""
    
    for attempt in range(max_retries):
        response = requests.get(url, headers=headers)
        
        if response.status_code == 429:
            retry_after = int(response.headers.get("Retry-After", 60))
            print(f"Rate limited. Waiting {retry_after} seconds...")
            time.sleep(retry_after)
            continue
        
        if response.status_code == 200:
            # Log remaining quota
            remaining = response.headers.get("X-RateLimit-Remaining")
            if remaining:
                print(f"Rate limit remaining: {remaining}")
            return response.json()
        
        # Other errors — raise
        response.raise_for_status()
    
    raise Exception("Max retries exceeded due to rate limiting")
```

### Rate Limiting Headers from Major APIs

```python
# Azure OpenAI rate limits
# Returns headers like:
# x-ratelimit-remaining-requests: 99
# x-ratelimit-remaining-tokens: 89500
# x-ratelimit-reset-requests: 2026-07-20T10:31:00Z
# x-ratelimit-reset-tokens: 2026-07-20T10:30:00.6Z

# GitHub API
# Returns headers like:
# X-RateLimit-Limit: 60
# X-RateLimit-Remaining: 59
# X-RateLimit-Reset: 1372700873 (Unix timestamp)
```

---

## Try It Yourself — Exercises

### Exercise 1: Inspect TLS Certificate Details

1. Open Chrome/Firefox and navigate to `https://github.com`
2. Click the padlock → "Connection is secure" → "Certificate is valid"
3. Answer these questions:
   - Who issued the certificate?
   - When does it expire?
   - What is the public key algorithm and size?
   - Is there an intermediate CA? What is its name?

---

### Exercise 2: Trigger and Inspect a CORS Error

```javascript
// Open Chrome DevTools Console on any non-API website (e.g., google.com)
// Paste and run this:

fetch("https://jsonplaceholder.typicode.com/posts/1")
  .then(r => r.json())
  .then(console.log)
  .catch(console.error);

// This should succeed (jsonplaceholder allows all origins)

// Now try one that doesn't allow CORS:
fetch("https://api.github.com/users/octocat", {
    headers: { "X-Custom-Header": "test" }
})
.then(r => r.json())
.then(console.log)
.catch(console.error);

// Watch the Network tab for the preflight OPTIONS request
```

---

### Exercise 3: Observe Caching in DevTools

1. Open DevTools → Network tab
2. Navigate to a website (e.g., `https://github.com`)
3. Hard reload (Ctrl+Shift+R) — watch all resources load fresh
4. Normal reload (Ctrl+R) — notice which resources show "(from cache)" or "(from disk cache)"
5. Click on a cached resource and look at its headers:
   - What `Cache-Control` value does it have?
   - Is there an `ETag`?
   - Is there a `Last-Modified`?

---

### Exercise 4: Simulate Rate Limiting

Write Python code that calls an API in a loop and handles rate limits:

```python
import requests
import time

def fetch_all_users():
    """Fetch 100 users from JSONPlaceholder, respecting rate limits."""
    results = []
    
    for user_id in range(1, 11):
        url = f"https://jsonplaceholder.typicode.com/users/{user_id}"
        
        for attempt in range(3):
            response = requests.get(url)
            
            if response.status_code == 200:
                results.append(response.json())
                break
            elif response.status_code == 429:
                wait = int(response.headers.get("Retry-After", 5))
                print(f"Rate limited! Waiting {wait}s...")
                time.sleep(wait)
            else:
                print(f"Error {response.status_code} for user {user_id}")
                break
        
        # Be polite — small delay between requests
        time.sleep(0.1)
    
    return results

users = fetch_all_users()
print(f"Fetched {len(users)} users")
for user in users:
    print(f"  - {user['name']}: {user['email']}")
```

---

### Exercise 5: Understand TCP with Wireshark (Optional)

If you want to see the TCP handshake and TLS in action at the packet level:

1. Download Wireshark (https://www.wireshark.org) — free, open-source
2. Start a capture on your network interface
3. Navigate to `http://example.com` (HTTP, not HTTPS, so you can read the data)
4. Stop the capture and filter: `tcp.port == 80`
5. Look for: SYN → SYN-ACK → ACK → HTTP GET → HTTP response → FIN/RST

> **Note:** On HTTPS sites you will see the TLS handshake but not the encrypted content, which is expected behavior.

---

## Summary

| Concept | Key Takeaway |
|---------|-------------|
| TCP | Reliable, ordered, connection-based. Used for HTTP, SSH, FTP |
| UDP | Fast, unreliable, connectionless. Used for DNS, video, gaming |
| TCP Handshake | SYN → SYN-ACK → ACK before any data flows |
| TLS Handshake | Certificate verification + key derivation via Diffie-Hellman |
| Certificate Chain | Root CA → Intermediate CA → End-entity cert |
| HTTP/2 | Multiplexed streams over single TCP, header compression |
| HTTP/3 | QUIC (UDP-based), eliminates TCP head-of-line blocking |
| CORS | Browser enforces cross-origin restrictions; server opts in via headers |
| Preflight | OPTIONS request before modifying cross-origin requests |
| Same-Origin Policy | JS cannot read responses from different origins by default |
| Idempotency | Safe methods don't modify state; idempotent = multiple calls = same result |
| ETag | Content hash for conditional requests; 304 = use cache |
| Cache-Control | `max-age`, `no-cache`, `immutable`, `private/public` |
| Rate Limiting | 429 = too many requests; use `Retry-After` and exponential backoff |

**You have completed Module 01 — The Internet!**

Next: [Module 02 — Git →](../../module-02-git/README.md)
