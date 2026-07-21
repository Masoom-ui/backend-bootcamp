# 🟢 Easy — How the Internet Works

> **Module 01 | Phase 0: Software Engineering Fundamentals**

---

## Table of Contents

1. [What is the Internet?](#1-what-is-the-internet)
2. [Client-Server Architecture](#2-client-server-architecture)
3. [What Happens When You Type google.com](#3-what-happens-when-you-type-googlecom)
4. [What is an IP Address?](#4-what-is-an-ip-address)
5. [What is a Port?](#5-what-is-a-port)
6. [What is DNS?](#6-what-is-dns)
7. [HTTP vs HTTPS](#7-http-vs-https)
8. [What are JSON and XML?](#8-what-are-json-and-xml)
9. [What are Cookies?](#9-what-are-cookies)
10. [Browser Storage: LocalStorage, SessionStorage, and Cookies](#10-browser-storage)
11. [Try It Yourself — Exercises](#try-it-yourself--exercises)

---

## 1. What is the Internet?

### Plain-English Explanation

The internet is a **massive global network of computers** that are all connected to each other and can send data back and forth. When you "go online", your computer joins this network and can communicate with computers all around the world in milliseconds.

Think of it like the global postal system — but instead of physical letters, you're sending tiny parcels of data called **packets**, and instead of delivery trucks on roads, those packets travel through fiber-optic cables, satellites, and wireless signals.

### Real-World Analogy

Imagine the world's road network. You can drive from your house to a restaurant on the other side of the city because there are roads, highways, and intersections connecting everything. The internet is similar:

- **Your computer** = your house
- **Cables and wireless signals** = the roads
- **Routers** = the highway intersections that direct traffic
- **Servers** = the restaurants (places you go to get something)
- **Data packets** = cars carrying passengers

No single company owns the entire internet. It is a cooperative network of thousands of organizations — universities, corporations, governments — all agreeing to follow the same rules so they can talk to each other.

### Key Terms

| Term | What It Means |
|------|---------------|
| **Packet** | A small chunk of data. Large files are split into many packets before being sent. |
| **Router** | A device that reads the destination of a packet and forwards it in the right direction. |
| **ISP** | Internet Service Provider — the company (Comcast, AT&T, etc.) that connects your home to the internet. |
| **Bandwidth** | How much data can flow through a connection per second (like the width of a pipe). |
| **Latency** | How long it takes for a packet to travel from source to destination (like how long the drive takes). |

---

## 2. Client-Server Architecture

### Plain-English Explanation

Almost everything on the web follows a pattern called **client-server architecture**:

- The **client** is the thing asking for something (your browser, a mobile app, a Python script)
- The **server** is the thing providing something (a computer running software that responds to requests)

The client initiates communication by sending a **request**. The server receives the request, processes it, and sends back a **response**.

### Real-World Analogy

Think of a restaurant:

- **You (the customer)** = the client. You sit down and tell the waiter what you want.
- **The kitchen** = the server. It receives the order, prepares the food, and sends it back.
- **The waiter** = the network in between.
- **Your order** = the HTTP request.
- **The meal** = the HTTP response.

You (the client) always initiate. The kitchen (server) always responds. The kitchen never randomly sends food to your table without you ordering.

### ASCII Diagram

```
                        THE INTERNET
                       (the network)

  ┌─────────────┐                        ┌─────────────────────┐
  │   BROWSER   │  ──── HTTP Request ───► │      WEB SERVER     │
  │  (Client)   │                        │   e.g. google.com   │
  │             │  ◄─── HTTP Response ──  │                     │
  └─────────────┘                        └─────────────────────┘

       You                                     Google's computer
  (your laptop)                              (somewhere in a data center)
```

### More Complex Reality

In real systems there are often multiple servers involved:

```
  ┌─────────┐     ┌─────────────┐     ┌───────────┐     ┌──────────┐
  │ Browser │────►│ Load        │────►│ App       │────►│ Database │
  │         │     │ Balancer    │     │ Server    │     │ Server   │
  │         │◄────│             │◄────│           │◄────│          │
  └─────────┘     └─────────────┘     └───────────┘     └──────────┘
```

- The **load balancer** spreads traffic across multiple app servers so no single one gets overwhelmed
- The **app server** runs your Python/Node.js/Java code
- The **database server** stores persistent data

---

## 3. What Happens When You Type google.com

### The 10-Step Journey

Let's walk through exactly what happens from the moment you press Enter to when the Google homepage appears on your screen.

```
Step 1: You type "google.com" and press Enter
        ↓
Step 2: Browser checks its own DNS cache
        ↓
Step 3: Operating system checks its DNS cache (and /etc/hosts)
        ↓
Step 4: DNS resolver query sent to your ISP's DNS server
        ↓
Step 5: DNS returns: google.com → 142.250.80.46
        ↓
Step 6: Browser opens a TCP connection to 142.250.80.46 on port 443
        ↓
Step 7: TLS handshake — browser and server negotiate encryption
        ↓
Step 8: Browser sends HTTP GET request for "/"
        ↓
Step 9: Google's server sends back HTML, CSS, JavaScript
        ↓
Step 10: Browser parses and renders the page
```

### Step-by-Step Detail

**Step 1 — You type the URL**
The URL `google.com` is a human-readable name. Computers do not understand names — they only understand numbers (IP addresses). So the browser must first translate "google.com" into an IP address.

**Step 2 & 3 — Check caches**
Before asking anyone else, the browser checks if it already knows the IP address from a recent visit (cache). If not, it asks the operating system. The OS may also have a cache, or may check a file called `/etc/hosts` (on Linux/Mac) or `C:\Windows\System32\drivers\etc\hosts` (on Windows) that maps hostnames to IPs.

**Step 4 & 5 — DNS resolution**
If no cache has the answer, a DNS query goes out. Think of DNS as the phone book of the internet. You ask "what's the IP address for google.com?" and the DNS server answers.

**Step 6 — TCP connection**
Now that we have the IP address `142.250.80.46`, the browser opens a connection to port 443 (HTTPS). This involves a TCP three-way handshake (SYN → SYN-ACK → ACK) — think of it as a formal introduction before actual conversation begins.

**Step 7 — TLS handshake**
Since we're using HTTPS, the browser and server negotiate an encrypted channel. They exchange certificates and agree on encryption keys. All data from this point forward is encrypted.

**Step 8 — HTTP Request**
The browser sends: "GET me the homepage (/), I'm Chrome on Windows, I accept HTML..."

**Step 9 — Server Response**
Google's server sends back an HTTP 200 response with HTML content.

**Step 10 — Rendering**
The browser parses the HTML, discovers it needs CSS files and JavaScript files, makes additional requests for those, then lays out and paints the page.

---

## 4. What is an IP Address?

### Plain-English Explanation

An **IP address** (Internet Protocol address) is a unique number assigned to every device on a network. It is how computers find each other — like a mailing address for data.

### Real-World Analogy

Your home has a postal address: `123 Main Street, Austin, TX 78701`. Without it, no package could be delivered to you. An IP address is exactly that — a unique address that tells the network where to deliver data packets.

### IPv4 — The Original Format

IPv4 addresses look like four numbers separated by dots:

```
192.168.1.1
10.0.0.1
142.250.80.46
8.8.8.8
```

Each number (called an **octet**) is between 0 and 255. This means there are about **4.3 billion** possible IPv4 addresses — which sounded like plenty in 1983, but the internet ran out. (IPv6 was invented to solve this.)

### Real IPv4 Examples

| IP Address | What It Is |
|------------|-----------|
| `127.0.0.1` | **Localhost** — always refers to your own computer. Also known as the loopback address. When you run a local server, you visit `127.0.0.1` or `localhost` in your browser. |
| `192.168.x.x` | **Private network** — used inside your home or office network. Not routable on the public internet. |
| `10.x.x.x` | **Private network** — commonly used in corporate/cloud networks. |
| `8.8.8.8` | **Google's public DNS server** — a real, public IP address on the internet. |
| `142.250.80.46` | One of Google's web server IPs. |

### IPv6 — The Modern Format

Because IPv4 addresses ran out, we invented IPv6. It looks like this:

```
2001:0db8:85a3:0000:0000:8a2e:0370:7334
```

IPv6 uses hexadecimal (base-16) numbers separated by colons, and allows for a practically unlimited number of addresses (340 undecillion = 3.4 × 10³⁸).

### Public vs Private IP Addresses

```
               THE INTERNET (public)
                    │
                    │ Your public IP: 76.185.201.44
                    │ (assigned by your ISP)
              ┌─────┴──────┐
              │  ROUTER    │ (your home router)
              └─────┬──────┘
                    │ Your home network (private)
          ┌─────────┼──────────┐
          │         │          │
    192.168.1.2  192.168.1.3  192.168.1.4
    (your laptop) (your phone) (smart TV)
```

Your router has one public IP (visible to the internet) and hands out private IPs to your devices at home (only visible inside your home network).

---

## 5. What is a Port?

### Plain-English Explanation

An IP address tells data where to go (which computer). A **port number** tells data what door to knock on once it arrives (which program or service on that computer).

A single server machine runs many programs at once — a web server, a database, a cache, etc. Ports are how the operating system sorts incoming data and delivers it to the right program.

### Real-World Analogy

Think of an apartment building:
- The **building's address** = the IP address
- Each **apartment number** = a port number

Everyone in the building shares the same street address. But your mail gets to you specifically because of your apartment number.

### Port Numbers

Port numbers range from 0 to 65535. They are divided into:

| Range | Name | Description |
|-------|------|-------------|
| 0–1023 | Well-known ports | Reserved for standard protocols. Require admin/root to use. |
| 1024–49151 | Registered ports | Used by software applications. |
| 49152–65535 | Dynamic/ephemeral ports | Used temporarily for outbound connections. |

### Common Port Reference Table

| Port | Protocol | What Uses It |
|------|----------|-------------|
| `80` | HTTP | Unencrypted web traffic |
| `443` | HTTPS | Encrypted web traffic |
| `22` | SSH | Secure shell (remote terminal access) |
| `21` | FTP | File Transfer Protocol |
| `25` | SMTP | Email sending |
| `110` | POP3 | Email receiving |
| `143` | IMAP | Email receiving (modern) |
| `3306` | MySQL | MySQL database |
| `5432` | PostgreSQL | PostgreSQL database |
| `6379` | Redis | Redis cache/queue |
| `27017` | MongoDB | MongoDB database |
| `8000` | FastAPI/Django dev | Python web frameworks default dev server |
| `3000` | Node.js/React dev | Node.js/React development server |
| `5173` | Vite dev | Vite (frontend build tool) dev server |

### How Ports Appear in URLs

When a port is not the default for the protocol, it is shown explicitly:

```
http://localhost:8000      ← port 8000 (FastAPI dev server)
http://localhost:3000      ← port 3000 (React dev server)
http://localhost:5432      ← port 5432 (PostgreSQL)
https://api.example.com    ← port 443 (default for HTTPS, so hidden)
http://example.com         ← port 80 (default for HTTP, so hidden)
```

---

## 6. What is DNS?

### Plain-English Explanation

**DNS (Domain Name System)** is the system that translates human-readable domain names like `google.com` into machine-readable IP addresses like `142.250.80.46`.

Every time you visit a website by name, DNS is working behind the scenes to find the right IP address.

### Real-World Analogy

DNS is the internet's phone book. Before smartphones, phone books listed people's names next to their phone numbers. If you wanted to call "Pizza Hut", you looked up their name in the phone book and found their number. DNS does the same thing for domain names and IP addresses.

### How DNS Resolution Works

```
You type: google.com
                │
                ▼
    ┌───────────────────────┐
    │  Browser DNS Cache    │ ── Found? Use it. Done.
    └───────────────────────┘
                │ Not found
                ▼
    ┌───────────────────────┐
    │  OS DNS Cache         │ ── Found? Use it. Done.
    └───────────────────────┘
                │ Not found
                ▼
    ┌───────────────────────┐
    │  Recursive Resolver   │ ← Your ISP or 8.8.8.8
    │  (asks on your behalf)│
    └───────────────────────┘
                │ Not cached
                ▼
    ┌───────────────────────┐
    │  Root Name Server     │ → "I don't know, but ask .com servers"
    └───────────────────────┘
                │
                ▼
    ┌───────────────────────┐
    │  .com TLD Name Server │ → "I don't know, but ask Google's server"
    └───────────────────────┘
                │
                ▼
    ┌───────────────────────┐
    │  google.com Name      │ → "google.com = 142.250.80.46" ✓
    │  Server (Authoritative│
    └───────────────────────┘
```

### DNS Record Types

| Record Type | Purpose | Example |
|-------------|---------|---------|
| `A` | Maps domain to IPv4 address | `google.com → 142.250.80.46` |
| `AAAA` | Maps domain to IPv6 address | `google.com → 2607:f8b0:4004:c09::64` |
| `CNAME` | Alias — points to another domain | `www.google.com → google.com` |
| `MX` | Mail server for a domain | `gmail.com → mail.google.com` |
| `TXT` | Text records (used for verification) | `google-site-verification=abc123` |
| `NS` | Name servers for a domain | `google.com → ns1.google.com` |

### Checking DNS from Your Terminal

```bash
# Look up the IP address for a domain
nslookup google.com

# More detailed DNS lookup
nslookup -type=A google.com 8.8.8.8

# On Linux/Mac: dig command
dig google.com

# See all record types
dig google.com ANY
```

**Example output:**
```
Server:         8.8.8.8
Address:        8.8.8.8#53

Non-authoritative answer:
Name:   google.com
Address: 142.250.80.46
```

---

## 7. HTTP vs HTTPS

### Plain-English Explanation

**HTTP (HyperText Transfer Protocol)** is the language that browsers and web servers use to communicate. It defines how requests are formatted and how responses should look.

**HTTPS** is HTTP with a security layer on top called **TLS (Transport Layer Security)**. The "S" stands for "Secure."

### The Critical Difference

| | HTTP | HTTPS |
|--|------|-------|
| **Port** | 80 | 443 |
| **Data in transit** | Plain text — anyone who intercepts it can read it | Encrypted — interceptors see gibberish |
| **Certificate required** | No | Yes (SSL/TLS certificate) |
| **Browser indicator** | `http://` | `https://` + padlock icon |
| **Use today?** | Never for sensitive data | Always |

### Why HTTP is Dangerous

Imagine you're at a coffee shop on public Wi-Fi. With HTTP:

1. You type your username and password into a website
2. Your laptop sends this over the network as **plain text**: `username=alice&password=secret123`
3. Anyone else on the same Wi-Fi (using tools like Wireshark) can read that exact text

With HTTPS:

1. You type your username and password
2. Your laptop encrypts everything before sending it
3. The interceptor sees only: `Xk2p9mW3nQrs8eTz...` (meaningless without the key)

### Real-World Analogy

- **HTTP** = sending a postcard. The message is written openly. Anyone who handles the postcard (postal workers, nosy neighbors) can read it.
- **HTTPS** = sending a sealed, tamper-evident envelope. The message is inside and scrambled. Only the recipient has the key to unscramble it.

### Certificate Authority

HTTPS requires a certificate issued by a trusted **Certificate Authority (CA)** like Let's Encrypt, DigiCert, or Comodo. The certificate proves:

1. The server you're connecting to is actually who it says it is (not a fake)
2. Your connection to it is encrypted

When a certificate is invalid or expired, browsers show a warning like:

```
⚠️ Your connection is not private
Attackers might be trying to steal your information from example.com
```

---

## 8. What are JSON and XML?

### Plain-English Explanation

When a browser requests data from a server (or when two services communicate with each other), the data needs to be formatted in a way both sides understand. The two most common formats are:

- **JSON (JavaScript Object Notation)** — The standard format for web APIs today. Lightweight, readable.
- **XML (eXtensible Markup Language)** — Older format, still used in many enterprise and legacy systems.

### Same Data in Both Formats

Let's say we want to represent a user with a name, age, email, and a list of hobbies.

**JSON version:**

```json
{
  "user": {
    "id": 42,
    "name": "Alice Johnson",
    "age": 28,
    "email": "alice@example.com",
    "is_active": true,
    "hobbies": ["reading", "hiking", "coding"],
    "address": {
      "city": "Austin",
      "state": "TX",
      "zip": "78701"
    }
  }
}
```

**XML version:**

```xml
<?xml version="1.0" encoding="UTF-8"?>
<user>
  <id>42</id>
  <name>Alice Johnson</name>
  <age>28</age>
  <email>alice@example.com</email>
  <is_active>true</is_active>
  <hobbies>
    <hobby>reading</hobby>
    <hobby>hiking</hobby>
    <hobby>coding</hobby>
  </hobbies>
  <address>
    <city>Austin</city>
    <state>TX</state>
    <zip>78701</zip>
  </address>
</user>
```

### Comparison

| Feature | JSON | XML |
|---------|------|-----|
| **Verbosity** | Compact | Verbose (more characters) |
| **Readability** | Very easy to read | Readable but noisier |
| **Data types** | Has native types (number, boolean, null, array) | Everything is strings — types need conventions |
| **Comments** | Not supported | Supported (`<!-- comment -->`) |
| **Web API standard** | Yes — nearly universal today | Legacy systems, SOAP, some enterprise APIs |
| **File size** | Smaller | Larger |
| **Parsing in Python** | `import json` | `import xml.etree.ElementTree` |

### Working with JSON in Python

```python
import json

# Convert a Python dictionary to a JSON string
user = {
    "name": "Alice",
    "age": 28,
    "hobbies": ["reading", "hiking"]
}
json_string = json.dumps(user, indent=2)
print(json_string)
# Output:
# {
#   "name": "Alice",
#   "age": 28,
#   "hobbies": [
#     "reading",
#     "hiking"
#   ]
# }

# Convert a JSON string back to a Python dictionary
data = json.loads(json_string)
print(data["name"])   # Alice
print(data["hobbies"][0])  # reading

# Read JSON from a file
with open("data.json", "r") as f:
    data = json.load(f)

# Write JSON to a file
with open("output.json", "w") as f:
    json.dump(user, f, indent=2)
```

### JSON Data Types

| JSON Type | Example | Python Equivalent |
|-----------|---------|-------------------|
| String | `"hello"` | `str` |
| Number | `42`, `3.14` | `int`, `float` |
| Boolean | `true`, `false` | `True`, `False` |
| Null | `null` | `None` |
| Array | `[1, 2, 3]` | `list` |
| Object | `{"key": "value"}` | `dict` |

---

## 9. What are Cookies?

### Plain-English Explanation

HTTP is **stateless** — every request is independent, and by default the server has no memory of previous requests. But websites need to remember you (are you logged in? what's in your shopping cart?). **Cookies** are a small piece of data that a server sends to your browser to solve this problem.

The browser stores the cookie and sends it back automatically with every future request to that server.

### Real-World Analogy

Imagine a coffee shop gives you a loyalty card with a unique number on it. Every time you visit:
1. You show the card
2. The barista looks up your preferences and rewards in their system using your card number

The loyalty card = the cookie (stored on your side)
The barista's system = the server's database (stores your actual data using the cookie ID as a key)

### How Cookies Work

```
1. You visit login page and submit username/password

2. Server verifies credentials, creates a session,
   and sends back:
   ┌─────────────────────────────────────────────────────┐
   │ HTTP Response                                        │
   │ Status: 200 OK                                       │
   │ Set-Cookie: session_id=abc123xyz; HttpOnly; Secure   │
   └─────────────────────────────────────────────────────┘

3. Browser saves this cookie for example.com

4. On your next request to example.com:
   ┌─────────────────────────────────────────────────────┐
   │ HTTP Request                                         │
   │ GET /dashboard                                       │
   │ Cookie: session_id=abc123xyz                         │
   └─────────────────────────────────────────────────────┘

5. Server reads session_id, looks it up in its database,
   finds your user record, and knows who you are.
```

### Cookie Attributes

When a server sets a cookie, it can include attributes that control behavior:

```http
Set-Cookie: session_id=abc123; 
            Domain=example.com; 
            Path=/; 
            Expires=Wed, 21 Jul 2026 07:28:00 GMT;
            HttpOnly;
            Secure;
            SameSite=Strict
```

| Attribute | What It Does |
|-----------|-------------|
| `Domain` | Which domains can receive this cookie |
| `Path` | Which URL paths this cookie applies to |
| `Expires` / `Max-Age` | When the cookie expires. No expiry = session cookie (deleted when browser closes) |
| `HttpOnly` | Cookie cannot be accessed by JavaScript. Prevents XSS attacks. |
| `Secure` | Cookie only sent over HTTPS. |
| `SameSite` | Controls cross-site cookie sending. `Strict` = only same site. `Lax` = some cross-site allowed. `None` = all cross-site (requires `Secure`). |

### Types of Cookies

| Type | Description |
|------|-------------|
| **Session cookie** | No `Expires` attribute. Deleted when the browser is closed. |
| **Persistent cookie** | Has an `Expires` or `Max-Age`. Survives browser restarts. |
| **First-party cookie** | Set by the website you're currently visiting. |
| **Third-party cookie** | Set by a different domain (e.g., analytics, ads). Being phased out by browsers. |

---

## 10. Browser Storage

### Three Ways to Store Data in a Browser

Besides cookies, modern browsers provide two other storage mechanisms. Here's how they compare:

### Comparison Table

| Feature | Cookies | LocalStorage | SessionStorage |
|---------|---------|--------------|----------------|
| **Capacity** | ~4 KB | ~5–10 MB | ~5–10 MB |
| **Sent to server** | Yes — automatically with every request | No | No |
| **Accessible via JS** | Yes (unless `HttpOnly`) | Yes | Yes |
| **Expiry** | Set by server (`Expires`/`Max-Age`) | Never (until explicitly deleted) | Until the browser tab is closed |
| **Scope** | Domain + path | Per origin (domain + protocol + port) | Per tab per origin |
| **Survives browser restart** | If persistent cookie | Yes | No |
| **Best for** | Auth tokens, session IDs (when set server-side) | User preferences, cached data | Temporary per-tab state |

### Using LocalStorage in JavaScript

```javascript
// Store a value
localStorage.setItem("theme", "dark");
localStorage.setItem("username", "alice");

// Retrieve a value
const theme = localStorage.getItem("theme");
console.log(theme); // "dark"

// Remove one item
localStorage.removeItem("theme");

// Clear all localStorage for this origin
localStorage.clear();

// Store an object (must serialize to JSON first)
const settings = { language: "en", notifications: true };
localStorage.setItem("settings", JSON.stringify(settings));

// Retrieve and parse the object
const settings2 = JSON.parse(localStorage.getItem("settings"));
console.log(settings2.language); // "en"
```

### Using SessionStorage in JavaScript

```javascript
// Works exactly like localStorage, but data is gone when tab closes
sessionStorage.setItem("cart_temp", JSON.stringify({ item: "book", qty: 2 }));

const cart = JSON.parse(sessionStorage.getItem("cart_temp"));
console.log(cart.item); // "book"

sessionStorage.removeItem("cart_temp");
```

### When to Use Each

**Use Cookies when:**
- The server needs to know something about you (session ID, auth token that must be server-validated)
- You need `HttpOnly` security (no JavaScript access)

**Use LocalStorage when:**
- Storing user preferences (dark mode, language)
- Caching data that should survive tab/browser restarts
- Storing non-sensitive data that only the frontend needs

**Use SessionStorage when:**
- Storing temporary per-tab state (like a multi-step form across multiple pages in one tab)
- Data that should disappear when the user closes the tab

> **Security Note:** Never store passwords, credit card numbers, or sensitive tokens in LocalStorage or SessionStorage. They are accessible to any JavaScript running on the page, including malicious scripts injected via XSS attacks. Server-set `HttpOnly` cookies are much safer for auth tokens.

---

## Try It Yourself — Exercises

### Exercise 1: DNS Lookup

Open your terminal and run the following commands. Note down what IP addresses you get:

```bash
nslookup google.com
nslookup github.com
nslookup stackoverflow.com

# Try pinging them
ping google.com
```

**Questions to answer:**
- Does `google.com` always return the same IP? (Try multiple times — it may change due to load balancing)
- What happens if you ping an address that doesn't exist?

---

### Exercise 2: Inspect Cookies on a Website

1. Open your browser and go to any website you're logged into (e.g., GitHub, Twitter)
2. Open Developer Tools: `F12` (or right-click → Inspect)
3. Go to **Application** tab → **Storage** → **Cookies**
4. Look at the cookies set by the site

**Questions to answer:**
- Can you find a session or auth cookie?
- Does it have `HttpOnly` set?
- Does it have `Secure` set?
- When does it expire?

---

### Exercise 3: JSON Exercise in Python

Create a file called `json_practice.py` and write code to:

1. Create a Python dictionary representing a book with: title, author, year, genres (list), and available (boolean)
2. Convert it to a JSON string and print it
3. Write it to a file called `book.json`
4. Read it back from the file
5. Print just the author's name

```python
# Starter code — fill in the blanks
import json

book = {
    # YOUR CODE HERE
}

# 1. Convert to JSON string
# 2. Write to file
# 3. Read from file
# 4. Print the author
```

---

### Exercise 4: Find Your IP Addresses

```bash
# Your private IP (on Windows)
ipconfig

# Your private IP (on Mac/Linux)
ifconfig
# or
ip addr

# Your public IP (what the internet sees)
curl ifconfig.me
# or visit: https://whatismyipaddress.com
```

Compare your private IP (from `ipconfig`) to your public IP. Notice they are different. Why?

---

### Exercise 5: Check What's Listening on Your Ports

```bash
# Windows
netstat -ano | findstr "LISTENING"

# Mac/Linux
lsof -i -P -n | grep LISTEN
# or
ss -tlnp
```

Can you identify any familiar port numbers in the output?

---

## Summary

You now understand:

| Concept | What You Learned |
|---------|-----------------|
| Internet | A global network of connected computers communicating via packets |
| Client-Server | Browsers (clients) request, servers respond |
| URL Journey | 10 steps from typing a URL to seeing a page |
| IP Addresses | Unique numbers identifying devices; IPv4 (e.g., 192.168.1.1) and IPv6 |
| Ports | Door numbers on a server; 80=HTTP, 443=HTTPS, 5432=PostgreSQL, 6379=Redis |
| DNS | Translates domain names to IP addresses |
| HTTP vs HTTPS | HTTPS encrypts data in transit; always use it |
| JSON & XML | Data formats; JSON is standard today |
| Cookies | Small tokens stored in your browser; sent automatically with requests |
| Browser Storage | Cookies (sent to server), LocalStorage (persistent), SessionStorage (per-tab) |

**Next:** [02-intermediate.md — HTTP Deep Dive](./02-intermediate.md) →
