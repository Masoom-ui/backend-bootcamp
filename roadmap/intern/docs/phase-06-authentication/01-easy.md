# 🟢 Easy — Authentication Concepts

> **Target:** Understand the fundamentals of authentication before writing any code.
> **Time estimate:** 2–3 hours
> **No code required** — pure concepts

---

## Table of Contents

1. [Authentication vs Authorization](#1-authentication-vs-authorization)
2. [Identity, Claims, and Principal](#2-identity-claims-and-principal)
3. [Why Plain Text Passwords Are Catastrophic](#3-why-plain-text-passwords-are-catastrophic)
4. [Password Hashing vs Encryption](#4-password-hashing-vs-encryption)
5. [How bcrypt Works](#5-how-bcrypt-works)
6. [argon2 — The Modern Alternative](#6-argon2--the-modern-alternative)
7. [The Complete Register → Login Flow](#7-the-complete-register--login-flow)
8. [Session-Based vs Token-Based Auth](#8-session-based-vs-token-based-auth)
9. [What Is a JWT?](#9-what-is-a-jwt)
10. [Common Security Mistakes](#10-common-security-mistakes)

---

## 1. Authentication vs Authorization

These two words are often confused. They solve completely different problems.

### Authentication — "Who are you?"

Proving your identity to the system. Like showing your ID card at the door.

```
Examples:
- Entering your username and password
- Using Google Sign-In (OAuth)
- Scanning your fingerprint
- Using a hardware security key (YubiKey)
```

The system's question: *"Is this really the person they claim to be?"*

### Authorization — "What can you do?"

Deciding what actions an authenticated user is allowed to perform.

```
Examples:
- Alice (admin) CAN delete any employee
- Bob (HR) CAN edit employee profiles but CANNOT access payroll
- Carol (viewer) CAN read reports but CANNOT modify anything
```

The system's question: *"Does this verified user have permission to do this specific thing?"*

### The Key Difference

You can be **authenticated but not authorized**:
> Alice successfully logs in (authenticated ✓), but tries to access admin settings she doesn't have permission for (authorized ✗).

You can be **authorized without authentication** only in public systems:
> Anonymous users can read public posts (authorized ✓) but have not authenticated (✗).

```
Security check flow:
                     
  Request arrives
       │
       ▼
 ┌─────────────┐   No identity   ┌──────────────────┐
 │Authentication│ ─────────────► │ 401 Unauthorized │
 │             │                 │ "Who are you?"   │
 └──────┬──────┘                 └──────────────────┘
        │ Identity verified
        ▼
 ┌─────────────┐   No permission ┌──────────────────┐
 │Authorization│ ─────────────► │ 403 Forbidden    │
 │             │                 │ "Not allowed"    │
 └──────┬──────┘                 └──────────────────┘
        │ Access granted
        ▼
    Request handled
```

**HTTP Status codes:**
- `401 Unauthorized` — not authenticated (confusing name, but that's the standard)
- `403 Forbidden` — authenticated but not authorized

---

## 2. Identity, Claims, and Principal

These terms appear in security documentation and frameworks. Know them.

### Identity
A verified representation of who a user is. After successful login, the system creates an identity object containing:
- Who the user is (user_id)
- How they authenticated (password, OAuth, etc.)
- When they authenticated

### Claims
Statements about the user encoded in their identity. A claim is a key-value pair:

```
Claims in a JWT:
{
    "sub": "550e8400-e29b-41d4-a716-446655440000",  ← "subject" = user id
    "email": "alice@acme.com",
    "role": "admin",
    "department_id": "dept-uuid-here",
    "iat": 1700000000,   ← issued at (Unix timestamp)
    "exp": 1700003600    ← expiration (Unix timestamp)
}
```

Claims can be:
- **Standard claims** — `sub`, `iss`, `aud`, `exp`, `iat` (defined by JWT spec)
- **Custom claims** — `role`, `permissions`, `tenant_id` (whatever your app needs)

### Principal
The complete authenticated entity making a request — the user plus their identity and claims combined. When you call `get_current_user()` in FastAPI, you're retrieving the principal.

---

## 3. Why Plain Text Passwords Are Catastrophic

This is the most important security rule in web development:

> **NEVER store passwords in plain text. Not encrypted. Not encoded. HASHED.**

### What Happens When a Database Is Leaked

Data breaches happen to major companies regularly. When attackers steal a database:

**Scenario A: Plain text passwords stored** ← DO NOT DO THIS
```
Attacker downloads database dump:
id | email          | password      | credit_card
1  | alice@email.com | password123   | 4532...9876
2  | bob@email.com   | hunter2       | 5412...3421
3  | carol@email.com | Summer2024!   | 4111...0000

Attacker now has:
✗ All user passwords (instantly usable)
✗ Can log into your system as anyone
✗ 65% of users reuse passwords → attacker logs into their Gmail, bank, etc.
✗ Company faces massive GDPR fines and lawsuits
✗ News coverage destroys company reputation
✗ Every affected user's other accounts are at risk
```

**Scenario B: Passwords hashed with bcrypt** ← CORRECT
```
Attacker downloads database dump:
id | email          | password_hash
1  | alice@email.com | $2b$12$LQv3c1yqBWVHxkd0LH...
2  | bob@email.com   | $2b$12$N9qo8uLOickgx2ZMRZo...

Attacker now has:
✓ Email addresses (not ideal, but can't prevent)
✗ Cannot recover original passwords (computationally infeasible)
✗ Cannot log in anywhere with the hash alone
✗ Even if they know your password is "password123", verifying it
  takes ~100ms × billions of attempts = years of computation
```

### Real-World Examples of Plain Text Password Disasters

| Company | Year | What Happened |
|---------|------|---------------|
| RockYou | 2009 | 32M plain text passwords leaked → became the world's most-used password cracking wordlist |
| Adobe | 2013 | 153M passwords stored with weak encryption → cracked within days |
| Yahoo | 2013-2014 | 3B accounts; plain text passwords for some |
| LinkedIn | 2012 | 117M SHA-1 hashed (no salt) → cracked in days |
| Facebook | 2019 | Found they were storing millions of passwords in plain text in internal logs |

---

## 4. Password Hashing vs Encryption

Both convert passwords into unreadable text. The difference is **reversibility**.

### Encryption — Two-Way (WRONG for passwords)

```
Password  ──encrypt──►  Ciphertext
Password  ◄──decrypt──  Ciphertext

Key: "secret_key_123"
```

Encryption is designed to be **reversible**. If you store encrypted passwords and an attacker steals your encryption key, all passwords are instantly revealed. Encryption is for data you need to READ BACK (like API keys, credit card numbers).

### Hashing — One-Way (CORRECT for passwords)

```
Password  ──hash──►  Hash
               ✗ No reverse possible

"password123"  →  $2b$12$LQv3c1yqBWVHxkd0LHAkCO...
"password123"  →  $2b$12$LQv3c1yqBWVHxkd0LHAkCO...  (same input = same output)
"password124"  →  $2b$12$Xt7f2pR1qBUKhg9mIpAcYR...  (tiny change = completely different)
```

Hashing is **not reversible**. When user logs in:
1. Take their submitted password
2. Hash it with the same algorithm
3. Compare the hash to the stored hash
4. If hashes match → password is correct

You NEVER need to know the original password. You only need to check if what they submitted hashes to the same value.

### Why Not SHA-256 or MD5?

```python
import hashlib

# ❌ MD5/SHA for passwords — extremely fast = attackers can check billions per second
sha256_hash = hashlib.sha256("password123".encode()).hexdigest()
# Attackers run this at 10 BILLION hashes/second on a GPU!
# All 8-character passwords crackable in minutes.
```

Password hashing algorithms (bcrypt, argon2) are **intentionally slow**. They're designed to take ~100ms. This is not a bug — it's the security feature.

---

## 5. How bcrypt Works

bcrypt was designed in 1999 specifically for password hashing and remains excellent.

### Key Features

**1. Salted by design**
Each password gets a unique random salt automatically. Even if two users have the same password, their hashes are completely different.

```
alice's "password123" → $2b$12$uniquesaltAAAA....hashAAAA
bob's   "password123" → $2b$12$uniquesaltBBBB....hashBBBB

Different hashes! Attacker can't pre-compute a table of hashes.
```

**2. Cost factor (work factor)**
The "12" in `$2b$12$...` is the cost factor. Higher = slower = more secure.

```python
import bcrypt
import time

password = b"password123"

for cost in [10, 12, 14, 16]:
    start = time.time()
    hashed = bcrypt.hashpw(password, bcrypt.gensalt(rounds=cost))
    elapsed = time.time() - start
    print(f"Cost {cost}: {elapsed:.3f}s")

# Output:
# Cost 10: 0.107s  ← Fast enough for users, too slow for bulk cracking
# Cost 12: 0.430s  ← Good default (4x slower than 10)
# Cost 14: 1.720s  ← Very secure, user waits 1.7s at login
# Cost 16: 6.880s  ← Overkill for most applications
```

**3. Self-describing hash**
The hash contains all information needed to verify it:
```
$2b$12$LQv3c1yqBWVHxkd0LHAkCO...
│  │  │
│  │  └── 22-char salt (automatically embedded)
│  └───── Cost factor (12)
└──────── Version (2b = bcrypt)
```

### With passlib (what we use)

```python
from passlib.context import CryptContext

# Configure passlib with bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Hash a password (at registration)
hashed = pwd_context.hash("user_password_here")
# → "$2b$12$salt...hash..."

# Verify at login
is_correct = pwd_context.verify("user_password_here", hashed)
# → True

is_wrong = pwd_context.verify("wrong_password", hashed)
# → False

# passlib is timing-attack-safe (takes same time for correct and wrong passwords)
```

---

## 6. argon2 — The Modern Alternative

argon2 won the 2015 Password Hashing Competition and is the current recommendation for new systems.

**Why argon2 is better than bcrypt:**
- Memory-hard (requires lots of RAM, not just CPU time) — defeats GPU-based attacks
- Configurable memory, time, and parallelism
- More modern design

```python
from passlib.context import CryptContext

# Use argon2 instead of bcrypt
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")
# pip install argon2-cffi

# API is identical — just change the scheme
hashed = pwd_context.hash("my_password")
is_correct = pwd_context.verify("my_password", hashed)
```

**For this bootcamp, we use bcrypt** — it's well-tested, widely supported, and still secure with a cost factor of 12.

---

## 7. The Complete Register → Login Flow

### REGISTER Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         REGISTER FLOW                                     │
└─────────────────────────────────────────────────────────────────────────┘

User fills form:
  email: alice@acme.com
  password: MySecurePass@2024
  name: Alice Smith
         │
         ▼
POST /auth/register
         │
         ▼
┌─────────────────────┐
│  Validate input     │
│  - Email format     │
│  - Password length  │
│  - Required fields  │
└──────────┬──────────┘
           │ Valid
           ▼
┌─────────────────────┐
│  Check for existing │
│  user with email    │
│  SELECT * FROM      │
│  users WHERE email  │
│  = 'alice@acme.com' │
└──────────┬──────────┘
           │ No duplicate
           ▼
┌─────────────────────┐
│  Hash the password  │
│                     │
│  bcrypt.hash(       │
│    "MySecurePass"   │
│  )                  │
│  → "$2b$12$..."     │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  Insert into DB     │
│                     │
│  INSERT INTO users  │
│  (email, hash, name)│
│  VALUES (...)       │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  (Optional)         │
│  Send verification  │
│  email with token   │
└──────────┬──────────┘
           │
           ▼
    HTTP 201 Created
    { "message": "Account created" }
```

### LOGIN Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          LOGIN FLOW                                        │
└─────────────────────────────────────────────────────────────────────────┘

User submits:
  email: alice@acme.com
  password: MySecurePass@2024
         │
         ▼
POST /auth/login
         │
         ▼
┌─────────────────────┐
│  Find user by email │
│                     │
│  SELECT * FROM      │
│  users WHERE email  │
│  = 'alice@acme.com' │
└──────────┬──────────┘
           │ Found / Not found
           ▼
┌─────────────────────┐   Not found
│  Does user exist?   │ ──────────► HTTP 401 "Invalid credentials"
│                     │             (NEVER say "email not found"!)
└──────────┬──────────┘
           │ Exists
           ▼
┌─────────────────────┐   No
│  Is account active? │ ──────────► HTTP 401 "Account disabled"
└──────────┬──────────┘
           │ Yes
           ▼
┌─────────────────────┐   No match
│  Verify password    │ ──────────► HTTP 401 "Invalid credentials"
│                     │
│  bcrypt.verify(     │
│    submitted_pw,    │
│    stored_hash      │
│  )                  │
└──────────┬──────────┘
           │ Match!
           ▼
┌─────────────────────┐
│  Create JWT tokens  │
│                     │
│  access_token:      │
│    exp: +15 minutes │
│    sub: user.id     │
│    role: user.role  │
│                     │
│  refresh_token:     │
│    exp: +7 days     │
│    stored in DB     │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  Update last_login  │
│  in database        │
└──────────┬──────────┘
           │
           ▼
    HTTP 200 OK
    {
      "access_token": "eyJ...",
      "refresh_token": "eyJ...",
      "token_type": "bearer",
      "expires_in": 900
    }
```

### Using the Token

```
Every subsequent request:
         │
         ▼
GET /api/employees
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
         │
         ▼
┌─────────────────────┐
│  get_current_user   │
│  dependency         │
│                     │
│  1. Extract token   │
│     from header     │
│  2. Decode JWT      │
│  3. Verify sig      │
│  4. Check expiry    │
│  5. Load user       │
│     from DB         │
└──────────┬──────────┘
           │ Valid
           ▼
    Route handler runs
    with current_user
```

---

## 8. Session-Based vs Token-Based Auth

Two fundamentally different approaches to "remembering" a logged-in user.

### Session-Based (Traditional)

```
┌──────────────────────────────────────────────────────────────┐
│                    SESSION-BASED AUTH                          │
└──────────────────────────────────────────────────────────────┘

Login:
  Client → POST /login (email, password)
  Server → Creates session: { session_id: "abc123", user_id: "uuid", expires: ... }
  Server → Stores session in Redis/DB
  Server → Sets cookie: session_id=abc123
  
Every request:
  Client → GET /api/data (cookie: session_id=abc123)
  Server → Looks up "abc123" in session store
  Server → Gets user_id from session
  Server → Continues
```

**Pros:**
- Easy to revoke (just delete the session from storage)
- Server controls sessions completely

**Cons:**
- Server must maintain session state → harder to scale horizontally
- Session store (Redis) becomes a critical dependency
- CSRF vulnerability with cookies
- Not great for mobile apps or third-party API clients

### Token-Based / JWT (Modern)

```
┌──────────────────────────────────────────────────────────────┐
│                    TOKEN-BASED AUTH (JWT)                      │
└──────────────────────────────────────────────────────────────┘

Login:
  Client → POST /login (email, password)
  Server → Creates JWT: { user_id, role, exp } signed with secret
  Server → Returns JWT in response body (no cookie required)
  Client → Stores JWT (localStorage or memory)
  
Every request:
  Client → GET /api/data (Authorization: Bearer <jwt>)
  Server → Verifies JWT signature with secret key
  Server → Checks expiry
  Server → Extracts user_id from JWT claims
  Server → NO DATABASE LOOKUP REQUIRED (stateless!)
```

**Pros:**
- Stateless — no session storage needed
- Works across domains (great for mobile apps, SPAs, microservices)
- Self-contained — all user info in the token
- Easy to implement across distributed services

**Cons:**
- Harder to revoke (token is valid until expiry)
- Token size (larger than session cookie)
- Secret key management is critical

### Comparison

| Aspect | Session-Based | JWT/Token-Based |
|--------|--------------|-----------------|
| State | Stateful (server stores sessions) | Stateless (server stores nothing) |
| Revocation | Instant (delete session) | Difficult (wait for expiry) |
| Scalability | Needs shared session store | Easy horizontal scaling |
| Mobile-friendly | Less (cookies) | Yes (Authorization header) |
| Cross-domain | Harder | Easy |
| Best for | Traditional web apps | APIs, SPAs, mobile apps |

---

## 9. What Is a JWT?

JWT stands for JSON Web Token. It's a compact, URL-safe way to represent claims between two parties.

A JWT looks like this:
```
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c
```

It's three base64-encoded parts separated by dots:

```
HEADER.PAYLOAD.SIGNATURE
```

1. **Header** — algorithm used (`HS256`, `RS256`)
2. **Payload** — the claims (user data)
3. **Signature** — cryptographic proof of integrity

You can decode the header and payload (they're just base64, not encrypted). The signature is what prevents tampering.

> **Important:** JWTs are NOT encrypted by default. Don't put secrets in the payload! They're only signed (tamper-proof), not confidential.

We'll go deep into JWT structure in the Intermediate module.

---

## 10. Common Security Mistakes

### 🚨 Mistake 1: Storing Plain Text Passwords

```python
# ❌ CATASTROPHIC
user.password = request.password  # Never!

# ✅ CORRECT
user.password_hash = pwd_context.hash(request.password)
```

### 🚨 Mistake 2: Verbose Error Messages on Login

```python
# ❌ LEAKS INFO — tells attackers which emails are registered
if not user:
    raise HTTPException(400, "No user with that email found")
if not verify_password(password, user.hash):
    raise HTTPException(400, "Wrong password")

# ✅ CORRECT — same message regardless of what failed
if not user or not verify_password(password, user.hash if user else ""):
    raise HTTPException(401, "Invalid email or password")
```

### 🚨 Mistake 3: Using a Weak or Hardcoded Secret Key

```python
# ❌ DANGEROUS — weak key, and it's committed to git!
SECRET_KEY = "secret"
SECRET_KEY = "myapp123"

# ✅ CORRECT — strong random key from environment
import os
SECRET_KEY = os.environ.get("JWT_SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY environment variable is not set!")

# Generate a strong key: python -c "import secrets; print(secrets.token_hex(32))"
```

### 🚨 Mistake 4: Long-Lived Access Tokens

```python
# ❌ BAD — if token is stolen, attacker has access for 30 days
access_token_expires = timedelta(days=30)

# ✅ CORRECT — short-lived access tokens + refresh tokens
access_token_expires = timedelta(minutes=15)   # Short: limit damage if stolen
refresh_token_expires = timedelta(days=7)       # Long: for convenience
```

### 🚨 Mistake 5: Not Checking Token Expiry

```python
# ❌ BAD — decodes token but never checks if it's expired
payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"], options={"verify_exp": False})

# ✅ CORRECT — always verify expiration
payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
# If token is expired, this raises JWTError — let it propagate!
```

### 🚨 Mistake 6: Sensitive Data in JWT Payload

```python
# ❌ BAD — payloads are base64 encoded, not encrypted!
payload = {
    "sub": user_id,
    "credit_card": "4111111111111111",  # NEVER!
    "ssn": "123-45-6789",               # NEVER!
    "password": user.password_hash      # NEVER!
}

# ✅ CORRECT — only non-sensitive identifiers
payload = {
    "sub": str(user_id),    # User ID only
    "role": user.role,      # Role name (not sensitive)
    "iat": datetime.utcnow(),
    "exp": datetime.utcnow() + timedelta(minutes=15),
}
```
