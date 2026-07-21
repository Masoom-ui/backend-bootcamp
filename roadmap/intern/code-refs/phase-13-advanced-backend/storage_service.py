"""
storage_service.py — File Storage Service (S3 + Azure Blob)

Production-ready file storage with:
- Abstract StorageProtocol interface
- S3StorageService (AWS S3, MinIO, Cloudflare R2, any S3-compatible)
- AzureBlobStorageService (Azure Blob Storage)
- Presigned URL generation for both providers
- Async-safe uploads using thread pool executors

Install: pip install aioboto3 azure-storage-blob python-magic aiofiles
"""

from __future__ import annotations

import asyncio
import logging
import mimetypes
import os
import uuid
from abc import ABC, abstractmethod
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, BinaryIO, Optional, Protocol, runtime_checkable

logger = logging.getLogger(__name__)

# Thread pool for running synchronous SDK calls in async context
_executor = ThreadPoolExecutor(max_workers=10, thread_name_prefix="storage")


# ---------------------------------------------------------------------------
# Abstract Protocol
# ---------------------------------------------------------------------------


@runtime_checkable
class StorageProtocol(Protocol):
    """
    Protocol (interface) for file storage services.

    Both S3StorageService and AzureBlobStorageService implement this protocol,
    allowing you to swap storage backends via dependency injection.

    Example:
        def get_storage() -> StorageProtocol:
            if settings.STORAGE_BACKEND == "azure":
                return AzureBlobStorageService(...)
            return S3StorageService(...)
    """

    async def upload_file(
        self,
        file_data: bytes,
        destination_key: str,
        content_type: str,
        metadata: dict[str, str] | None = None,
    ) -> str:
        """Upload bytes and return the storage key."""
        ...

    async def get_presigned_url(
        self,
        key: str,
        expiry_seconds: int = 3600,
        for_upload: bool = False,
    ) -> str:
        """Generate a presigned URL for download or upload."""
        ...

    async def delete_file(self, key: str) -> bool:
        """Delete a file. Returns True if deleted, False if not found."""
        ...

    async def file_exists(self, key: str) -> bool:
        """Check if a file exists."""
        ...

    async def get_file_metadata(self, key: str) -> dict[str, Any] | None:
        """Return file metadata (size, content_type, last_modified)."""
        ...


# ---------------------------------------------------------------------------
# Filename utilities
# ---------------------------------------------------------------------------


def generate_safe_filename(original_filename: str, prefix: str = "") -> str:
    """
    Generate a UUID-based filename that is safe for object storage.

    NEVER use user-provided filenames directly — they are a path traversal
    and injection risk.

    Args:
        original_filename: The original file name from the upload.
        prefix:            Optional path prefix (e.g., "avatars/", "reports/").

    Returns:
        A safe key like "avatars/a1b2c3d4e5f6...jpg"
    """
    ext = Path(original_filename).suffix.lower()
    safe_name = f"{uuid.uuid4().hex}{ext}"
    if prefix:
        prefix = prefix.rstrip("/") + "/"
    return f"{prefix}{safe_name}"


def detect_content_type(filename: str, file_bytes: bytes | None = None) -> str:
    """
    Detect MIME type from filename and optionally file bytes.

    Args:
        filename:   Original filename (used for extension-based detection).
        file_bytes: Optional file content for magic-byte detection.

    Returns:
        MIME type string (e.g., "image/jpeg").
    """
    if file_bytes is not None:
        try:
            import magic
            return magic.from_buffer(file_bytes, mime=True)
        except ImportError:
            pass  # fall back to extension-based detection

    mime_type, _ = mimetypes.guess_type(filename)
    return mime_type or "application/octet-stream"


# ---------------------------------------------------------------------------
# S3 Storage Service
# ---------------------------------------------------------------------------


class S3StorageService:
    """
    File storage service backed by Amazon S3 or any S3-compatible store
    (MinIO, Cloudflare R2, Backblaze B2, DigitalOcean Spaces).

    Uses boto3 in a thread pool executor so it does not block the asyncio
    event loop. For fully async, replace with aioboto3.

    Args:
        bucket_name:        S3 bucket name.
        aws_access_key_id:  AWS access key.
        aws_secret_access_key: AWS secret key.
        region_name:        AWS region (e.g., "us-east-1").
        endpoint_url:       Override for S3-compatible stores (e.g., MinIO).
        public_base_url:    Optional CDN URL prefix for public files.

    Example:
        # AWS S3
        storage = S3StorageService(
            bucket_name="my-uploads",
            aws_access_key_id="AKIA...",
            aws_secret_access_key="...",
            region_name="us-east-1",
        )

        # MinIO (local dev)
        storage = S3StorageService(
            bucket_name="uploads",
            aws_access_key_id="minioadmin",
            aws_secret_access_key="minioadmin",
            region_name="us-east-1",
            endpoint_url="http://localhost:9000",
        )
    """

    def __init__(
        self,
        bucket_name: str,
        aws_access_key_id: str,
        aws_secret_access_key: str,
        region_name: str = "us-east-1",
        endpoint_url: str | None = None,
        public_base_url: str | None = None,
    ) -> None:
        import boto3
        from botocore.config import Config

        self._bucket = bucket_name
        self._public_base_url = public_base_url

        self._client = boto3.client(
            "s3",
            region_name=region_name,
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key,
            endpoint_url=endpoint_url,
            config=Config(
                signature_version="s3v4",
                retries={"max_attempts": 3, "mode": "adaptive"},
            ),
        )
        logger.info(
            "S3StorageService initialized: bucket=%s endpoint=%s",
            bucket_name,
            endpoint_url or "aws",
        )

    # ------------------------------------------------------------------
    # Core operations
    # ------------------------------------------------------------------

    async def upload_file(
        self,
        file_data: bytes,
        destination_key: str,
        content_type: str,
        metadata: dict[str, str] | None = None,
    ) -> str:
        """
        Upload bytes to S3.

        Args:
            file_data:       Raw file bytes.
            destination_key: S3 object key (e.g., "avatars/abc123.jpg").
            content_type:    MIME type.
            metadata:        Optional user-defined metadata dict.

        Returns:
            The object key (use to generate presigned URLs later).

        Raises:
            StorageError: If upload fails after retries.
        """
        import io

        extra_args: dict[str, Any] = {"ContentType": content_type}
        if metadata:
            extra_args["Metadata"] = {k: str(v) for k, v in metadata.items()}

        def _upload() -> None:
            self._client.upload_fileobj(
                io.BytesIO(file_data),
                self._bucket,
                destination_key,
                ExtraArgs=extra_args,
            )

        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(_executor, _upload)
            logger.info(
                "S3 upload complete: key=%s size=%d content_type=%s",
                destination_key,
                len(file_data),
                content_type,
            )
            return destination_key

        except Exception as exc:
            logger.error("S3 upload failed for key %s: %s", destination_key, exc)
            raise StorageError(f"Upload failed: {exc}") from exc

    async def get_presigned_url(
        self,
        key: str,
        expiry_seconds: int = 3600,
        for_upload: bool = False,
    ) -> str:
        """
        Generate a presigned URL for secure file access.

        Args:
            key:             S3 object key.
            expiry_seconds:  How long the URL is valid (default: 1 hour).
            for_upload:      If True, generate a PUT presigned URL.

        Returns:
            Presigned URL string.
        """
        operation = "put_object" if for_upload else "get_object"

        def _generate() -> str:
            return self._client.generate_presigned_url(
                operation,
                Params={"Bucket": self._bucket, "Key": key},
                ExpiresIn=expiry_seconds,
            )

        loop = asyncio.get_event_loop()
        url = await loop.run_in_executor(_executor, _generate)
        logger.debug("Generated presigned URL for key %s (expires=%ds)", key, expiry_seconds)
        return url

    async def get_presigned_post(
        self,
        key: str,
        content_type: str,
        max_size_bytes: int = 10 * 1024 * 1024,
        expiry_seconds: int = 300,
    ) -> dict[str, Any]:
        """
        Generate presigned POST fields for direct browser → S3 upload.

        Returns:
            dict with "url" and "fields" — use in a multipart POST form.
        """

        def _generate() -> dict[str, Any]:
            return self._client.generate_presigned_post(
                Bucket=self._bucket,
                Key=key,
                Fields={"Content-Type": content_type},
                Conditions=[
                    {"Content-Type": content_type},
                    ["content-length-range", 1, max_size_bytes],
                ],
                ExpiresIn=expiry_seconds,
            )

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(_executor, _generate)

    async def delete_file(self, key: str) -> bool:
        """
        Delete a file from S3.

        Returns:
            True (S3 delete is idempotent — does not error on missing keys).
        """

        def _delete() -> None:
            self._client.delete_object(Bucket=self._bucket, Key=key)

        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(_executor, _delete)
            logger.info("S3 deleted: key=%s", key)
            return True
        except Exception as exc:
            logger.error("S3 delete failed for key %s: %s", key, exc)
            return False

    async def file_exists(self, key: str) -> bool:
        """Check if an object exists in S3 via HEAD request."""

        def _head() -> bool:
            try:
                self._client.head_object(Bucket=self._bucket, Key=key)
                return True
            except self._client.exceptions.ClientError:
                return False

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(_executor, _head)

    async def get_file_metadata(self, key: str) -> dict[str, Any] | None:
        """Return file metadata without downloading the file."""

        def _head() -> dict[str, Any] | None:
            try:
                response = self._client.head_object(Bucket=self._bucket, Key=key)
                return {
                    "size_bytes": response["ContentLength"],
                    "content_type": response.get("ContentType", "application/octet-stream"),
                    "last_modified": response["LastModified"].isoformat(),
                    "etag": response.get("ETag", "").strip('"'),
                    "metadata": response.get("Metadata", {}),
                }
            except self._client.exceptions.ClientError:
                return None

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(_executor, _head)


# ---------------------------------------------------------------------------
# Azure Blob Storage Service
# ---------------------------------------------------------------------------


class AzureBlobStorageService:
    """
    File storage service backed by Azure Blob Storage.

    Args:
        connection_string: Azure storage account connection string.
        container_name:    Blob container name.
        account_name:      Storage account name (for SAS URL generation).
        account_key:       Storage account key (for SAS URL generation).

    Example:
        storage = AzureBlobStorageService(
            connection_string="DefaultEndpointsProtocol=https;AccountName=...",
            container_name="uploads",
            account_name="mystorageaccount",
            account_key="...",
        )
    """

    def __init__(
        self,
        connection_string: str,
        container_name: str,
        account_name: str | None = None,
        account_key: str | None = None,
    ) -> None:
        from azure.storage.blob import BlobServiceClient

        self._container = container_name
        self._account_name = account_name
        self._account_key = account_key
        self._sync_client = BlobServiceClient.from_connection_string(connection_string)
        self._connection_string = connection_string
        logger.info("AzureBlobStorageService initialized: container=%s", container_name)

    async def upload_file(
        self,
        file_data: bytes,
        destination_key: str,
        content_type: str,
        metadata: dict[str, str] | None = None,
    ) -> str:
        """Upload bytes to Azure Blob Storage."""
        from azure.storage.blob import ContentSettings
        from azure.storage.blob.aio import BlobServiceClient as AsyncBlobClient

        try:
            async with AsyncBlobClient.from_connection_string(self._connection_string) as client:
                blob_client = client.get_blob_client(
                    container=self._container,
                    blob=destination_key,
                )
                await blob_client.upload_blob(
                    data=file_data,
                    overwrite=True,
                    content_settings=ContentSettings(content_type=content_type),
                    metadata=metadata or {},
                )

            logger.info(
                "Azure Blob upload: container=%s key=%s size=%d",
                self._container,
                destination_key,
                len(file_data),
            )
            return destination_key

        except Exception as exc:
            logger.error("Azure Blob upload failed for %s: %s", destination_key, exc)
            raise StorageError(f"Azure upload failed: {exc}") from exc

    async def get_presigned_url(
        self,
        key: str,
        expiry_seconds: int = 3600,
        for_upload: bool = False,
    ) -> str:
        """
        Generate a SAS (Shared Access Signature) URL for the blob.

        Args:
            key:             Blob name.
            expiry_seconds:  Validity period.
            for_upload:      If True, grants write permission.

        Returns:
            SAS URL string.
        """
        from azure.storage.blob import (
            BlobSasPermissions,
            generate_blob_sas,
        )

        if not self._account_name or not self._account_key:
            raise StorageError("account_name and account_key required for SAS URL generation")

        permissions = (
            BlobSasPermissions(write=True, create=True)
            if for_upload
            else BlobSasPermissions(read=True)
        )

        def _generate() -> str:
            sas_token = generate_blob_sas(
                account_name=self._account_name,
                container_name=self._container,
                blob_name=key,
                account_key=self._account_key,
                permission=permissions,
                expiry=datetime.now(tz=timezone.utc) + timedelta(seconds=expiry_seconds),
            )
            return (
                f"https://{self._account_name}.blob.core.windows.net"
                f"/{self._container}/{key}?{sas_token}"
            )

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(_executor, _generate)

    async def delete_file(self, key: str) -> bool:
        """Delete a blob."""
        from azure.storage.blob.aio import BlobServiceClient as AsyncBlobClient
        from azure.core.exceptions import ResourceNotFoundError

        try:
            async with AsyncBlobClient.from_connection_string(self._connection_string) as client:
                blob = client.get_blob_client(container=self._container, blob=key)
                await blob.delete_blob()
            logger.info("Azure Blob deleted: key=%s", key)
            return True
        except ResourceNotFoundError:
            return False
        except Exception as exc:
            logger.error("Azure Blob delete failed for %s: %s", key, exc)
            return False

    async def file_exists(self, key: str) -> bool:
        """Check if a blob exists."""
        from azure.storage.blob.aio import BlobServiceClient as AsyncBlobClient
        from azure.core.exceptions import ResourceNotFoundError

        try:
            async with AsyncBlobClient.from_connection_string(self._connection_string) as client:
                blob = client.get_blob_client(container=self._container, blob=key)
                await blob.get_blob_properties()
            return True
        except ResourceNotFoundError:
            return False
        except Exception:
            return False

    async def get_file_metadata(self, key: str) -> dict[str, Any] | None:
        """Return blob metadata without downloading."""
        from azure.storage.blob.aio import BlobServiceClient as AsyncBlobClient
        from azure.core.exceptions import ResourceNotFoundError

        try:
            async with AsyncBlobClient.from_connection_string(self._connection_string) as client:
                blob = client.get_blob_client(container=self._container, blob=key)
                props = await blob.get_blob_properties()
            return {
                "size_bytes": props.size,
                "content_type": props.content_settings.content_type or "application/octet-stream",
                "last_modified": props.last_modified.isoformat() if props.last_modified else None,
                "etag": props.etag,
                "metadata": dict(props.metadata or {}),
            }
        except ResourceNotFoundError:
            return None


# ---------------------------------------------------------------------------
# Custom Exception
# ---------------------------------------------------------------------------


class StorageError(Exception):
    """Raised when a storage operation fails."""


# ---------------------------------------------------------------------------
# Factory / Dependency
# ---------------------------------------------------------------------------


def create_storage_service(
    backend: str = "s3",
    **kwargs: Any,
) -> StorageProtocol:
    """
    Factory function to create a storage service by name.

    Args:
        backend: "s3" or "azure".
        **kwargs: Keyword arguments passed to the service constructor.

    Returns:
        A configured StorageProtocol implementation.

    Example (FastAPI dependency):
        def get_storage() -> StorageProtocol:
            return create_storage_service(
                backend=settings.STORAGE_BACKEND,
                bucket_name=settings.S3_BUCKET,
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_REGION,
                endpoint_url=settings.S3_ENDPOINT_URL,  # None for real AWS
            )
    """
    if backend == "s3":
        return S3StorageService(**kwargs)
    elif backend == "azure":
        return AzureBlobStorageService(**kwargs)
    else:
        raise ValueError(f"Unknown storage backend: {backend!r}. Use 's3' or 'azure'.")


# ---------------------------------------------------------------------------
# FastAPI Upload Endpoint Example
# ---------------------------------------------------------------------------

# from fastapi import APIRouter, File, UploadFile, Depends, HTTPException
# from app.core.storage import create_storage_service, generate_safe_filename, detect_content_type
#
# router = APIRouter()
#
# ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
# MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5MB
#
# def get_storage() -> StorageProtocol:
#     return create_storage_service(
#         backend=settings.STORAGE_BACKEND,
#         bucket_name=settings.S3_BUCKET,
#         aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
#         aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
#         region_name=settings.AWS_REGION,
#     )
#
# @router.post("/users/me/avatar")
# async def upload_avatar(
#     photo: UploadFile = File(...),
#     storage: StorageProtocol = Depends(get_storage),
#     current_user: User = Depends(get_current_user),
#     db: AsyncSession = Depends(get_db),
# ) -> dict:
#     # 1. Read and validate
#     file_bytes = await photo.read()
#
#     if len(file_bytes) > MAX_IMAGE_SIZE:
#         raise HTTPException(413, "Image too large (max 5MB)")
#
#     content_type = detect_content_type(photo.filename or "", file_bytes)
#     if content_type not in ALLOWED_IMAGE_TYPES:
#         raise HTTPException(415, f"Unsupported image type: {content_type}")
#
#     # 2. Generate safe key
#     key = generate_safe_filename(photo.filename or "upload.jpg", prefix=f"avatars/user-{current_user.id}/")
#
#     # 3. Upload to storage
#     await storage.upload_file(
#         file_data=file_bytes,
#         destination_key=key,
#         content_type=content_type,
#         metadata={"uploaded_by": str(current_user.id)},
#     )
#
#     # 4. Update user record with key
#     await db.execute(update(User).where(User.id == current_user.id).values(avatar_key=key))
#     await db.commit()
#
#     # 5. Return presigned URL
#     url = await storage.get_presigned_url(key, expiry_seconds=900)
#     return {"avatar_url": url, "key": key}
