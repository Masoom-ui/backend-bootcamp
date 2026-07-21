# File Upload & Object Storage

## Table of Contents
- [Multipart File Uploads in FastAPI](#multipart-file-uploads-in-fastapi)
- [File Validation](#file-validation)
- [Local Storage vs Object Storage](#local-storage-vs-object-storage)
- [S3-Compatible Storage](#s3-compatible-storage)
- [boto3 for AWS S3](#boto3-for-aws-s3)
- [Presigned URLs](#presigned-urls)
- [Azure Blob Storage](#azure-blob-storage)
- [MinIO for Local Development](#minio-for-local-development)
- [Upload Flow in Production](#upload-flow-in-production)
- [Serving Files Securely](#serving-files-securely)

---

## Multipart File Uploads in FastAPI

HTTP file uploads use the `multipart/form-data` content type. The browser (or client) encodes the file data into a multi-part body alongside any form fields.

### Installation

```bash
pip install python-multipart aiofiles
# python-multipart: required by FastAPI to handle multipart/form-data
# aiofiles: async file I/O for writing files without blocking
```

### Basic File Upload

```python
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse

app = FastAPI()

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)) -> JSONResponse:
    """Basic file upload endpoint."""
    contents = await file.read()
    return JSONResponse({
        "filename": file.filename,
        "content_type": file.content_type,
        "size_bytes": len(contents),
    })
```

### Reading Large Files Without Loading Entire Contents into Memory

For large files, stream in chunks instead of calling `.read()` all at once:

```python
import aiofiles
import os

@app.post("/upload/large")
async def upload_large_file(file: UploadFile = File(...)) -> dict:
    save_path = f"/tmp/{file.filename}"
    chunk_size = 1024 * 1024  # 1MB chunks

    async with aiofiles.open(save_path, "wb") as out_file:
        while chunk := await file.read(chunk_size):
            await out_file.write(chunk)

    file_size = os.path.getsize(save_path)
    return {"filename": file.filename, "saved_to": save_path, "size": file_size}
```

### Multiple File Upload

```python
from typing import Annotated

@app.post("/upload/multiple")
async def upload_multiple(files: list[UploadFile] = File(...)) -> dict:
    results = []
    for file in files:
        content = await file.read()
        results.append({
            "filename": file.filename,
            "size": len(content),
            "content_type": file.content_type,
        })
    return {"uploaded": results}
```

### Upload with Form Fields

```python
from fastapi import Form

@app.post("/upload/profile-photo")
async def upload_profile_photo(
    photo: UploadFile = File(...),
    description: str = Form(""),
    is_public: bool = Form(False),
) -> dict:
    # file and form fields together
    content = await photo.read()
    return {
        "filename": photo.filename,
        "description": description,
        "is_public": is_public,
        "size": len(content),
    }
```

---

## File Validation

Never trust uploaded files. Validate type, size, and MIME type before processing.

### Size Validation

```python
from fastapi import Request, HTTPException
import magic   # pip install python-magic

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

async def validate_file_size(file: UploadFile) -> bytes:
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {MAX_FILE_SIZE // 1024 // 1024}MB",
        )
    # Reset pointer so file can be read again
    await file.seek(0)
    return content
```

### MIME Type Validation (Do Not Trust the Client)

The `content_type` field comes from the client header — it can be spoofed. Always validate the actual file contents:

```python
import magic

ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image/png",
    "image/gif",
    "image/webp",
}

ALLOWED_DOCUMENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}

def detect_mime_type(file_bytes: bytes) -> str:
    """Detect actual MIME type from file bytes, ignoring client headers."""
    return magic.from_buffer(file_bytes, mime=True)

async def validate_image(file: UploadFile) -> tuple[bytes, str]:
    content = await file.read()

    # Check size
    if len(content) > 5 * 1024 * 1024:  # 5MB for images
        raise HTTPException(status_code=413, detail="Image too large (max 5MB)")

    # Check actual MIME type
    mime_type = detect_mime_type(content)
    if mime_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type: {mime_type}. Allowed: {ALLOWED_IMAGE_TYPES}",
        )

    return content, mime_type
```

### File Extension Validation

Extensions are cosmetic but useful for defense-in-depth:

```python
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".pdf"}

def validate_extension(filename: str) -> str:
    """Extract and validate file extension."""
    if not filename:
        raise HTTPException(status_code=400, detail="Filename required")

    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail=f"File extension {ext!r} not allowed",
        )
    return ext
```

### Sanitize Filenames

Never use the user-provided filename directly as a path — it is a path traversal attack vector:

```python
import uuid
import os
from pathlib import Path

def sanitize_filename(original_filename: str) -> str:
    """Generate a safe, unique filename. NEVER use user-provided names directly."""
    ext = Path(original_filename).suffix.lower()
    # Generate UUID-based name — completely safe
    return f"{uuid.uuid4().hex}{ext}"

# Usage
safe_name = sanitize_filename(file.filename)  # e.g., "a1b2c3d4e5f6...jpg"
```

---

## Local Storage vs Object Storage

### Local Storage

Saving files to the server's filesystem:

**Pros:** Simple, no external service, free  
**Cons:**
- Does not scale horizontally (each server has different files)
- Files are lost if the server is destroyed
- No CDN integration
- You manage backups manually

**Use when:** Local development and prototyping only. Never in production for user uploads.

### Object Storage

A cloud service (S3, Azure Blob, GCS) that stores files at scale:

**Pros:**
- Infinitely scalable
- Highly durable (S3: 99.999999999% durability)
- CDN integration
- Presigned URLs for secure direct access
- Cheap per-GB pricing

**Cons:**
- Requires API calls (latency)
- Costs money (usually very cheap)
- Vendor dependency

**Use when:** Any production application that handles file uploads.

---

## S3-Compatible Storage

### The S3 API Has Become a Standard

Amazon S3 defined the object storage API. Now many services implement the same API:

| Service | Notes |
|---|---|
| AWS S3 | The original, most mature |
| Azure Blob Storage | Azure's object storage (different API) |
| Google Cloud Storage | Supports S3-compatible API (Interoperability) |
| MinIO | Self-hosted, fully S3-compatible |
| Cloudflare R2 | S3-compatible, no egress fees |
| Backblaze B2 | S3-compatible, very cheap |
| DigitalOcean Spaces | S3-compatible |

This means code written for S3 (using boto3) works on MinIO, Cloudflare R2, and others with just a URL change. Huge advantage.

---

## boto3 for AWS S3

```bash
pip install boto3
```

### Client Setup

```python
import boto3
from botocore.config import Config

# AWS S3
s3_client = boto3.client(
    "s3",
    region_name="us-east-1",
    aws_access_key_id="AKIAIOSFODNN7EXAMPLE",
    aws_secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
)

# MinIO (S3-compatible, local dev)
minio_client = boto3.client(
    "s3",
    endpoint_url="http://localhost:9000",
    aws_access_key_id="minioadmin",
    aws_secret_access_key="minioadmin",
    region_name="us-east-1",
    config=Config(signature_version="s3v4"),
)
```

### Core S3 Operations

```python
# Upload file
s3_client.upload_fileobj(
    file_obj,           # file-like object
    bucket_name,        # e.g., "my-uploads-bucket"
    object_key,         # e.g., "photos/user-123/avatar.jpg"
    ExtraArgs={"ContentType": "image/jpeg"},
)

# Upload bytes
s3_client.put_object(
    Bucket=bucket_name,
    Key=object_key,
    Body=file_bytes,
    ContentType="image/jpeg",
)

# Download file
s3_client.download_fileobj(bucket_name, object_key, file_obj)

# Delete file
s3_client.delete_object(Bucket=bucket_name, Key=object_key)

# List objects
response = s3_client.list_objects_v2(Bucket=bucket_name, Prefix="photos/user-123/")
for obj in response.get("Contents", []):
    print(obj["Key"])

# Check if object exists
try:
    s3_client.head_object(Bucket=bucket_name, Key=object_key)
    exists = True
except s3_client.exceptions.ClientError:
    exists = False
```

### Async Uploads with aioboto3

boto3 is synchronous. For FastAPI (async), use `aioboto3`:

```bash
pip install aioboto3
```

```python
import aioboto3

async def upload_file_async(
    file_bytes: bytes,
    bucket: str,
    key: str,
    content_type: str,
) -> str:
    session = aioboto3.Session()
    async with session.client(
        "s3",
        endpoint_url=settings.S3_ENDPOINT_URL,
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
    ) as s3:
        await s3.put_object(
            Bucket=bucket,
            Key=key,
            Body=file_bytes,
            ContentType=content_type,
        )
    return f"https://{bucket}.s3.amazonaws.com/{key}"
```

---

## Presigned URLs

A presigned URL is a temporary URL that grants access to a private S3 object without requiring credentials. The URL contains a cryptographic signature that expires.

### Why Presigned URLs?

Two ways to serve private files:
1. **Proxy through your API** — Client requests your API → API fetches from S3 → sends to client. Adds latency and bandwidth cost.
2. **Presigned URL** — Client requests URL → API generates presigned URL → redirects client directly to S3. Client downloads directly from S3.

Presigned URLs are almost always better: lower latency, S3 handles bandwidth, your API is not a bottleneck.

### Generate Presigned URL for Download

```python
def generate_presigned_url(
    bucket: str,
    key: str,
    expiry_seconds: int = 3600,
) -> str:
    url = s3_client.generate_presigned_url(
        "get_object",
        Params={"Bucket": bucket, "Key": key},
        ExpiresIn=expiry_seconds,
    )
    return url

# Returns something like:
# https://bucket.s3.amazonaws.com/photos/user-123/avatar.jpg
# ?X-Amz-Algorithm=AWS4-HMAC-SHA256
# &X-Amz-Credential=...
# &X-Amz-Date=...
# &X-Amz-Expires=3600
# &X-Amz-SignedHeaders=host
# &X-Amz-Signature=...
```

### Generate Presigned URL for Direct Upload (Client → S3)

This allows clients to upload directly to S3, bypassing your API entirely:

```python
def generate_presigned_upload_url(
    bucket: str,
    key: str,
    content_type: str,
    expiry_seconds: int = 300,
) -> dict:
    """
    Client uses these fields to POST directly to S3.
    No data flows through your API server.
    """
    presigned_post = s3_client.generate_presigned_post(
        Bucket=bucket,
        Key=key,
        Fields={"Content-Type": content_type},
        Conditions=[
            {"Content-Type": content_type},
            ["content-length-range", 1, 10 * 1024 * 1024],  # 1 byte – 10MB
        ],
        ExpiresIn=expiry_seconds,
    )
    return presigned_post  # {"url": "...", "fields": {...}}
```

Client-side usage:
```javascript
const { url, fields } = await api.getUploadUrl("photo.jpg", "image/jpeg");
const formData = new FormData();
Object.entries(fields).forEach(([k, v]) => formData.append(k, v));
formData.append("file", selectedFile);
await fetch(url, { method: "POST", body: formData });
```

---

## Azure Blob Storage

Azure's object storage uses a different API (not S3-compatible) with its own SDK:

```bash
pip install azure-storage-blob
```

```python
from azure.storage.blob.aio import BlobServiceClient
from azure.storage.blob import generate_blob_sas, BlobSasPermissions
from datetime import datetime, timedelta

class AzureBlobService:
    def __init__(self, connection_string: str, container: str):
        self.client = BlobServiceClient.from_connection_string(connection_string)
        self.container = container

    async def upload(
        self, blob_name: str, data: bytes, content_type: str
    ) -> str:
        async with self.client:
            container_client = self.client.get_container_client(self.container)
            await container_client.upload_blob(
                name=blob_name,
                data=data,
                content_settings={"content_type": content_type},
                overwrite=True,
            )
        account = self.client.account_name
        return f"https://{account}.blob.core.windows.net/{self.container}/{blob_name}"

    def get_sas_url(self, blob_name: str, expiry_hours: int = 1) -> str:
        sas_token = generate_blob_sas(
            account_name=self.client.account_name,
            container_name=self.container,
            blob_name=blob_name,
            account_key=self.client.credential.account_key,
            permission=BlobSasPermissions(read=True),
            expiry=datetime.utcnow() + timedelta(hours=expiry_hours),
        )
        account = self.client.account_name
        return (
            f"https://{account}.blob.core.windows.net"
            f"/{self.container}/{blob_name}?{sas_token}"
        )
```

---

## MinIO for Local Development

MinIO is a self-hosted, S3-compatible object store. Run it with Docker for local development:

```yaml
# docker-compose.yml
services:
  minio:
    image: minio/minio:latest
    ports:
      - "9000:9000"    # API
      - "9001:9001"    # Web console
    environment:
      MINIO_ROOT_USER: minioadmin
      MINIO_ROOT_PASSWORD: minioadmin123
    command: server /data --console-address ":9001"
    volumes:
      - minio_data:/data

volumes:
  minio_data:
```

Create a bucket via the console at `http://localhost:9001` or via CLI:
```bash
pip install minio
python -c "
from minio import Minio
client = Minio('localhost:9000', access_key='minioadmin', secret_key='minioadmin123', secure=False)
client.make_bucket('uploads')
print('Bucket created')
"
```

Your boto3 code works identically — just change the endpoint URL:
```python
MINIO_CLIENT = boto3.client(
    "s3",
    endpoint_url="http://localhost:9000",
    aws_access_key_id="minioadmin",
    aws_secret_access_key="minioadmin123",
    region_name="us-east-1",
)
```

---

## Upload Flow in Production

Complete end-to-end flow for a profile photo upload:

```
1. Client sends POST /users/me/avatar with image file
2. FastAPI validates: size ≤ 5MB, MIME type is image/*
3. Generate a UUID-based safe filename
4. Upload bytes to S3
5. Store the S3 URL (or just the key) in the database
6. Return the public/presigned URL to the client

Client                FastAPI                  S3              Database
  │                      │                      │                   │
  │ POST /avatar (file)  │                      │                   │
  ├─────────────────────►│                      │                   │
  │                      │ validate(type, size) │                   │
  │                      │ sanitize_filename()  │                   │
  │                      │                      │                   │
  │                      │ upload(bytes, key)   │                   │
  │                      ├─────────────────────►│                   │
  │                      │◄──────── OK ─────────│                   │
  │                      │                      │                   │
  │                      │ UPDATE users SET avatar_url=...          │
  │                      ├──────────────────────────────────────────►│
  │                      │◄───────────────── OK ─────────────────────│
  │                      │                      │                   │
  │◄─ {avatar_url: ...} ─│                      │                   │
```

---

## Serving Files Securely

### Presigned URLs (Recommended)

For private files, generate presigned URLs that expire:

```python
@router.get("/users/{user_id}/avatar")
async def get_avatar_url(user_id: int, ...) -> dict:
    user = await user_service.get(user_id)
    if not user.avatar_key:
        raise HTTPException(404, "No avatar set")

    url = generate_presigned_url(
        bucket=settings.S3_BUCKET,
        key=user.avatar_key,
        expiry_seconds=900,  # 15 minutes
    )
    return {"url": url, "expires_in": 900}
```

### Public Files with CDN

For public files (public product images, public avatars), make them publicly accessible and put a CDN in front:
- S3 + CloudFront (AWS)
- Azure Blob + Azure CDN
- S3 + Cloudflare

Store the CDN URL in your database, not the raw S3 URL. If you switch CDNs, you only change a config variable.

### Never Serve Files by Proxying Through Your API

```python
# BAD — your API becomes a bandwidth bottleneck
@router.get("/files/{file_id}")
async def get_file(file_id: str):
    content = s3_client.get_object(Bucket=bucket, Key=file_id)["Body"].read()
    return Response(content=content)  # Don't do this

# GOOD — redirect to presigned URL
@router.get("/files/{file_id}")
async def get_file(file_id: str):
    url = generate_presigned_url(bucket, file_id)
    return RedirectResponse(url=url, status_code=302)
```

---

## Summary Checklist

- [ ] File size validated before processing
- [ ] MIME type detected from bytes, not from client headers
- [ ] Filename sanitized — UUID-based, not user-provided
- [ ] Files uploaded to object storage (S3/Azure/MinIO), not local disk
- [ ] S3 bucket is private — no public-read ACL
- [ ] Files served via presigned URLs with short TTL
- [ ] Upload fails gracefully if S3 is unavailable
- [ ] Large files streamed in chunks (not loaded fully into memory)
- [ ] Virus scanning for user-uploaded files (ClamAV or cloud service)

---

*Next: [Email, Search & Advanced Pagination](./05-email-search-pagination.md)*
