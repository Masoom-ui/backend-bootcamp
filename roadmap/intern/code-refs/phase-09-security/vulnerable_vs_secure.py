"""
Vulnerable vs Secure Code Comparisons
======================================
Side-by-side examples of insecure code alongside the secure fix.

Each pair is clearly labeled VULNERABLE / SECURE.
Read the VULNERABLE example to understand the attack vector,
then read the SECURE fix to understand the correct approach.

DO NOT use any VULNERABLE example in production code.
"""

from __future__ import annotations

import hashlib
import logging
import os
import secrets
import uuid
from pathlib import Path
from typing import Any, Optional

import bleach
import magic  # python-magic
from fastapi import Depends, HTTPException, Request, UploadFile
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ===========================================================================
# PAIR 1: SQL Query Construction
# ===========================================================================

# ---------------------------------------------------------------------------
# VULNERABLE: Raw f-string SQL — Classic SQL Injection
# ---------------------------------------------------------------------------
# What can go wrong:
#   GET /users/search?username=' OR '1'='1     → returns ALL users
#   GET /users/search?username='; DROP TABLE users; --  → deletes database
#   GET /users/search?username=' UNION SELECT password FROM admins; --  → data exfil
#
# This was the cause of the Sony PlayStation Network breach (2011): 77M accounts.


def get_user_by_username_VULNERABLE(db: Session, username: str) -> Any:
    # ❌ VULNERABLE: user input is directly interpolated into the SQL string
    # The database cannot distinguish structure from data
    query = f"SELECT id, email, password_hash FROM users WHERE username = '{username}'"
    result = db.execute(query)
    return result.fetchone()


def search_users_VULNERABLE(db: Session, search_term: str, column: str) -> list:
    # ❌ DOUBLY VULNERABLE: both the value AND the column name are injectable
    query = f"SELECT * FROM users WHERE {column} LIKE '%{search_term}%'"
    return db.execute(query).fetchall()


# ---------------------------------------------------------------------------
# SECURE: Parameterized Queries — SQL Injection Impossible
# ---------------------------------------------------------------------------
# Parameters are sent to the database driver separately from the SQL structure.
# The driver handles all escaping — malicious payloads are treated as literal data.


def get_user_by_username_SECURE(db: Session, username: str) -> Any:
    # ✅ SECURE: :username is a bind parameter — value NEVER interpolated into SQL
    result = db.execute(
        text("SELECT id, email FROM users WHERE username = :username"),
        {"username": username}  # Passed separately — cannot affect SQL structure
    )
    return result.fetchone()


def search_users_SECURE(
    db: Session,
    search_term: str,
    column: str,
    allowed_columns: Optional[set[str]] = None
) -> list:
    # ✅ SECURE: Allowlist column names (cannot be parameterized in SQL)
    if allowed_columns is None:
        allowed_columns = {"username", "email", "display_name"}

    if column not in allowed_columns:
        raise ValueError(f"Column '{column}' not in allowed list: {allowed_columns}")

    # Column name is safe (allowlisted), value is parameterized
    result = db.execute(
        text(f"SELECT id, email FROM users WHERE {column} LIKE :pattern"),
        {"pattern": f"%{search_term}%"}
    )
    return result.fetchall()


# ORM alternative — even better, no raw SQL at all:
def get_user_by_email_ORM(db: Session, email: str) -> Any:
    # ✅ BEST: SQLAlchemy ORM generates parameterized queries automatically
    from app.models import User
    return db.query(User).filter(User.email == email).first()


# ===========================================================================
# PAIR 2: File Upload Handling
# ===========================================================================

# ---------------------------------------------------------------------------
# VULNERABLE: No validation on file type, name, or size
# ---------------------------------------------------------------------------
# What can go wrong:
#   - Attacker uploads shell.php → executes arbitrary code if web server runs PHP
#   - Attacker uploads 10GB file → disk exhaustion (DoS)
#   - Attacker uploads file named "../../etc/crontab" → path traversal (overwrite system files)
#   - Attacker changes Content-Type header → bypasses extension check
#
# Real incident: countless PHP shell uploads on unvalidated upload endpoints.


async def upload_file_VULNERABLE(file: UploadFile) -> dict:
    # ❌ VULNERABLE: trusts the Content-Type header (can be forged)
    # ❌ VULNERABLE: trusts the filename (can contain path traversal)
    # ❌ VULNERABLE: no size limit
    # ❌ VULNERABLE: saves to a predictable path with user-controlled filename

    upload_dir = Path("uploads")
    upload_dir.mkdir(exist_ok=True)

    # ❌ file.filename could be "../../../../etc/crontab" or "shell.php"
    dest = upload_dir / (file.filename or "unknown")

    with open(dest, "wb") as f:
        content = await file.read()  # No size limit — attacker can send 10GB
        f.write(content)

    return {"filename": file.filename, "path": str(dest)}


# ---------------------------------------------------------------------------
# SECURE: Full validation — type, size, magic bytes, random name, safe path
# ---------------------------------------------------------------------------


MAX_UPLOAD_SIZE = 5 * 1024 * 1024  # 5 MB
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
UPLOAD_BASE_DIR = Path("/var/app/uploads").resolve()  # Outside web root


async def upload_file_SECURE(file: UploadFile) -> dict:
    # ✅ Step 1: Validate file extension (first quick check)
    original_name = file.filename or ""
    ext = Path(original_name).suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File extension '{ext}' is not allowed. Allowed: {ALLOWED_EXTENSIONS}"
        )

    # ✅ Step 2: Read file with size enforcement
    chunk_size = 8192
    content = b""
    while True:
        chunk = await file.read(chunk_size)
        if not chunk:
            break
        content += chunk
        if len(content) > MAX_UPLOAD_SIZE:
            raise HTTPException(
                status_code=413,
                detail=f"File exceeds maximum allowed size of {MAX_UPLOAD_SIZE // (1024*1024)}MB"
            )

    # ✅ Step 3: Validate actual MIME type via magic bytes
    # The Content-Type header CAN be forged — magic bytes cannot
    # A .jpg file renamed to .php is detected here
    actual_mime = magic.from_buffer(content[:2048], mime=True)
    if actual_mime not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"File content type '{actual_mime}' is not allowed"
        )

    # ✅ Step 4: Generate random filename — NEVER use user-supplied filename
    safe_filename = f"{uuid.uuid4().hex}{ext}"

    # ✅ Step 5: Resolve final path and verify it stays inside UPLOAD_BASE_DIR
    # This prevents path traversal even if somehow the filename contains ".."
    UPLOAD_BASE_DIR.mkdir(parents=True, exist_ok=True)
    final_path = (UPLOAD_BASE_DIR / safe_filename).resolve()

    if not str(final_path).startswith(str(UPLOAD_BASE_DIR)):
        raise HTTPException(status_code=400, detail="Invalid file path detected")

    final_path.write_bytes(content)

    return {"stored_filename": safe_filename, "size": len(content)}


# ===========================================================================
# PAIR 3: Logging — Sensitive Data Exposure
# ===========================================================================

# ---------------------------------------------------------------------------
# VULNERABLE: Logging passwords, tokens, and PII
# ---------------------------------------------------------------------------
# What can go wrong:
#   - Server logs are often stored for 30–90 days
#   - Logs are frequently copied to monitoring systems (Splunk, Datadog, ELK)
#   - Any engineer with log access can read all passwords
#   - Log files may be included in incident response data exports
#   - Violates GDPR Article 32 and PCI-DSS Requirement 3
#
# Real incident: Facebook (2019) stored ~600 million passwords in plaintext in internal logs.


def login_VULNERABLE(email: str, password: str, db: Session) -> dict:
    # ❌ VULNERABLE: logs the raw password — readable by anyone with log access
    logger.info(f"Login attempt: email={email}, password={password}")

    user = db.execute(
        text("SELECT id, email, password_hash FROM users WHERE email = :email"),
        {"email": email}
    ).fetchone()

    if not user:
        logger.error(f"Login failed for user {email}: user not found. "
                     f"Attempted password: {password}")  # ❌ logs password
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # ❌ Also logs the JWT token — anyone with log access can impersonate this user
    token = "jwt_token_here"
    logger.info(f"Login success. User={user.id}, token={token}")
    return {"token": token}


# ---------------------------------------------------------------------------
# SECURE: Structured logging with no sensitive data
# ---------------------------------------------------------------------------


def login_SECURE(email: str, password: str, db: Session, request_id: str) -> dict:
    # ✅ Only log non-sensitive identifying info (email) and context (request_id)
    logger.info(
        "Login attempt",
        extra={"email": email, "request_id": request_id}
        # Never log: password, token, SSN, credit card, session cookie
    )

    user = db.execute(
        text("SELECT id, email, password_hash FROM users WHERE email = :email"),
        {"email": email}
    ).fetchone()

    # ✅ Timing-safe: always run verify even if user doesn't exist
    # This prevents an attacker from detecting valid emails via response time
    dummy_hash = "$2b$12$notavalidhashbutconstanttimexxxxxxxxxxxxxxxxxxxxxxxxxx"
    plain_to_check = password
    hash_to_check = user.password_hash if user else dummy_hash

    password_ok = pwd_context.verify(plain_to_check, hash_to_check)

    if not user or not password_ok:
        # ✅ Log failure without the attempted password
        logger.warning(
            "Login failed",
            extra={"email": email, "reason": "invalid_credentials", "request_id": request_id}
        )
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = "jwt_token_here"  # In real code: create_access_token(user.id)

    # ✅ Log success with user ID and request ID — no token
    logger.info(
        "Login success",
        extra={"user_id": user.id, "request_id": request_id}
    )
    return {"access_token": token, "token_type": "bearer"}


# ===========================================================================
# PAIR 4: IDOR — Insecure Direct Object Reference
# ===========================================================================

# ---------------------------------------------------------------------------
# VULNERABLE: No ownership check — any authenticated user can access any resource
# ---------------------------------------------------------------------------
# What can go wrong:
#   - GET /orders/1, /orders/2, /orders/3 → returns ALL orders for all users
#   - PUT /profile/500 → can edit any user's profile
#   - DELETE /documents/99 → can delete any document
#
# Real incident: Facebook "View As" IDOR bug (2018) — 50M accounts affected.
# Parkmobile (2021) — IDOR allowed accessing 21M users' license plates and addresses.


def get_order_VULNERABLE(order_id: int, db: Session, current_user: Any) -> Any:
    # ❌ VULNERABLE: only checks if the order EXISTS, not if it BELONGS to the requester
    order = db.execute(
        text("SELECT * FROM orders WHERE id = :order_id"),
        {"order_id": order_id}
    ).fetchone()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    return order  # ❌ Returns order regardless of who owns it!


def update_profile_VULNERABLE(
    target_user_id: int,
    data: dict,
    db: Session,
    current_user: Any
) -> Any:
    # ❌ VULNERABLE: updates any user_id the caller passes in — no auth check
    db.execute(
        text("UPDATE users SET display_name = :name WHERE id = :id"),
        {"name": data.get("display_name"), "id": target_user_id}
    )
    db.commit()
    return {"updated": target_user_id}


# ---------------------------------------------------------------------------
# SECURE: Always filter by both resource ID AND authenticated user ID
# ---------------------------------------------------------------------------


def get_order_SECURE(order_id: int, db: Session, current_user: Any) -> Any:
    # ✅ SECURE: the WHERE clause includes BOTH order ID and user ID
    # An attacker cannot access orders that don't belong to them — they'd get 404
    order = db.execute(
        text("SELECT * FROM orders WHERE id = :order_id AND user_id = :user_id"),
        {"order_id": order_id, "user_id": current_user.id}
    ).fetchone()

    if not order:
        # ✅ Return 404, not 403 — don't confirm that the resource exists
        # A 403 tells the attacker: "this exists but you can't access it"
        # A 404 tells the attacker: nothing useful
        raise HTTPException(status_code=404, detail="Order not found")

    return order


def update_profile_SECURE(
    data: dict,
    db: Session,
    current_user: Any  # Always use the authenticated user, never trust a client-supplied ID
) -> Any:
    # ✅ SECURE: always update the CURRENT USER's profile — the ID comes from the auth token
    # The user cannot supply a different user_id — it's ignored entirely
    db.execute(
        text("UPDATE users SET display_name = :name WHERE id = :id"),
        {"name": data.get("display_name"), "id": current_user.id}
    )
    db.commit()
    return {"updated": current_user.id}


def admin_update_user_SECURE(
    target_user_id: int,
    data: dict,
    db: Session,
    current_user: Any
) -> Any:
    # ✅ SECURE for admin operations: explicit role check before allowing cross-user update
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin role required")

    db.execute(
        text("UPDATE users SET role = :role WHERE id = :id"),
        {"role": data.get("role"), "id": target_user_id}
    )
    db.commit()
    return {"updated": target_user_id}


# ===========================================================================
# PAIR 5: Password Storage
# ===========================================================================

# ---------------------------------------------------------------------------
# VULNERABLE: Weak or incorrect hashing algorithms for passwords
# ---------------------------------------------------------------------------
# What can go wrong:
#   - MD5 hashes are cracked in milliseconds with GPU rainbow tables
#   - SHA-256 without a salt: identical passwords produce identical hashes
#   - SHA-256 without work factor: GPU can try billions of combinations per second
#   - bcrypt with cost=4 (too low): trivially fast to crack
#
# Real incident: LinkedIn (2012) — 117M unsalted SHA-1 hashes cracked in days.
# RockYou2021 — 8.4 billion passwords exposed, enabling massive credential stuffing.


def hash_password_VULNERABLE_md5(password: str) -> str:
    # ❌ MD5: broken, no salt, GPU-crackable in milliseconds
    return hashlib.md5(password.encode()).hexdigest()


def hash_password_VULNERABLE_sha256(password: str) -> str:
    # ❌ SHA-256: fast hash, not designed for passwords, no work factor
    # Still crackable at billions of hashes per second on a GPU
    return hashlib.sha256(password.encode()).hexdigest()


def hash_password_VULNERABLE_sha256_with_salt(password: str, salt: str) -> str:
    # ❌ SHA-256 with salt: better than no salt, but still no work factor
    # Bcrypt/scrypt/argon2 are specifically designed to be SLOW on GPUs
    return hashlib.sha256(f"{salt}{password}".encode()).hexdigest()


# ---------------------------------------------------------------------------
# SECURE: bcrypt with passlib — slow by design, auto-salted, work factor configurable
# ---------------------------------------------------------------------------


def hash_password_SECURE(password: str) -> str:
    # ✅ bcrypt: automatically salted, work factor = 12 (adjustable)
    # Work factor 12 = ~250ms per hash on modern hardware — too slow to brute force at scale
    # Work factor doubles with each increment: 12 = 2x slower than 11
    return pwd_context.hash(password)


def verify_password_SECURE(plain_password: str, hashed_password: str) -> bool:
    # ✅ Constant-time comparison — prevents timing oracle attacks
    return pwd_context.verify(plain_password, hashed_password)


# Example: Setting bcrypt cost factor explicitly
from passlib.context import CryptContext as _CryptContext

strong_pwd_context = _CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12  # OWASP recommends 10+; 12 is a good balance of security vs speed
)


# ===========================================================================
# PAIR 6: Sensitive Data in API Responses
# ===========================================================================

# ---------------------------------------------------------------------------
# VULNERABLE: Returning internal fields the caller should never see
# ---------------------------------------------------------------------------


class UserFull:
    """Simulated ORM model."""
    id: int
    email: str
    username: str
    password_hash: str       # ← Internal — should never be in API responses
    mfa_secret: str          # ← Secret key for TOTP — exposure breaks MFA
    reset_token: str         # ← Password reset token — exposure allows account takeover
    internal_notes: str      # ← Admin notes, potentially sensitive
    created_at: str


def get_user_VULNERABLE(user_id: int, db: Session) -> dict:
    user = db.execute(
        text("SELECT * FROM users WHERE id = :id"),
        {"id": user_id}
    ).fetchone()

    # ❌ Returns ALL columns including password_hash, mfa_secret, reset_token
    return dict(user._mapping)


# ---------------------------------------------------------------------------
# SECURE: Explicit response model controls exactly what is returned
# ---------------------------------------------------------------------------


class UserPublicResponse(BaseModel):
    """
    Response model for public user profile endpoints.
    Only contains fields safe to expose to any authenticated user.
    """
    id: int
    email: str
    username: str
    display_name: Optional[str]
    created_at: str
    # Intentionally excluded: password_hash, mfa_secret, reset_token, internal_notes

    class Config:
        from_attributes = True


class UserAdminResponse(UserPublicResponse):
    """
    Extended response model for admin-only endpoints.
    Adds fields admins need that regular users should not see.
    """
    role: str
    is_active: bool
    last_login: Optional[str]
    # Still excludes: password_hash, mfa_secret, reset_token


def get_user_SECURE(user_id: int, db: Session) -> UserPublicResponse:
    # ✅ SELECT only the columns we need — don't use SELECT *
    row = db.execute(
        text("""
            SELECT id, email, username, display_name, created_at
            FROM users
            WHERE id = :id
        """),
        {"id": user_id}
    ).fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="User not found")

    # ✅ FastAPI will use UserPublicResponse to filter the response automatically
    return UserPublicResponse(
        id=row.id,
        email=row.email,
        username=row.username,
        display_name=row.display_name,
        created_at=str(row.created_at),
    )


# ===========================================================================
# Summary Table
# ===========================================================================
#
# | Pair | Vulnerability        | Root Cause                          | Fix                         |
# |------|----------------------|-------------------------------------|-----------------------------|
# | 1    | SQL Injection        | f-string in SQL                     | text() with bind params     |
# | 2    | Insecure Upload      | No type/size/name validation        | magic bytes + random name   |
# | 3    | Sensitive Log Data   | Logging passwords and tokens        | Log only safe identifiers   |
# | 4    | IDOR                 | No ownership check on queries       | Always filter by user_id    |
# | 5    | Weak Password Hash   | MD5/SHA-256 for passwords           | bcrypt (passlib)            |
# | 6    | Data Exposure in API | SELECT * + dict(row._mapping)       | Pydantic response models    |
