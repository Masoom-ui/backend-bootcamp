# 🔴 Advanced — Security Hardening

This document covers the advanced security practices required for production-grade applications handling sensitive data, high-value assets, or regulatory requirements (GDPR, HIPAA, PCI-DSS).

---

## 1. Encryption

### Encryption at Rest vs In Transit

**In Transit:** Data is encrypted as it travels over a network.
- HTTPS (TLS 1.2+) encrypts all HTTP traffic
- Enforced with HSTS headers (covered in intermediate)
- Never use HTTP in production for any API

**At Rest:** Data is encrypted when stored on disk, in a database, or in object storage.
- Protects against physical theft of storage media
- Protects against database backup exposure
- Protects against insider threats with disk access but no encryption keys

Most modern databases support encryption at rest at the storage level (Azure Database for PostgreSQL, AWS RDS, etc.). However, for **highly sensitive fields** (SSNs, credit card numbers, health data), you should also encrypt at the **application level** — so even a DBA with direct database access cannot read the plaintext values.

---

### Symmetric vs Asymmetric Encryption

| | Symmetric | Asymmetric |
|---|---|---|
| Keys | One key for encrypt and decrypt | Public key (encrypt) + Private key (decrypt) |
| Speed | Very fast | Slow |
| Use case | Bulk data encryption (AES) | Key exchange, signatures (RSA, ECDSA) |
| Example algorithms | AES-256-GCM, ChaCha20-Poly1305 | RSA-2048, ECDSA-P256 |

In practice: TLS uses asymmetric crypto to exchange a symmetric session key, then AES for the bulk data. This gives you the security of asymmetric crypto with the speed of symmetric.

---

### Application-Level Field Encryption

```bash
pip install cryptography
```

```python
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import os
import secrets

class FieldEncryption:
    """
    AES-256-GCM encryption for sensitive database fields.
    
    AES-GCM provides:
    - Confidentiality (AES-256)
    - Integrity/authenticity (GCM authentication tag)
    - Nonce (prevents identical plaintexts from producing identical ciphertexts)
    
    When to use:
    - SSNs, passport numbers, national IDs
    - Credit card numbers (PANs)
    - Health/medical records
    - PII that must be searchable requires a different approach (deterministic encryption)
    """
    
    def __init__(self, key: bytes) -> None:
        if len(key) != 32:
            raise ValueError("Key must be 32 bytes (256 bits)")
        self._aesgcm = AESGCM(key)
    
    @classmethod
    def from_hex_key(cls, hex_key: str) -> "FieldEncryption":
        return cls(bytes.fromhex(hex_key))
    
    @staticmethod
    def generate_key() -> str:
        """Generate a new 256-bit key. Store in Key Vault, never in code."""
        return secrets.token_hex(32)
    
    def encrypt(self, plaintext: str) -> str:
        """
        Encrypts plaintext and returns base64-encoded ciphertext.
        Each call uses a fresh random nonce — identical plaintexts produce different ciphertexts.
        The nonce is prepended to the ciphertext (needed for decryption).
        """
        nonce = os.urandom(12)  # 96-bit nonce for GCM
        ciphertext = self._aesgcm.encrypt(nonce, plaintext.encode(), associated_data=None)
        # Store: nonce + ciphertext together
        return base64.b64encode(nonce + ciphertext).decode()
    
    def decrypt(self, encrypted: str) -> str:
        """Decrypts a value previously encrypted with encrypt()."""
        try:
            data = base64.b64decode(encrypted)
            nonce = data[:12]
            ciphertext = data[12:]
            plaintext = self._aesgcm.decrypt(nonce, ciphertext, associated_data=None)
            return plaintext.decode()
        except Exception as e:
            raise ValueError(f"Decryption failed — data may be corrupted or key may be wrong: {e}")


# Usage in SQLAlchemy model
from sqlalchemy import Column, String, Integer
from sqlalchemy.orm import DeclarativeBase, mapped_column

# Get encryption key from Key Vault
ENCRYPTION_KEY = os.environ.get("FIELD_ENCRYPTION_KEY", "")
encryptor = FieldEncryption.from_hex_key(ENCRYPTION_KEY) if ENCRYPTION_KEY else None

class UserProfile(Base):
    __tablename__ = "user_profiles"
    
    id: int = mapped_column(Integer, primary_key=True)
    user_id: int = mapped_column(Integer, nullable=False)
    
    # These fields are stored encrypted in the database
    _ssn_encrypted: str = mapped_column("ssn_encrypted", String, nullable=True)
    _phone_encrypted: str = mapped_column("phone_encrypted", String, nullable=True)
    
    @property
    def ssn(self) -> str | None:
        if self._ssn_encrypted and encryptor:
            return encryptor.decrypt(self._ssn_encrypted)
        return None
    
    @ssn.setter
    def ssn(self, value: str | None) -> None:
        if value and encryptor:
            self._ssn_encrypted = encryptor.encrypt(value)
        else:
            self._ssn_encrypted = None
```

---

### Key Rotation Strategy

Encryption keys must be rotated periodically (typically every 90–365 days for high-value data). This limits the damage if a key is ever compromised.

```python
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

@dataclass
class EncryptionKey:
    key_id: str
    key_bytes: bytes
    created_at: datetime
    retired_at: Optional[datetime] = None
    
    @property
    def is_active(self) -> bool:
        return self.retired_at is None

class KeyManager:
    """
    Multi-key encryption manager for key rotation.
    
    Key rotation process:
    1. Generate new key (new_key_id)
    2. Set new key as the CURRENT key for all new encryptions
    3. Re-encrypt all existing records with the new key (background job)
    4. Retire the old key (keep it for decryption only until re-encryption is done)
    5. Delete old key once all records are re-encrypted
    
    Each ciphertext stores the key_id it was encrypted with.
    """
    
    def __init__(self) -> None:
        self._keys: dict[str, EncryptionKey] = {}
        self._current_key_id: Optional[str] = None
    
    def add_key(self, key_id: str, key_hex: str) -> None:
        self._keys[key_id] = EncryptionKey(
            key_id=key_id,
            key_bytes=bytes.fromhex(key_hex),
            created_at=datetime.now(timezone.utc)
        )
    
    def set_current(self, key_id: str) -> None:
        if key_id not in self._keys:
            raise KeyError(f"Key '{key_id}' not found")
        self._current_key_id = key_id
    
    def encrypt(self, plaintext: str) -> str:
        """Encrypt with current key, prepend key_id to ciphertext."""
        if not self._current_key_id:
            raise RuntimeError("No current key set")
        key = self._keys[self._current_key_id]
        encryptor = FieldEncryption(key.key_bytes)
        ciphertext = encryptor.encrypt(plaintext)
        # Store key_id with ciphertext: "key_id:ciphertext"
        return f"{key.key_id}:{ciphertext}"
    
    def decrypt(self, stored: str) -> str:
        """Decrypt by extracting key_id from stored value."""
        key_id, ciphertext = stored.split(":", 1)
        if key_id not in self._keys:
            raise KeyError(f"Key '{key_id}' not found — may have been deleted prematurely")
        key = self._keys[key_id]
        encryptor = FieldEncryption(key.key_bytes)
        return encryptor.decrypt(ciphertext)
```

---

## 2. Audit Logging

### What to Log

Audit logs answer the question: "Who did what, when, and from where?" They are essential for security incident response, compliance (SOC2, HIPAA, GDPR), and debugging.

**Always log:**
- Authentication events: login, logout, login failure, password change
- Authorization failures: access denied, insufficient permissions
- Data mutations: create, update, delete (especially on sensitive resources)
- Sensitive data access: who read a SSN or medical record
- Admin actions: user creation, role changes, system configuration changes
- Security events: rate limit hit, suspicious activity patterns

**Never log:**
- Passwords (not even hashed)
- JWT tokens or session tokens
- API keys, OAuth codes
- Credit card numbers (PAN) or CVVs
- SSNs, passport numbers
- Full request/response bodies containing any of the above

### Structured Audit Logging

```python
import logging
import json
from datetime import datetime, timezone
from typing import Any, Optional
from enum import Enum
from fastapi import Request

class AuditAction(str, Enum):
    LOGIN_SUCCESS = "auth.login.success"
    LOGIN_FAILURE = "auth.login.failure"
    LOGOUT = "auth.logout"
    PASSWORD_CHANGE = "auth.password.change"
    TOKEN_REFRESH = "auth.token.refresh"
    
    USER_CREATE = "user.create"
    USER_UPDATE = "user.update"
    USER_DELETE = "user.delete"
    USER_READ = "user.read"
    
    ADMIN_ACTION = "admin.action"
    PERMISSION_DENIED = "security.permission_denied"
    RATE_LIMIT_HIT = "security.rate_limit"
    SUSPICIOUS_ACTIVITY = "security.suspicious"

class AuditLogger:
    """
    Structured audit logging using Python's standard logging module.
    Output is JSON — ship to Azure Monitor, Splunk, Datadog, or ELK stack.
    """
    
    def __init__(self) -> None:
        self._logger = logging.getLogger("audit")
    
    def log(
        self,
        action: AuditAction,
        user_id: Optional[int] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[Any] = None,
        ip_address: Optional[str] = None,
        request_id: Optional[str] = None,
        success: bool = True,
        details: Optional[dict] = None,
    ) -> None:
        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "action": action.value,
            "success": success,
            "user_id": user_id,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "ip_address": ip_address,
            "request_id": request_id,
        }
        if details:
            # Sanitize details — remove any potentially sensitive keys
            sensitive_keys = {"password", "token", "secret", "key", "credential", "ssn", "credit_card"}
            safe_details = {
                k: "[REDACTED]" if any(s in k.lower() for s in sensitive_keys) else v
                for k, v in details.items()
            }
            event["details"] = safe_details
        
        if success:
            self._logger.info(json.dumps(event))
        else:
            self._logger.warning(json.dumps(event))


audit = AuditLogger()

# Usage in a route:
@app.post("/auth/login")
async def login(request: Request, credentials: LoginRequest, db: Session = Depends(get_db)) -> dict:
    user = db.query(User).filter(User.email == credentials.email).first()
    
    if not user or not verify_password(credentials.password, user.password_hash):
        audit.log(
            action=AuditAction.LOGIN_FAILURE,
            ip_address=request.client.host if request.client else None,
            request_id=getattr(request.state, "request_id", None),
            success=False,
            details={"email": credentials.email}  # Log email only, never password
        )
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_access_token(str(user.id))
    
    audit.log(
        action=AuditAction.LOGIN_SUCCESS,
        user_id=user.id,
        ip_address=request.client.host if request.client else None,
        request_id=getattr(request.state, "request_id", None),
    )
    return {"access_token": token, "token_type": "bearer"}
```

---

### Logging Configuration

```python
import logging.config

LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {
            "format": "%(message)s",  # AuditLogger already formats as JSON
        },
        "standard": {
            "format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        }
    },
    "handlers": {
        "audit_file": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": "/var/log/app/audit.log",
            "maxBytes": 100 * 1024 * 1024,  # 100MB
            "backupCount": 10,
            "formatter": "json",
        },
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "standard",
        }
    },
    "loggers": {
        "audit": {
            "handlers": ["audit_file", "console"],
            "level": "INFO",
            "propagate": False,
        },
        "app": {
            "handlers": ["console"],
            "level": "INFO",
        }
    }
}

logging.config.dictConfig(LOGGING_CONFIG)
```

---

## 3. SAST — Static Application Security Testing

SAST analyzes your source code **without running it** to find security vulnerabilities. It's like a security-focused code linter.

### Bandit for Python

```bash
pip install bandit[toml]
```

```bash
# Scan the entire app directory
bandit -r app/ -f json -o bandit-report.json

# View results in terminal
bandit -r app/ -ll  # Only show medium and high severity

# Scan a single file
bandit app/main.py
```

**Example output:**

```
[main]  INFO    profile include tests: None
[main]  INFO    profile exclude tests: None
[main]  INFO    cli include tests: None
[main]  INFO    cli exclude tests: None
[main]  INFO    running on Python 3.10.10

>> Issue: [B608:hardcoded_sql_expressions] Possible SQL injection via string-based query construction.
   Severity: Medium   Confidence: Medium
   CWE: CWE-89 (https://cwe.mitre.org/data/definitions/89.html)
   More Info: https://bandit.readthedocs.io/en/1.7.6/plugins/b608_hardcoded_sql_expressions.html
   Location: app/users.py:45:14
```

### Configuring Bandit

```toml
# pyproject.toml
[tool.bandit]
exclude_dirs = ["tests", "migrations", "alembic"]
skips = ["B101"]  # B101 = assert_used (asserts are fine in tests)
```

### Common Bandit Findings and Fixes

```python
# B105: hardcoded_password_string
# ❌ BAD:
SECRET = "mysecret"  # bandit will flag this

# ✅ GOOD:
import os
SECRET = os.environ["SECRET_KEY"]

# B324: hashlib
# ❌ BAD: MD5 used for security purpose
import hashlib
h = hashlib.md5(data)  # bandit B324

# ✅ GOOD: Use SHA-256 for non-password hashing
h = hashlib.sha256(data)

# B506: yaml_load
# ❌ BAD:
import yaml
data = yaml.load(untrusted)  # B506

# ✅ GOOD:
data = yaml.safe_load(untrusted)

# B501/B502/B503: SSL/TLS issues
# ❌ BAD:
import ssl
context = ssl.SSLContext(ssl.PROTOCOL_SSLv2)  # Outdated protocol

# ✅ GOOD:
context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
context.minimum_version = ssl.TLSVersion.TLSv1_2
```

---

## 4. DAST — Dynamic Application Security Testing

DAST tests your running application from the outside — like an automated attacker. Unlike SAST, it can find runtime vulnerabilities.

**Tools:**
- **OWASP ZAP (Zed Attack Proxy)** — free, open source, widely used
- **Burp Suite** — industry standard (community edition is free)
- **Nuclei** — fast template-based scanner

### Running OWASP ZAP in CI

```yaml
# .github/workflows/dast.yml
name: DAST Scan
on:
  schedule:
    - cron: '0 2 * * 1'  # Run weekly on Monday at 2am

jobs:
  dast:
    runs-on: ubuntu-latest
    steps:
      - name: Start application
        run: docker-compose up -d
      
      - name: Wait for app to be ready
        run: |
          timeout 60 bash -c 'until curl -f http://localhost:8000/health; do sleep 2; done'
      
      - name: ZAP Baseline Scan
        uses: zaproxy/action-baseline@v0.10.0
        with:
          target: 'http://localhost:8000'
          fail_action: true
          issue_title: 'ZAP DAST Scan Results'
          token: ${{ secrets.GITHUB_TOKEN }}
```

---

## 5. Dependency Vulnerability Scanning

### pip-audit

```bash
pip install pip-audit
pip-audit                            # Scan installed packages
pip-audit -r requirements.txt       # Scan requirements file
pip-audit --format json -o audit.json  # JSON output for CI

# Example output:
# Name         Version  ID             Fix Versions
# Pillow       9.0.0    CVE-2022-22817  9.0.1
# urllib3      1.26.5   CVE-2021-33503  1.26.5
```

### Safety

```bash
pip install safety
safety check
safety check --json
safety check --full-report  # Includes vulnerability descriptions
```

### Automated in CI

```yaml
# .github/workflows/security.yml
name: Security
on: [push, pull_request]

jobs:
  dependency-scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.10"
      
      - name: Install dependencies
        run: pip install -r requirements.txt pip-audit safety bandit

      - name: Dependency vulnerability scan
        run: pip-audit -r requirements.txt --format json -o pip-audit-report.json
      
      - name: Safety check
        run: safety check --full-report
      
      - name: SAST scan with bandit
        run: bandit -r app/ -ll -f json -o bandit-report.json
      
      - name: Upload security reports
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: security-reports
          path: |
            pip-audit-report.json
            bandit-report.json
```

---

## 6. Security in CI/CD Pipeline

A complete secure pipeline integrates security at every stage:

```
Code Commit
    │
    ▼
Pre-commit hooks ──────── detect-secrets scan, bandit
    │
    ▼
Pull Request
    │
    ├─── SAST ──────────── bandit -r app/
    ├─── Dependency scan ── pip-audit, safety
    ├─── Secret scan ─────── detect-secrets
    ├─── Unit tests ──────── pytest --cov=app
    └─── Lint ────────────── ruff, mypy
    │
    ▼
Merge to main
    │
    ├─── Build container ── docker build
    ├─── Container scan ─── trivy image scan
    ├─── Integration tests
    └─── DAST (staging) ─── OWASP ZAP
    │
    ▼
Production Deploy
    │
    └─── Runtime monitoring ── Azure Defender, Datadog SIEM
```

### Pre-commit Hooks

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/Yelp/detect-secrets
    rev: v1.4.0
    hooks:
      - id: detect-secrets
        args: ['--baseline', '.secrets.baseline']
  
  - repo: https://github.com/PyCQA/bandit
    rev: 1.7.5
    hooks:
      - id: bandit
        args: ['-ll', '-r', 'app/']
  
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.1.0
    hooks:
      - id: ruff
        args: [--fix]
```

```bash
pip install pre-commit
pre-commit install  # Installs hooks into .git/hooks/pre-commit
```

---

## 7. Zero Trust Architecture

Zero Trust replaces the old "castle and moat" model (trust everything inside the network) with **"never trust, always verify."**

### Core Principles

1. **Verify explicitly** — Always authenticate and authorize based on all available data (identity, location, device, service, workload, data classification, anomalies)

2. **Use least privilege access** — Limit user access with Just-In-Time and Just-Enough-Access (JIT/JEA), risk-based adaptive policies, and data protection

3. **Assume breach** — Minimize blast radius for breaches. Segment access. Encrypt all traffic end-to-end. Use analytics to get visibility, drive threat detection, and improve defenses

### Zero Trust in Practice for a FastAPI Backend

```python
# 1. VERIFY EXPLICITLY — every request must present a valid token
# No implicit trust based on network location (even internal services)

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer
import jwt

async def verify_service_token(
    credentials: HTTPAuthorizationCredentials = Depends(HTTPBearer())
) -> dict:
    """For service-to-service calls, each service has its own token."""
    try:
        payload = jwt.decode(
            credentials.credentials,
            SERVICE_PUBLIC_KEY,
            algorithms=["RS256"],
            options={"require": ["exp", "iat", "sub", "scope"]}
        )
        return payload
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid service token")

# 2. LEAST PRIVILEGE — fine-grained scopes per service
# User service: scope=users:read,users:write
# Analytics service: scope=events:write  (cannot read users)
# Notification service: scope=notifications:send (cannot write users)

def require_scope(required_scope: str):
    def dependency(token_payload: dict = Depends(verify_service_token)):
        scopes = token_payload.get("scope", "").split()
        if required_scope not in scopes:
            raise HTTPException(
                status_code=403,
                detail=f"Scope '{required_scope}' required"
            )
        return token_payload
    return dependency

# 3. ASSUME BREACH — encrypt service-to-service traffic, log everything
@app.get("/internal/users/{user_id}")
async def get_user_internal(
    user_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(require_scope("users:read"))
) -> dict:
    audit.log(
        action=AuditAction.USER_READ,
        resource_type="user",
        resource_id=user_id,
        details={"source": "internal_service_api"}
    )
    # ...
```

---

## Advanced Security Checklist

- [ ] Sensitive PII fields (SSN, credit card) encrypted at application level with AES-256-GCM
- [ ] Encryption key rotation procedure documented and tested
- [ ] Encryption keys stored in Azure Key Vault — never in code or env vars
- [ ] Audit logs capture all auth events, admin actions, and sensitive data access
- [ ] Audit logs never capture passwords, tokens, or raw PII
- [ ] Bandit runs in CI — pipeline fails on medium/high severity issues
- [ ] pip-audit runs in CI — pipeline fails on known CVEs
- [ ] OWASP ZAP or Burp Suite scan on staging before major releases
- [ ] Container images scanned with Trivy before deployment
- [ ] Pre-commit hooks enforce secret scanning and SAST
- [ ] Service-to-service auth uses short-lived tokens (not API keys)
- [ ] Each microservice/module has minimum required permissions (least privilege)
- [ ] Network segmentation: database not directly internet-accessible
- [ ] Monitoring and alerting on suspicious activity (failed logins, unusual access patterns)
- [ ] Incident response plan documented and tested with tabletop exercise
