# 🟡 Intermediate — API Security

This document covers the practical controls you need to implement in every production FastAPI application. Each section explains the concept, the threat model, and provides complete, runnable code.

---

## 1. Rate Limiting

### What Is Rate Limiting and Why Does It Matter?

Rate limiting restricts how many requests a client can make in a given time window. Without it:

- An attacker can try **millions of passwords** against your login endpoint (credential stuffing / brute force)
- A misbehaving client or bot can exhaust your server resources (application-layer DoS)
- A scraped API exposes all your data to competitors in hours
- Expensive LLM/ML API calls get exploited

Rate limiting is the difference between a login endpoint that takes 10 years to brute-force and one that takes 10 minutes.

---

### Algorithm 1: Token Bucket

The Token Bucket algorithm is the most common rate limiting strategy. Imagine a bucket that holds tokens:

- The bucket has a max capacity of `N` tokens
- Tokens are added at a constant rate (e.g., 10 tokens per second)
- Each request consumes one token
- If the bucket is empty, the request is rejected (429)

**Properties:**
- Allows short bursts (up to `N` requests instantly if bucket is full)
- Smooths out sustained high traffic
- Simple to understand and implement

```
Time:     0s         1s         2s         3s
Tokens:   [10]  → [9] → [8] → ... → [0] → REJECT
Refill:   Every 1s: +1 token (up to max)
```

---

### Algorithm 2: Sliding Window

The Sliding Window algorithm tracks requests in a rolling time window:

- Keep a timestamp log of all requests from a client
- On each request, discard timestamps older than the window (e.g., 60 seconds)
- Count remaining timestamps — if count ≥ limit, reject
- Otherwise, add current timestamp and allow

**Properties:**
- More precise than Fixed Window (no "double spend" at window boundaries)
- Slightly higher memory use (stores timestamps)
- Better for burst prevention

```
Window: 60 seconds
Limit: 100 requests

t=0:   requests=[t0]         → 1  requests → ALLOW
t=30:  requests=[t0..t30]    → 50 requests → ALLOW
t=59:  requests=[t0..t59]    → 100 requests → ALLOW
t=60:  requests=[t1..t60]    → 100 (t0 slides out) → ALLOW
t=61:  requests=[t2..t61]    → 100 (still full) → REJECT
```

---

### Implementing Rate Limiting with slowapi

```bash
pip install slowapi redis
```

**Basic setup:**

```python
# app/main.py
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

# Key function: identifies clients by their IP address
limiter = Limiter(key_func=get_remote_address)

app = FastAPI()
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)
```

**Applying limits per endpoint:**

```python
from fastapi import APIRouter, Depends, Request, HTTPException
from slowapi import Limiter
from slowapi.util import get_remote_address
from app.auth import get_current_user
from app.models import User

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)

# ✅ Strict limit on authentication endpoints — prevent brute force
@router.post("/auth/login")
@limiter.limit("5/minute")      # 5 attempts per IP per minute
async def login(request: Request, credentials: LoginRequest) -> dict:
    # ... authentication logic
    pass

# ✅ Moderate limit on registration — prevent spam account creation
@router.post("/auth/register")
@limiter.limit("3/hour")
async def register(request: Request, data: RegisterRequest) -> dict:
    pass

# ✅ More lenient for general API calls
@router.get("/posts")
@limiter.limit("100/minute")
async def list_posts(request: Request) -> list:
    pass

# ✅ Strict limit on password reset — prevent enumeration
@router.post("/auth/forgot-password")
@limiter.limit("3/hour")
async def forgot_password(request: Request, email: str) -> dict:
    pass
```

---

### Redis-Backed Rate Limiting

In-memory rate limiting does not work when you have multiple server instances (load balancing). Use Redis as a shared store:

```python
from slowapi import Limiter
from slowapi.util import get_remote_address
import redis

# ✅ Redis-backed limiter — shared across all server instances
redis_client = redis.from_url(
    "redis://localhost:6379",
    encoding="utf-8",
    decode_responses=True
)

limiter = Limiter(
    key_func=get_remote_address,
    storage_uri="redis://localhost:6379",  # slowapi uses limits library under the hood
)
```

With the `limits` library for more control:

```python
from limits import storage, strategies, parse

# ✅ Sliding window counter backed by Redis
redis_storage = storage.RedisStorage("redis://localhost:6379")
moving_window = strategies.MovingWindowRateLimiter(redis_storage)
rate = parse("5/minute")

def check_rate_limit(client_id: str) -> bool:
    """Returns True if request is allowed, False if rate limited."""
    return moving_window.hit(rate, "login", client_id)
```

---

### Per-User vs Per-IP Rate Limiting

```python
from fastapi import Request, Depends
from app.auth import get_current_user_optional
from app.models import User

def get_rate_limit_key(request: Request) -> str:
    """
    Use user ID if authenticated, IP address if anonymous.
    Prevents a single bad actor from affecting other users on shared IPs (offices, NAT).
    """
    # Check for authenticated user in request state (set by auth middleware)
    user_id = getattr(request.state, "user_id", None)
    if user_id:
        return f"user:{user_id}"
    return f"ip:{request.client.host}"

limiter = Limiter(key_func=get_rate_limit_key)

# ✅ Authenticated users get higher limits
@router.get("/api/data")
@limiter.limit("1000/hour")
async def get_data(request: Request) -> list:
    pass
```

---

## 2. CORS (Cross-Origin Resource Sharing)

### The Same-Origin Policy

Browsers enforce the **Same-Origin Policy** by default: JavaScript on `https://myapp.com` cannot make AJAX requests to `https://api.myapp.com` unless the API explicitly allows it. This protects users from malicious websites silently reading their data from other sites.

An **origin** is defined as: `scheme + hostname + port`. Any difference in these three constitutes a cross-origin request.

CORS is the mechanism by which servers grant exceptions to the same-origin policy.

### How CORS Works

1. Browser sends a **preflight** OPTIONS request with `Origin: https://myapp.com`
2. Server responds with `Access-Control-Allow-Origin: https://myapp.com`
3. Browser reads the response headers and decides whether to allow the actual request
4. If allowed, the browser sends the actual GET/POST/etc request

### CORSMiddleware in FastAPI

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os

app = FastAPI()

# ✅ PRODUCTION CORS configuration
ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS",
    "https://myapp.com,https://www.myapp.com"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,      # ✅ Explicit allowlist, from env
    allow_credentials=True,              # Required if using cookies or Authorization headers
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    max_age=600,                         # Cache preflight response for 10 minutes
    expose_headers=["X-Request-ID"],     # Headers JS can read from response
)
```

### Common CORS Mistakes

```python
# ❌ VULNERABLE — allows any origin, including attacker.com
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,  # THIS COMBINATION IS INVALID and ignored by browsers
    # but signals total lack of security thought
)

# ❌ VULNERABLE — dynamic origin reflection without validation
@app.middleware("http")
async def bad_cors(request: Request, call_next):
    response = await call_next(request)
    origin = request.headers.get("origin", "")
    response.headers["Access-Control-Allow-Origin"] = origin  # ❌ Reflects any origin
    return response
```

### CORS for Development vs Production

```python
# config.py
from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    ENVIRONMENT: str = "production"
    ALLOWED_ORIGINS: List[str] = ["https://myapp.com"]
    
    @property
    def cors_origins(self) -> List[str]:
        if self.ENVIRONMENT == "development":
            return ["http://localhost:3000", "http://localhost:5173"]
        return self.ALLOWED_ORIGINS

settings = Settings()

# In main.py:
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

## 3. Input Validation & Output Encoding

### Pydantic as First Line of Defense

Pydantic models are your primary input validation layer. Define them with strict constraints — do not accept arbitrary data.

```python
from pydantic import BaseModel, EmailStr, field_validator, Field
from typing import Optional
import re

class UserCreate(BaseModel):
    email: EmailStr                             # ✅ Validates email format
    username: str = Field(
        min_length=3,
        max_length=50,
        pattern=r'^[a-zA-Z0-9_-]+$'           # ✅ Only alphanumeric, underscore, dash
    )
    password: str = Field(min_length=8, max_length=128)
    display_name: Optional[str] = Field(default=None, max_length=100)
    
    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not re.search(r'[A-Z]', v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not re.search(r'[a-z]', v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not re.search(r'\d', v):
            raise ValueError("Password must contain at least one digit")
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            raise ValueError("Password must contain at least one special character")
        return v

class PostCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=50000)
    tags: list[str] = Field(default=[], max_length=10)  # Max 10 tags
    
    @field_validator("tags")
    @classmethod
    def validate_tags(cls, v: list[str]) -> list[str]:
        for tag in v:
            if len(tag) > 50:
                raise ValueError(f"Tag '{tag}' exceeds 50 characters")
            if not re.match(r'^[a-zA-Z0-9-]+$', tag):
                raise ValueError(f"Tag '{tag}' contains invalid characters")
        return v
```

---

### Validating File Uploads

File uploads are a common attack vector. Attackers upload PHP shells, malware, or files with path traversal names (`../../etc/passwd`).

```python
import mimetypes
import magic  # pip install python-magic-bin (Windows) or python-magic (Linux/Mac)
import hashlib
from fastapi import UploadFile, HTTPException
from pathlib import Path
import os
import uuid

MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
UPLOAD_DIR = Path("/secure/uploads")  # Outside web root, no direct access

async def validate_and_save_upload(file: UploadFile) -> str:
    # ✅ Check file extension
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File extension '{ext}' not allowed. Allowed: {ALLOWED_EXTENSIONS}"
        )
    
    # ✅ Read file content (enforce size limit)
    content = await file.read(MAX_FILE_SIZE_BYTES + 1)
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds maximum size of {MAX_FILE_SIZE_BYTES // (1024*1024)}MB"
        )
    
    # ✅ Check actual MIME type from file magic bytes — not just Content-Type header
    # The Content-Type header can be forged. Magic bytes cannot.
    actual_mime = magic.from_buffer(content, mime=True)
    if actual_mime not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"File content type '{actual_mime}' not allowed"
        )
    
    # ✅ Generate a random filename — never use the user-supplied filename
    # User-supplied names can contain path traversal: "../../../../etc/crontab"
    safe_filename = f"{uuid.uuid4().hex}{ext}"
    
    # ✅ Resolve final path and verify it stays inside UPLOAD_DIR
    final_path = UPLOAD_DIR / safe_filename
    if not str(final_path.resolve()).startswith(str(UPLOAD_DIR.resolve())):
        raise HTTPException(status_code=400, detail="Invalid file path")
    
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    final_path.write_bytes(content)
    
    return safe_filename


@app.post("/upload/avatar")
async def upload_avatar(
    file: UploadFile,
    current_user: User = Depends(get_current_user)
) -> dict:
    filename = await validate_and_save_upload(file)
    return {"filename": filename, "url": f"/media/{filename}"}
```

---

### Sanitizing HTML Input

When you must accept HTML (rich text editors, blog CMS):

```python
import bleach
from pydantic import BaseModel, field_validator

ALLOWED_TAGS = [
    "p", "br", "b", "i", "em", "strong", "a", "ul", "ol", "li",
    "h1", "h2", "h3", "h4", "blockquote", "code", "pre"
]
ALLOWED_ATTRIBUTES = {
    "a": ["href", "title", "rel"],
    # Note: href values can contain javascript: — bleach handles this with clean_url
}
ALLOWED_PROTOCOLS = ["http", "https", "mailto"]

def sanitize_html(raw: str) -> str:
    return bleach.clean(
        raw,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        protocols=ALLOWED_PROTOCOLS,
        strip=True,          # Remove disallowed tags entirely
        strip_comments=True  # Remove HTML comments
    )

class RichTextPost(BaseModel):
    title: str
    body: str
    
    @field_validator("body")
    @classmethod
    def sanitize_body(cls, v: str) -> str:
        return sanitize_html(v)
```

---

### Parameterized Queries with SQLAlchemy

```python
from sqlalchemy import text
from sqlalchemy.orm import Session

# ❌ VULNERABLE — never do this
def get_user_dangerous(db: Session, email: str):
    return db.execute(f"SELECT * FROM users WHERE email = '{email}'").fetchone()

# ✅ SECURE — text() with bound parameters
def get_user_by_email(db: Session, email: str):
    result = db.execute(
        text("SELECT id, email, username FROM users WHERE email = :email"),
        {"email": email}  # Passed as a separate dict, never interpolated
    )
    return result.fetchone()

# ✅ EVEN BETTER — use the ORM (parameterized automatically)
def get_user_by_email_orm(db: Session, email: str):
    return db.query(User).filter(User.email == email).first()

# ✅ For complex filtering with dynamic columns (rare, be careful):
from sqlalchemy import Column
from typing import Any

def safe_filter(db: Session, filters: dict[str, Any]) -> list:
    query = db.query(User)
    allowed_columns = {"email", "username", "role"}  # Allowlist column names
    for column_name, value in filters.items():
        if column_name not in allowed_columns:
            raise ValueError(f"Invalid filter column: {column_name}")
        column: Column = getattr(User, column_name)
        query = query.filter(column == value)
    return query.all()
```

---

## 4. API Security Headers

Security headers are HTTP response headers that instruct the browser on how to handle your content. They are a cheap, high-value defense layer.

### The Important Headers

| Header | Purpose |
|---|---|
| `X-Content-Type-Options: nosniff` | Prevents browsers from "sniffing" content type — forces them to respect Content-Type |
| `X-Frame-Options: DENY` | Prevents your site from being embedded in an iframe (clickjacking defense) |
| `Strict-Transport-Security` | Forces HTTPS — browser will not make HTTP requests for the domain |
| `Content-Security-Policy` | Whitelist of sources that content (scripts, styles, images) may be loaded from |
| `Referrer-Policy: strict-origin-when-cross-origin` | Controls how much referrer info is sent with requests |
| `Permissions-Policy` | Restrict browser features (camera, geolocation, etc.) |

### Security Headers Middleware in FastAPI

```python
from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
import time
import uuid

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Adds security headers to every response."""

    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        
        # Prevent MIME type sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"
        
        # Prevent clickjacking
        response.headers["X-Frame-Options"] = "DENY"
        
        # Force HTTPS for 1 year, include subdomains
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains; preload"
        )
        
        # Content Security Policy
        # Customize based on your actual resource origins
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline'; "  # unsafe-inline needed for some CSS frameworks
            "img-src 'self' data: https:; "
            "font-src 'self'; "
            "connect-src 'self'; "
            "frame-ancestors 'none'; "            # Alternative to X-Frame-Options
            "base-uri 'self'; "
            "form-action 'self'"
        )
        
        # Don't expose referrer to other origins
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        # Remove X-Powered-By if it was added (doesn't apply to FastAPI but good habit)
        response.headers.pop("X-Powered-By", None)
        response.headers.pop("Server", None)  # Don't advertise server software
        
        return response


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Assigns a unique ID to each request for distributed tracing."""

    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response


# Add both to your app
app = FastAPI()
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestIDMiddleware)
```

---

### Testing Security Headers

Use this endpoint during development to verify your headers are set:

```python
@app.get("/debug/headers", include_in_schema=False)
async def check_headers(request: Request) -> dict:
    """Development only — shows response headers for debugging."""
    import os
    if os.getenv("ENVIRONMENT") != "development":
        raise HTTPException(status_code=404)
    return dict(request.headers)
```

Or use `curl -I https://your-api.com/health` and verify the security headers are present.

---

## 5. Secrets Management

**The cardinal rule: secrets never appear in source code.**

This includes: passwords, API keys, JWT secret keys, database connection strings, Azure credentials, Stripe keys, and any other credential.

### Why Not Hardcode Secrets?

- Git history is permanent — even if you delete the commit, it can be recovered
- GitHub scans repositories for exposed secrets and notifies compromised service providers
- Anyone with read access to your repo has the secret
- `.env` files committed to git expose all secrets
- Contractor/intern with repo access gets production database credentials

### Environment Variables with pydantic-settings

```bash
pip install pydantic-settings python-dotenv
```

```python
# app/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr, AnyHttpUrl
from typing import Optional
import secrets

class Settings(BaseSettings):
    # Required secrets — app will fail to start if missing
    DATABASE_URL: SecretStr             # SecretStr prevents accidental logging
    SECRET_KEY: SecretStr
    AZURE_CLIENT_SECRET: Optional[SecretStr] = None
    
    # Optional with defaults
    ENVIRONMENT: str = "production"
    DEBUG: bool = False
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ALLOWED_ORIGINS: list[str] = []
    
    # pydantic-settings will read from environment variables first,
    # then fall back to .env file
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        # In production, env vars override .env file
    )
    
    @property
    def database_url_str(self) -> str:
        return self.DATABASE_URL.get_secret_value()
    
    @property
    def secret_key_str(self) -> str:
        return self.SECRET_KEY.get_secret_value()


# Singleton pattern — import this wherever you need config
settings = Settings()

# Usage:
# db_url = settings.database_url_str
# key = settings.secret_key_str
```

**`.env` file (never commit this):**

```bash
# .env — local development only
DATABASE_URL=postgresql://myuser:mypassword@localhost:5432/mydb
SECRET_KEY=your-256-bit-secret-key-here-change-this
ENVIRONMENT=development
DEBUG=true
```

**`.gitignore` — must include these:**

```gitignore
# Secrets and environment files
.env
.env.*
!.env.example       # Commit the example (with placeholder values)
*.pem
*.key
secrets/
credentials/
```

**`.env.example` (safe to commit):**

```bash
# .env.example — copy to .env and fill in real values
# NEVER put real credentials here
DATABASE_URL=postgresql://user:password@localhost:5432/dbname
SECRET_KEY=generate-with-python-secrets-token-urlsafe-32
AZURE_CLIENT_ID=your-azure-client-id
AZURE_CLIENT_SECRET=your-azure-client-secret
ENVIRONMENT=development
```

---

### Azure Key Vault Integration

For production, store secrets in Azure Key Vault — never in environment variables on the server.

```bash
pip install azure-keyvault-secrets azure-identity
```

```python
from azure.keyvault.secrets import SecretClient
from azure.identity import DefaultAzureCredential, ManagedIdentityCredential
import os
from functools import lru_cache

class AzureKeyVaultSecrets:
    """
    Retrieves secrets from Azure Key Vault.
    
    Authentication order (DefaultAzureCredential):
    1. Environment variables (AZURE_CLIENT_ID, AZURE_CLIENT_SECRET, AZURE_TENANT_ID)
    2. Workload Identity (Kubernetes)
    3. Managed Identity (Azure VMs, App Service, Functions)
    4. Azure CLI (local development)
    5. Azure PowerShell
    6. Azure Developer CLI
    """
    
    def __init__(self, vault_url: str) -> None:
        # In production, use ManagedIdentityCredential — no secrets needed!
        # The Azure VM's managed identity has Key Vault access via IAM
        credential = DefaultAzureCredential()
        self.client = SecretClient(vault_url=vault_url, credential=credential)
    
    @lru_cache(maxsize=64)  # Cache secrets in memory — avoid Key Vault on every request
    def get_secret(self, name: str) -> str:
        try:
            secret = self.client.get_secret(name)
            return secret.value or ""
        except Exception as e:
            raise RuntimeError(f"Failed to retrieve secret '{name}' from Key Vault: {e}")
    
    def get_database_url(self) -> str:
        return self.get_secret("database-connection-string")
    
    def get_jwt_secret(self) -> str:
        return self.get_secret("jwt-secret-key")


# Initialize at startup
VAULT_URL = os.environ.get("AZURE_KEY_VAULT_URL", "")

if VAULT_URL:
    key_vault = AzureKeyVaultSecrets(VAULT_URL)
    DATABASE_URL = key_vault.get_database_url()
    JWT_SECRET = key_vault.get_jwt_secret()
else:
    # Fallback to environment variables for local development
    DATABASE_URL = os.environ["DATABASE_URL"]
    JWT_SECRET = os.environ["SECRET_KEY"]
```

**IAM setup (Azure):**

```bash
# Give your App Service's Managed Identity read access to Key Vault
az keyvault set-policy \
  --name my-key-vault \
  --object-id <managed-identity-object-id> \
  --secret-permissions get list

# Your application never needs a client secret — Azure handles auth via Managed Identity
```

---

### Secrets Scanning in CI

```bash
# pip install detect-secrets
detect-secrets scan > .secrets.baseline
git add .secrets.baseline

# In CI — detect-secrets will fail if new secrets are added
detect-secrets audit .secrets.baseline
```

```yaml
# .github/workflows/secrets-scan.yml
- name: Detect secrets
  run: |
    pip install detect-secrets
    detect-secrets scan --baseline .secrets.baseline
    detect-secrets audit .secrets.baseline
```

---

## Security Checklist: Intermediate

- [ ] Rate limiting on all auth endpoints (`/login`, `/register`, `/forgot-password`)
- [ ] Redis-backed rate limiting if running multiple instances
- [ ] CORS configured with explicit allowed origins (no `*` in production)
- [ ] All Pydantic models have `min_length`, `max_length`, and regex constraints
- [ ] File uploads check magic bytes (not just extension or Content-Type)
- [ ] Uploaded files saved with random names, outside web root
- [ ] Security headers middleware applied to all responses
- [ ] HSTS header configured with includeSubDomains
- [ ] Content-Security-Policy header set
- [ ] All secrets in Azure Key Vault (production) or .env file (local, git-ignored)
- [ ] `.env` in `.gitignore` — `.env.example` committed
- [ ] `detect-secrets` runs in CI
- [ ] No secrets in any Python file, config file, or docker-compose.yml
