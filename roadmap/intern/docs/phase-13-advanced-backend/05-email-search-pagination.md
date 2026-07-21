# Email, Search & Advanced Pagination

## Table of Contents
- [Email: Sending Transactional Emails](#email-sending-transactional-emails)
- [Search: Full-Text Search Strategies](#search-full-text-search-strategies)
- [Pagination: Offset, Cursor, and Keyset](#pagination-offset-cursor-and-keyset)

---

## Email: Sending Transactional Emails

### Why This Matters

Transactional emails are automated, event-triggered emails: welcome emails, password resets, invoice receipts, notifications. Unlike marketing emails (newsletters), transactional emails are expected immediately and their deliverability is critical.

If a password reset email takes 10 seconds to arrive, or worse, goes to spam, that is a direct impact on user trust and conversion. Email is mission-critical infrastructure.

---

### SMTP with Python's smtplib

The lowest-level option. Good for understanding; too fragile for production.

```python
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

def send_email_smtp(
    to_email: str,
    subject: str,
    html_body: str,
    from_email: str = "noreply@myapp.com",
):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = from_email
    msg["To"] = to_email

    html_part = MIMEText(html_body, "html")
    msg.attach(html_part)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login("user@gmail.com", "app_password")
        server.sendmail(from_email, to_email, msg.as_string())
```

**Problems with raw SMTP in production:**
- No retry logic
- No delivery tracking (open rates, click rates, bounces)
- Gmail/Outlook throttle SMTP sends
- Poorly authenticated emails go to spam
- No unsubscribe handling (legally required in many countries)

---

### SendGrid Python SDK

SendGrid is a cloud email service (acquired by Twilio). Excellent deliverability, tracking, and templates.

```bash
pip install sendgrid
```

```python
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, To, HtmlContent, Subject
from app.core.config import settings

def send_email_sendgrid(
    to_email: str,
    subject: str,
    html_content: str,
) -> bool:
    message = Mail(
        from_email="noreply@myapp.com",
        to_emails=to_email,
        subject=subject,
        html_content=html_content,
    )

    try:
        sg = SendGridAPIClient(settings.SENDGRID_API_KEY)
        response = sg.send(message)
        # 202 Accepted means SendGrid queued it for delivery
        return response.status_code == 202
    except Exception as e:
        logger.error(f"SendGrid error: {e}")
        return False
```

### Using SendGrid Dynamic Templates

Templates are HTML designs managed in SendGrid's dashboard. Your code sends just the data:

```python
from sendgrid.helpers.mail import Mail, TemplateData, DynamicTemplateData

def send_welcome_email(to_email: str, username: str) -> bool:
    message = Mail(from_email="noreply@myapp.com", to_emails=to_email)
    message.template_id = "d-1234567890abcdef"  # Template ID from SendGrid dashboard
    message.dynamic_template_data = {
        "username": username,
        "login_url": "https://myapp.com/login",
        "support_email": "support@myapp.com",
    }

    sg = SendGridAPIClient(settings.SENDGRID_API_KEY)
    response = sg.send(message)
    return response.status_code == 202
```

---

### Email Templates with Jinja2

Build HTML email templates locally using Jinja2:

```bash
pip install jinja2
```

```
templates/
└── emails/
    ├── base.html
    ├── welcome.html
    ├── password_reset.html
    └── invoice.html
```

```html
<!-- templates/emails/welcome.html -->
<!DOCTYPE html>
<html>
<body>
  <h1>Welcome to MyApp, {{ username }}!</h1>
  <p>Your account has been created with email: {{ email }}</p>
  <a href="{{ verify_url }}">Verify your email address</a>
  <p>This link expires in {{ expiry_hours }} hours.</p>
</body>
</html>
```

```python
from jinja2 import Environment, FileSystemLoader, select_autoescape

email_env = Environment(
    loader=FileSystemLoader("templates/emails"),
    autoescape=select_autoescape(["html"]),  # Prevent XSS in email templates
)

def render_email_template(template_name: str, context: dict) -> str:
    template = email_env.get_template(template_name)
    return template.render(**context)

# Usage
html = render_email_template("welcome.html", {
    "username": "Alice",
    "email": "alice@example.com",
    "verify_url": "https://myapp.com/verify?token=abc123",
    "expiry_hours": 24,
})
```

---

### Background Email Sending with Celery

Never send emails synchronously in a request handler. Use Celery:

```python
# app/worker/tasks.py
@celery_app.task(name="send_email", bind=True, max_retries=3, default_retry_delay=60)
def send_email_task(self, to_email: str, template: str, context: dict) -> dict:
    html = render_email_template(f"{template}.html", context)
    success = send_email_sendgrid(to_email=to_email, subject=context.get("subject", ""), html_content=html)
    if not success:
        raise self.retry(exc=Exception("SendGrid failed"), countdown=60)
    return {"status": "sent", "to": to_email}


# In FastAPI route:
@router.post("/register")
async def register(user_data: UserCreate, ...):
    user = await user_service.create(user_data)

    # Fire and forget — do not await
    send_email_task.delay(
        to_email=user.email,
        template="welcome",
        context={"username": user.username, "verify_url": generate_verify_url(user)},
    )

    return {"message": "Registration successful. Check your email."}
```

---

### Email Verification Tokens

```python
import secrets
import hashlib
from datetime import datetime, timedelta

def generate_verification_token(user_id: int) -> tuple[str, str]:
    """
    Returns (plain_token_for_email, hashed_token_for_db).
    Store the hash, send the plain token.
    """
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    return token, token_hash

async def create_email_verification(db: AsyncSession, user_id: int) -> str:
    plain_token, token_hash = generate_verification_token(user_id)

    verification = EmailVerification(
        user_id=user_id,
        token_hash=token_hash,
        expires_at=datetime.utcnow() + timedelta(hours=24),
    )
    db.add(verification)
    await db.commit()

    return plain_token  # send this in the email

async def verify_email(db: AsyncSession, plain_token: str) -> User:
    token_hash = hashlib.sha256(plain_token.encode()).hexdigest()

    verification = await db.scalar(
        select(EmailVerification)
        .where(EmailVerification.token_hash == token_hash)
        .where(EmailVerification.expires_at > datetime.utcnow())
        .where(EmailVerification.used_at.is_(None))
    )
    if not verification:
        raise HTTPException(status_code=400, detail="Invalid or expired token")

    # Mark token as used
    verification.used_at = datetime.utcnow()
    await db.execute(
        update(User).where(User.id == verification.user_id).values(is_verified=True)
    )
    await db.commit()
```

---

### Async Email with FastAPI-Mail

```bash
pip install fastapi-mail
```

```python
from fastapi_mail import FastMail, MessageSchema, MessageType, ConnectionConfig

mail_config = ConnectionConfig(
    MAIL_USERNAME=settings.MAIL_USERNAME,
    MAIL_PASSWORD=settings.MAIL_PASSWORD,
    MAIL_FROM=settings.MAIL_FROM,
    MAIL_PORT=587,
    MAIL_SERVER="smtp.sendgrid.net",
    MAIL_STARTTLS=True,
    MAIL_SSL_TLS=False,
    TEMPLATE_FOLDER="templates/emails",
)

fast_mail = FastMail(mail_config)

async def send_welcome_email_async(to_email: str, username: str):
    message = MessageSchema(
        subject="Welcome to MyApp",
        recipients=[to_email],
        template_body={"username": username},
        subtype=MessageType.html,
    )
    await fast_mail.send_message(message, template_name="welcome.html")
```

---

## Search: Full-Text Search Strategies

### Full-Text Search in PostgreSQL

PostgreSQL has built-in full-text search that handles stemming, stop words, and ranking. Good enough for most applications.

**Core concepts:**
- `tsvector` — A preprocessed text representation for efficient searching
- `tsquery` — A search query expression
- `to_tsvector()` — Convert text to tsvector
- `to_tsquery()` — Convert search terms to tsquery
- `@@` — Match operator (does this document match this query?)

```sql
-- Create a search index on the products table
ALTER TABLE products ADD COLUMN search_vector tsvector;

-- Populate with combined searchable fields
UPDATE products SET search_vector =
    setweight(to_tsvector('english', coalesce(name, '')), 'A') ||
    setweight(to_tsvector('english', coalesce(description, '')), 'B') ||
    setweight(to_tsvector('english', coalesce(brand, '')), 'B');

-- Create GIN index for fast search
CREATE INDEX idx_products_search ON products USING GIN(search_vector);

-- Search query
SELECT name, description,
       ts_rank(search_vector, query) AS rank
FROM products, to_tsquery('english', 'laptop & gaming') AS query
WHERE search_vector @@ query
ORDER BY rank DESC
LIMIT 20;
```

SQLAlchemy implementation:

```python
from sqlalchemy import func, text
from sqlalchemy.dialects.postgresql import TSVECTOR

async def search_products(
    db: AsyncSession,
    query: str,
    limit: int = 20,
) -> list[Product]:
    # Convert search string to tsquery (handles stemming)
    ts_query = func.plainto_tsquery("english", query)

    results = await db.execute(
        select(Product)
        .where(Product.search_vector.op("@@")(ts_query))
        .order_by(func.ts_rank(Product.search_vector, ts_query).desc())
        .limit(limit)
    )
    return results.scalars().all()
```

Keep the search vector up to date with a database trigger:

```sql
CREATE OR REPLACE FUNCTION update_search_vector() RETURNS trigger AS $$
BEGIN
    NEW.search_vector :=
        setweight(to_tsvector('english', coalesce(NEW.name, '')), 'A') ||
        setweight(to_tsvector('english', coalesce(NEW.description, '')), 'B');
    RETURN NEW;
END $$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_search_vector
BEFORE INSERT OR UPDATE ON products
FOR EACH ROW EXECUTE FUNCTION update_search_vector();
```

### Elasticsearch / OpenSearch Overview

When PostgreSQL FTS is not enough:
- Complex relevance tuning
- Autocomplete and fuzzy search
- Aggregations and facets (filters like "Brand: Nike, Color: Red")
- Cross-field search at scale
- Geo-spatial search

Elasticsearch and OpenSearch (AWS-managed fork) are purpose-built search engines. They index documents as JSON and provide a rich query DSL.

```bash
pip install elasticsearch
```

```python
from elasticsearch import AsyncElasticsearch

es = AsyncElasticsearch(["http://localhost:9200"])

# Index a document
await es.index(
    index="products",
    id=str(product.id),
    body={
        "name": product.name,
        "description": product.description,
        "price": product.price,
        "brand": product.brand,
        "category": product.category,
    }
)

# Basic search
response = await es.search(
    index="products",
    body={
        "query": {
            "multi_match": {
                "query": "gaming laptop",
                "fields": ["name^3", "description", "brand^2"],  # Boost name field
                "fuzziness": "AUTO",  # Handle typos
            }
        },
        "size": 20,
    }
)

hits = response["hits"]["hits"]
products = [hit["_source"] for hit in hits]
```

### Fuzzy Search and Relevance Scoring

```python
# Fuzzy search (handles typos)
await es.search(
    index="products",
    body={
        "query": {
            "fuzzy": {
                "name": {
                    "value": "labtop",  # typo for "laptop"
                    "fuzziness": 2,     # Allow 2 character differences
                    "prefix_length": 2, # First 2 chars must match exactly
                }
            }
        }
    }
)

# Autocomplete with edge n-grams (requires custom analyzer)
await es.search(
    index="products",
    body={
        "query": {
            "match_phrase_prefix": {
                "name": {
                    "query": "gam",   # Matches "gaming", "game", etc.
                    "max_expansions": 10,
                }
            }
        }
    }
)
```

---

## Pagination: Offset, Cursor, and Keyset

### Why Pagination Strategy Matters

Pagination is not just UX — it is a performance and scalability concern. The wrong pagination strategy can cause:
- Full table scans on large datasets
- Inconsistent results when data changes between pages
- Timeout errors for high page numbers

---

### Strategy 1: Offset/Limit Pagination

The most common approach. Skip `offset` rows, return `limit` rows.

```python
@router.get("/users")
async def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> dict:
    offset = (page - 1) * page_size

    total = await db.scalar(select(func.count(User.id)))
    users = await db.execute(
        select(User).offset(offset).limit(page_size).order_by(User.created_at.desc())
    )

    return {
        "items": users.scalars().all(),
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": (total + page_size - 1) // page_size,
    }
```

**Pros:** Simple, supports jumping to any page, easy to implement.

**Cons:**
- `OFFSET 100000` requires scanning and discarding 100,000 rows — gets slower as page number grows
- If a row is inserted/deleted between page requests, items shift — page 2 might repeat an item from page 1
- Not suitable for datasets above ~100K rows with active pagination

**SQL cost:**
```sql
-- This scans 10,000 rows and discards 9,980 of them
SELECT * FROM users ORDER BY created_at DESC OFFSET 9980 LIMIT 20;
```

---

### Strategy 2: Cursor Pagination

Instead of "skip N rows," use a cursor (a pointer to the last seen item) to fetch the next batch.

```python
from base64 import b64encode, b64decode
import json

def encode_cursor(user_id: int, created_at: datetime) -> str:
    payload = {"id": user_id, "created_at": created_at.isoformat()}
    return b64encode(json.dumps(payload).encode()).decode()

def decode_cursor(cursor: str) -> tuple[int, datetime]:
    payload = json.loads(b64decode(cursor.encode()).decode())
    return payload["id"], datetime.fromisoformat(payload["created_at"])

@router.get("/users/cursor")
async def list_users_cursor(
    cursor: str | None = Query(None),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> dict:
    query = select(User).order_by(User.created_at.desc(), User.id.desc()).limit(limit + 1)

    if cursor:
        last_id, last_created_at = decode_cursor(cursor)
        # WHERE (created_at, id) < (last_created_at, last_id)
        query = query.where(
            or_(
                User.created_at < last_created_at,
                and_(User.created_at == last_created_at, User.id < last_id),
            )
        )

    result = await db.execute(query)
    users = result.scalars().all()

    has_more = len(users) > limit
    users = users[:limit]

    next_cursor = None
    if has_more and users:
        last_user = users[-1]
        next_cursor = encode_cursor(last_user.id, last_user.created_at)

    return {
        "items": users,
        "next_cursor": next_cursor,
        "has_more": has_more,
    }
```

**Pros:**
- Consistent — new inserts do not cause page drift
- Fast at any position — always uses an indexed WHERE clause
- Great for infinite scroll UIs

**Cons:**
- Cannot jump to arbitrary page ("show me page 50")
- Cursor becomes invalid if item is deleted
- More complex to implement

---

### Strategy 3: Keyset Pagination

Keyset pagination is the most performant approach. It filters by the actual column values (the "keyset") rather than a position. This is essentially the same as cursor pagination but using columns directly without encoding.

```python
@router.get("/posts/keyset")
async def list_posts_keyset(
    after_id: int | None = Query(None),
    after_created: datetime | None = Query(None),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Keyset pagination. Pass after_id and after_created from the last item
    to get the next page.
    """
    query = select(Post).order_by(Post.created_at.desc(), Post.id.desc()).limit(limit)

    if after_id is not None and after_created is not None:
        query = query.where(
            tuple_(Post.created_at, Post.id) < tuple_(after_created, after_id)
        )

    result = await db.execute(query)
    posts = result.scalars().all()

    return {
        "items": posts,
        "next_page_params": {
            "after_id": posts[-1].id if posts else None,
            "after_created": posts[-1].created_at.isoformat() if posts else None,
        } if len(posts) == limit else None,
    }
```

The key insight: `WHERE (created_at, id) < (%s, %s)` with an index on `(created_at DESC, id DESC)` is an O(log n) operation no matter how far into the dataset you are.

---

### Pagination Strategy Comparison

| Strategy | Implementation | Performance | Jumping to page | Consistency | Use when |
|---|---|---|---|---|---|
| Offset/Limit | Easy | Degrades with large offsets | Yes | No (drift possible) | Admin panels, small datasets |
| Cursor | Medium | Constant | No | Yes | Infinite scroll, feeds |
| Keyset | Medium | Constant | No | Yes | High-volume feeds, APIs |

**Rule of thumb:**
- Dashboard/admin with page numbers → Offset/Limit (users expect page numbers, dataset is not huge)
- Mobile app infinite scroll → Cursor or Keyset
- Public API with millions of records → Keyset

---

### Required Database Index for Keyset

Performance only matters if you have the right index:

```sql
-- For ORDER BY created_at DESC, id DESC keyset pagination
CREATE INDEX idx_posts_keyset ON posts (created_at DESC, id DESC);
```

Without this index, keyset pagination is no faster than offset pagination.

---

### Implementing All Three in FastAPI with a Unified Response Schema

```python
from pydantic import BaseModel
from typing import Generic, TypeVar

T = TypeVar("T")

class OffsetPage(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int

class CursorPage(BaseModel, Generic[T]):
    items: list[T]
    next_cursor: str | None
    has_more: bool

class KeysetPage(BaseModel, Generic[T]):
    items: list[T]
    next_page_params: dict | None  # Pass these as query params for next page
```

---

## Summary

| Topic | Key takeaway |
|---|---|
| Email | Use a transactional email service (SendGrid), send via Celery, never send synchronously |
| Email verification | Store token hash in DB, send plain token via email, single-use with expiry |
| PostgreSQL FTS | Good for most apps, use GIN index + tsvector + trigger |
| Elasticsearch | Use when you need facets, fuzzy search, or high-volume search |
| Offset pagination | Simple but degrades at scale — fine for small datasets and admin UIs |
| Cursor pagination | Consistent, scalable — use for public APIs and feeds |
| Keyset pagination | Most performant — requires good index, no jumping to arbitrary page |

---

*Next: [Multi-tenancy, Rate Limiting, API Versioning & Microservices](./06-advanced-patterns.md)*
