# Phase 6: Authentication & JWT

## Overview

Authentication is the process of verifying **who you are**. Authorization is the process of verifying **what you're allowed to do**.

This distinction matters enormously:
- **Authentication:** "Is this really Alice?" — verifying identity
- **Authorization:** "Is Alice allowed to delete this employee record?" — verifying access

A system without proper authentication is like a bank with no ID check — anyone can walk in and claim to be anyone. A system without proper authorization is like a bank where any verified customer can access any account.

In Phase 6, you'll implement **production-grade JWT-based authentication** for the HRMS project.

---

## Why Authentication Is Critical

Authentication failures consistently rank in the OWASP Top 10 most critical web vulnerabilities. Common consequences of authentication bugs:

- **Data breach** — attackers access other users' sensitive data
- **Account takeover** — user loses control of their account
- **Privilege escalation** — a regular user gains admin access
- **Regulatory violations** — GDPR, HIPAA, PCI DSS fines for exposed user data
- **Company reputation damage** — trust is very hard to rebuild after a breach

> Security is not a feature you add at the end. It must be designed into the system from the beginning.

---

## What This Module Covers

### 🟢 Easy — Authentication Concepts ([01-easy.md](01-easy.md))
The foundational knowledge every developer must have:
- Authentication vs Authorization explained simply
- Why plain text passwords are catastrophic
- How password hashing works
- The complete Register → Login flow
- Session-based vs Token-based authentication
- What is a JWT (conceptual overview)

### 🟡 Intermediate — JWT Authentication with FastAPI ([02-intermediate.md](02-intermediate.md))
Build a complete working JWT authentication system:
- JWT structure decoded and explained
- Access tokens vs Refresh tokens
- Complete FastAPI implementation: register, login, logout, refresh, /me
- All Pydantic schemas
- OAuth2PasswordBearer dependency
- Step-by-step login flow walkthrough

### 🔴 Advanced — Production Authentication ([03-advanced.md](03-advanced.md))
What separates a secure system from a vulnerable one:
- Token blacklisting with Redis
- Refresh token rotation
- Password reset and email verification flows
- Multi-device login tracking
- OAuth2 and OpenID Connect overview
- SSO and SAML
- Security hardening checklist

---

## Libraries Used

```bash
pip install python-jose[cryptography]   # JWT encoding/decoding
pip install passlib[bcrypt]             # Password hashing
pip install python-multipart            # For OAuth2PasswordRequestForm
pip install redis                       # Token blacklisting (advanced)
```

---

## Code References

All runnable code for this phase is in `code-refs/phase-06-authentication/`:

| File | Purpose |
|------|---------|
| [auth_utils.py](../../code-refs/phase-06-authentication/auth_utils.py) | JWT and password utilities |
| [auth_router.py](../../code-refs/phase-06-authentication/auth_router.py) | All authentication endpoints |
| [dependencies.py](../../code-refs/phase-06-authentication/dependencies.py) | FastAPI auth dependencies |

---

## Prerequisites

Before starting this phase, you should be comfortable with:
- Phase 5 (Database Design) — auth requires a users table
- FastAPI route handlers and dependencies
- Pydantic models
- Environment variables and secrets management

---

## Learning Goals

By the end of Phase 6, you will be able to:
1. Explain the difference between authentication and authorization
2. Explain why passwords must be hashed, not encrypted
3. Implement bcrypt password hashing with passlib
4. Create and verify JWTs with python-jose
5. Build a complete register/login/logout/refresh flow in FastAPI
6. Implement a `get_current_user` dependency
7. Secure any endpoint with role or permission checks
8. Understand and implement refresh token rotation
9. Describe the major vulnerabilities in auth systems and how to avoid them

---

## The HRMS Auth System We're Building

```
                    ┌─────────────────────────────────────────────┐
                    │              HRMS Auth System                 │
                    └─────────────────────────────────────────────┘
                                         │
              ┌──────────────────────────┼──────────────────────────┐
              │                          │                          │
     ┌────────▼────────┐      ┌──────────▼──────────┐   ┌──────────▼──────────┐
     │  Registration    │      │       Login          │   │   Token Refresh      │
     │                 │      │                      │   │                      │
     │ POST /register  │      │ POST /login          │   │ POST /refresh        │
     │ - Validate input│      │ - Verify credentials │   │ - Validate refresh   │
     │ - Hash password │      │ - Check account      │   │ - Rotate token       │
     │ - Create user   │      │ - Issue JWT pair     │   │ - Issue new access   │
     └─────────────────┘      └──────────────────────┘   └──────────────────────┘
              
     ┌─────────────────┐      ┌──────────────────────┐   ┌──────────────────────┐
     │  Get Current    │      │    Password Reset     │   │    Token Revocation   │
     │  User           │      │                      │   │                      │
     │ GET /me         │      │ POST /forgot-password│   │ POST /logout         │
     │ - Decode JWT    │      │ POST /reset-password │   │ - Revoke refresh     │
     │ - Fetch user    │      │ - Secure token       │   │ - Clear all sessions │
     └─────────────────┘      └──────────────────────┘   └──────────────────────┘
```
