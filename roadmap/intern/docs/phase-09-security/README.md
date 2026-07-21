# Phase 9: Security

## Why Security Is Everyone's Responsibility

Security is not a feature you bolt on at the end. It is a discipline you practice from line one of code. Every engineer on every team — frontend, backend, DevOps, data — owns a slice of the attack surface.

This is not abstract. In 2021, the **average cost of a data breach was $4.24 million** (IBM Cost of a Data Breach Report). The average time to identify and contain a breach was **287 days**. That is nine months of undetected damage. For a startup, a single serious breach can be terminal — not just financially but reputationally.

---

## The Real Cost of Security Failures

| Incident | Year | Cause | Cost / Impact |
|---|---|---|---|
| Yahoo Data Breach | 2016 | Weak hashing (MD5), stolen cookies | 3 billion accounts exposed; $350M off acquisition price |
| Equifax | 2017 | Unpatched Apache Struts vulnerability | 147M records; $575M FTC settlement |
| Facebook / Cambridge Analytica | 2018 | Broken access control, over-permissioned API | 87M profiles misused; $5B FTC fine |
| Capital One | 2019 | SSRF + over-privileged IAM role | 100M customers; $80M fine |
| SolarWinds | 2020 | Supply chain / compromised build pipeline | 18,000 organizations compromised |
| Log4Shell (Log4j) | 2021 | Insecure deserialization / JNDI injection | Millions of servers globally exposed |
| Uber | 2022 | MFA fatigue + hardcoded credentials in script | Full internal network access |
| LastPass | 2022 | Compromised dev environment → encrypted vaults stolen | Ongoing fallout |

Every one of these breaches was preventable with known best practices.

---

## The OWASP Foundation

The **Open Web Application Security Project (OWASP)** is a nonprofit that produces the most widely referenced security standards in software development. Their **OWASP Top 10** — updated every few years — represents the most critical security risks to web applications based on real-world data from hundreds of organizations.

Knowing the OWASP Top 10 is considered a baseline requirement for any professional developer.

---

## What This Module Covers

### 🟢 Easy — OWASP Top 10 Explained (`01-easy.md`)
Each of the 10 most critical vulnerabilities with real breach stories, detection methods, and FastAPI/Python fixes. Every example shows the VULNERABLE code alongside the SECURE version.

### 🟡 Intermediate — API Security (`02-intermediate.md`)
- Rate limiting with slowapi (Token Bucket and Sliding Window algorithms)
- CORS configuration for production APIs
- Input validation and output encoding
- Security headers (HSTS, CSP, X-Frame-Options, etc.)
- Secrets management with Azure Key Vault and pydantic-settings

### 🔴 Advanced — Security Hardening (`03-advanced.md`)
- Encryption at rest and in transit
- Audit logging best practices
- SAST/DAST automated scanning
- Dependency vulnerability scanning
- Security in CI/CD
- Zero Trust architecture

### Code References (`code-refs/phase-09-security/`)
- `security_middleware.py` — Production-ready FastAPI security middleware
- `vulnerable_vs_secure.py` — Side-by-side comparison of insecure vs secure code

---

## Prerequisites

Before starting this module you should be comfortable with:
- FastAPI routing and dependency injection (Phase 3–4)
- Authentication and JWT tokens (Phase 6)
- Database access with SQLAlchemy (Phase 5)
- Environment variables and configuration

---

## Learning Objectives

By the end of this phase you will be able to:

1. Identify all 10 OWASP Top 10 vulnerabilities in a code review
2. Write parameterized SQL queries — never raw f-strings
3. Configure CORS correctly for a production API
4. Implement rate limiting on any FastAPI endpoint
5. Add security headers to every HTTP response
6. Store and retrieve secrets using Azure Key Vault
7. Run `bandit` and `pip-audit` as part of a CI pipeline
8. Understand what audit logging should and should not capture
9. Explain the difference between SAST and DAST
10. Articulate Zero Trust principles

---

## Security Mindset

Before touching any code in this module, internalize these two principles:

### Never Trust Input
Every piece of data that enters your system from outside — query params, request bodies, headers, file uploads, webhook payloads, database records you did not write, environment variables — is potentially hostile. Validate everything at every boundary.

### Defense in Depth
No single security control is sufficient. Layer them: input validation + parameterized queries + least-privilege DB user + WAF + rate limiting + monitoring. An attacker who bypasses one layer should hit another.

---

## Checklist: Before You Ship Any Feature

- [ ] All SQL queries use parameterized syntax (no f-strings, no string concatenation)
- [ ] All user input is validated with Pydantic models with strict field constraints
- [ ] File uploads check MIME type, file size, and extension
- [ ] No secrets in source code or version control
- [ ] Debug mode is off in production
- [ ] Error responses do not expose stack traces or internal details
- [ ] Rate limiting is applied to authentication endpoints
- [ ] Logging does not capture passwords, tokens, or PII
- [ ] CORS is restricted to known origins
- [ ] All dependencies are scanned for known CVEs

---

## How to Use This Module

Each difficulty level builds on the previous. Work through them in order:

1. Read `01-easy.md` — understand the threats conceptually
2. Read `02-intermediate.md` — implement the controls in FastAPI
3. Read `03-advanced.md` — understand advanced hardening
4. Study the code references — copy, adapt, and extend

Security is iterative. You will not implement everything at once. But knowing what the risks are means you can make informed trade-offs and prioritize accordingly.

---

## Key Python Security Libraries

| Library | Purpose | Install |
|---|---|---|
| `passlib[bcrypt]` | Password hashing (bcrypt) | `pip install passlib[bcrypt]` |
| `python-jose` or `PyJWT` | JWT creation and validation | `pip install PyJWT` |
| `bleach` | HTML sanitization | `pip install bleach` |
| `slowapi` | Rate limiting for FastAPI | `pip install slowapi` |
| `python-magic` | File MIME type detection from magic bytes | `pip install python-magic-bin` (Windows) |
| `cryptography` | AES-GCM encryption, key derivation | `pip install cryptography` |
| `bandit` | SAST — static security analysis for Python | `pip install bandit` |
| `pip-audit` | Dependency CVE scanning | `pip install pip-audit` |
| `safety` | Dependency CVE scanning (alternative) | `pip install safety` |
| `detect-secrets` | Git secret scanning | `pip install detect-secrets` |
| `pydantic-settings` | Secure configuration management | `pip install pydantic-settings` |
| `azure-keyvault-secrets` | Azure Key Vault integration | `pip install azure-keyvault-secrets azure-identity` |

---

## Common Mistakes Interns Make (and How to Avoid Them)

### Mistake 1: Returning ORM objects directly from routes

```python
# ❌ WRONG — SQLAlchemy model has __dict__ that may expose password_hash
@app.get("/users/{id}")
def get_user(id: int, db: Session = Depends(get_db)):
    return db.query(User).filter(User.id == id).first()  # Exposes ALL fields

# ✅ RIGHT — use a Pydantic response model
@app.get("/users/{id}", response_model=UserResponse)
def get_user(id: int, db: Session = Depends(get_db)) -> User:
    return db.query(User).filter(User.id == id).first()
```

### Mistake 2: Using `print()` or `logging.debug()` with sensitive data

```python
# ❌ WRONG
print(f"Processing payment for card: {card_number}")
logger.debug(f"User token: {jwt_token}")

# ✅ RIGHT — log only safe identifiers
logger.info("Processing payment for user_id=%s, last4=%s", user_id, card_number[-4:])
logger.debug("Token validation for user_id=%s", user_id)
```

### Mistake 3: Catching all exceptions silently

```python
# ❌ WRONG — swallows security exceptions (auth failures, validation errors)
try:
    result = do_sensitive_operation()
except Exception:
    pass  # Silent failure — hides attacks, bugs, and security violations

# ✅ RIGHT — log exceptions, re-raise or handle specifically
try:
    result = do_sensitive_operation()
except AuthorizationError:
    logger.warning("Auth failure for user %s", user_id)
    raise HTTPException(status_code=403)
except Exception:
    logger.error("Unexpected error in do_sensitive_operation", exc_info=True)
    raise HTTPException(status_code=500, detail="Internal error")
```

### Mistake 4: Putting secrets in `docker-compose.yml`

```yaml
# ❌ WRONG — committed to git, visible to all engineers
services:
  app:
    environment:
      DATABASE_PASSWORD: "myrealpassword"
      SECRET_KEY: "myjwtsecretkey"

# ✅ RIGHT — use a .env file (git-ignored) or secret manager
services:
  app:
    env_file:
      - .env  # Not committed to git
```

### Mistake 5: Trusting `Content-Type` for file uploads

```python
# ❌ WRONG — Content-Type is set by the client and can be forged
if file.content_type not in ("image/jpeg", "image/png"):
    raise HTTPException(400, "Invalid file type")

# ✅ RIGHT — read actual file content and check magic bytes
import magic
actual_type = magic.from_buffer(content[:2048], mime=True)
if actual_type not in ("image/jpeg", "image/png"):
    raise HTTPException(400, "Invalid file content")
```

---

## Regulatory Context

Different industries have different security compliance requirements. Even if you are not explicitly required to comply, these frameworks describe security best practices:

| Framework | Industry | Key Requirements |
|---|---|---|
| **GDPR** | Any app with EU users | Encrypt PII, right to deletion, breach notification within 72h |
| **HIPAA** | Healthcare (US) | Encrypt health data at rest and in transit, access logs |
| **PCI-DSS** | Payment card processing | Never store CVVs, encrypt card data, restrict access |
| **SOC 2** | SaaS products | Security, availability, confidentiality controls + annual audit |
| **ISO 27001** | Enterprise | Comprehensive information security management system |

As an intern, you do not need to become a compliance expert. But knowing these frameworks exist helps you understand why certain security controls exist and how seriously companies take them.

---

## Quick Self-Assessment

After completing this module, you should be able to answer yes to all of these:

- [ ] Can you identify all 10 OWASP Top 10 vulnerabilities from code review?
- [ ] Do you automatically write parameterized queries instead of f-strings in SQL?
- [ ] Can you configure CORSMiddleware correctly for a production API?
- [ ] Can you implement rate limiting on a FastAPI login endpoint?
- [ ] Do you know what security headers to add and what each does?
- [ ] Can you retrieve a secret from Azure Key Vault in Python?
- [ ] Can you run `bandit` and interpret the output?
- [ ] Can you run `pip-audit` and understand the CVE output?
- [ ] Can you explain why `pickle.loads(user_data)` is a critical vulnerability?
- [ ] Can you articulate the difference between authentication and authorization?
- [ ] Do you know what Zero Trust means and how it differs from perimeter security?
- [ ] Can you explain what audit logging should and should not capture?

---

## How to Use This Module

Each difficulty level builds on the previous. Work through them in order:

1. Read `01-easy.md` — understand the threats conceptually
2. Read `02-intermediate.md` — implement the controls in FastAPI
3. Read `03-advanced.md` — understand advanced hardening
4. Study the code references — copy, adapt, and extend

Security is iterative. You will not implement everything at once. But knowing what the risks are means you can make informed trade-offs and prioritize accordingly.
