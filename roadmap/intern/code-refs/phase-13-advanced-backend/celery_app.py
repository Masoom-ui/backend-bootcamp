"""
celery_app.py — Celery Application Setup with FastAPI Integration

Production-ready Celery configuration with task definitions, beat scheduling,
and FastAPI lifespan integration.

Install: pip install celery redis flower
Run worker: celery -A code_refs.phase_13_advanced_backend.celery_app worker --loglevel=info
Run beat:   celery -A code_refs.phase_13_advanced_backend.celery_app beat --loglevel=info
Monitor:    celery -A code_refs.phase_13_advanced_backend.celery_app flower
"""

from __future__ import annotations

import logging
import os
from datetime import datetime, timedelta
from typing import Any

from celery import Celery, Task
from celery.schedules import crontab
from celery.signals import task_failure, task_postrun, task_prerun, worker_ready

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration constants (in production, pull from pydantic-settings)
# ---------------------------------------------------------------------------

CELERY_BROKER_URL: str = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND: str = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/1")


# ---------------------------------------------------------------------------
# Celery Application
# ---------------------------------------------------------------------------


def create_celery_app() -> Celery:
    """
    Create and configure the Celery application.

    Separates the broker (task queue) from the result backend (task results)
    on different Redis database indices for clarity.
    """
    app = Celery(
        "myapp",
        broker=CELERY_BROKER_URL,
        backend=CELERY_RESULT_BACKEND,
        include=[
            # List all task modules here so Celery imports them on startup
            # "app.tasks.email_tasks",
            # "app.tasks.report_tasks",
            # "app.tasks.maintenance_tasks",
        ],
    )

    app.conf.update(
        # Serialization
        task_serializer="json",
        result_serializer="json",
        accept_content=["json"],
        # Timezone
        timezone="UTC",
        enable_utc=True,
        # Reliability
        task_acks_late=True,           # Acknowledge AFTER execution, not before
        task_reject_on_worker_lost=True,  # Re-queue if worker dies mid-task
        worker_prefetch_multiplier=1,  # Prevent worker hoarding tasks
        # Results
        task_track_started=True,       # Enable STARTED state
        result_expires=3600,           # Results expire after 1 hour
        result_backend_transport_options={
            "master_name": "mymaster",
        },
        # Retry default behaviour
        task_default_retry_delay=60,   # Default: retry after 60 seconds
        task_max_retries=3,            # Default: max 3 retries
        # Queue routing (defined below)
        task_routes={
            "send_email": {"queue": "emails"},
            "send_sms": {"queue": "notifications"},
            "generate_report": {"queue": "reports"},
            "process_image": {"queue": "media"},
            "cleanup_expired_sessions": {"queue": "maintenance"},
            "send_weekly_digest": {"queue": "maintenance"},
        },
        task_default_queue="default",
        # Beat schedule
        beat_schedule=_build_beat_schedule(),
        beat_schedule_filename="celerybeat-schedule",
    )

    return app


def _build_beat_schedule() -> dict[str, Any]:
    """Define all periodic tasks."""
    return {
        # Send weekly digest emails every Monday at 9:00 AM UTC
        "send-weekly-digest": {
            "task": "send_weekly_digest",
            "schedule": crontab(day_of_week="monday", hour=9, minute=0),
        },
        # Clean up expired sessions every 6 hours
        "cleanup-expired-sessions": {
            "task": "cleanup_expired_sessions",
            "schedule": crontab(minute=0, hour="*/6"),
        },
        # Process subscription renewals every day at midnight
        "process-renewals": {
            "task": "process_subscription_renewals",
            "schedule": crontab(hour=0, minute=0),
        },
        # Warm up cache for popular data every 15 minutes
        "warm-cache": {
            "task": "warm_popular_cache",
            "schedule": crontab(minute="*/15"),
        },
    }


# Global Celery app instance
celery_app: Celery = create_celery_app()


# ---------------------------------------------------------------------------
# Celery Signals — Observability Hooks
# ---------------------------------------------------------------------------


@worker_ready.connect
def on_worker_ready(sender: Any, **kwargs: Any) -> None:
    """Called when a Celery worker starts and is ready to accept tasks."""
    logger.info("Celery worker ready: %s", sender)


@task_prerun.connect
def on_task_start(
    sender: Any,
    task_id: str,
    task: Task,
    args: tuple,
    kwargs: dict,
    **extras: Any,
) -> None:
    """Log before every task executes."""
    logger.info(
        "Task START | id=%s name=%s args=%s",
        task_id,
        task.name,
        args[:2],  # Log first 2 args only to avoid logging sensitive data
    )


@task_postrun.connect
def on_task_finish(
    sender: Any,
    task_id: str,
    task: Task,
    args: tuple,
    kwargs: dict,
    retval: Any,
    state: str,
    **extras: Any,
) -> None:
    """Log after every task completes."""
    logger.info("Task DONE | id=%s name=%s state=%s", task_id, task.name, state)


@task_failure.connect
def on_task_failure(
    sender: Any,
    task_id: str,
    exception: Exception,
    traceback: Any,
    einfo: Any,
    **extras: Any,
) -> None:
    """Alert on task failure — integrate with Sentry/alerting here."""
    logger.error(
        "Task FAILED | id=%s name=%s error=%s",
        task_id,
        sender.name,
        str(exception),
    )
    # In production: sentry_sdk.capture_exception(exception)


# ---------------------------------------------------------------------------
# Task Definitions
# ---------------------------------------------------------------------------


@celery_app.task(
    name="send_email",
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    autoretry_for=(ConnectionError,),
    retry_backoff=True,       # Exponential backoff between retries
    retry_backoff_max=600,    # Cap at 10 minutes
    retry_jitter=True,        # Add randomness to avoid thundering herd
    queue="emails",
)
def send_email(
    self: Task,
    to_email: str,
    subject: str,
    template: str,
    context: dict[str, Any],
) -> dict[str, Any]:
    """
    Send a transactional email.

    This task is idempotent: if the email was already sent (tracked by
    an idempotency key in Redis), it skips without re-sending.

    Args:
        to_email: Recipient email address.
        subject:  Email subject line.
        template: Template name (without extension).
        context:  Template render variables.

    Returns:
        dict with status and recipient.
    """
    import hashlib
    import redis

    # --- Idempotency check ---
    idempotency_key = f"email:sent:{hashlib.sha256(f'{to_email}{template}{context}'.encode()).hexdigest()}"
    r = redis.from_url(CELERY_BROKER_URL, decode_responses=True)

    if r.get(idempotency_key):
        logger.info("Email already sent (idempotency key hit): %s → %s", template, to_email)
        return {"status": "already_sent", "to": to_email}

    try:
        logger.info("Sending email: template=%s to=%s", template, to_email)

        # Replace with your real email service (SendGrid, SES, FastAPI-Mail, etc.)
        # from app.services.email import email_service
        # email_service.send(to=to_email, subject=subject, template=template, context=context)

        # Mark as sent (expires after 24 hours to prevent re-sends)
        r.setex(idempotency_key, 86400, "1")

        logger.info("Email sent successfully: %s → %s", template, to_email)
        return {"status": "sent", "to": to_email, "template": template}

    except Exception as exc:
        logger.error("Email send failed: %s", exc)
        raise self.retry(exc=exc)


@celery_app.task(
    name="generate_report",
    bind=True,
    max_retries=2,
    default_retry_delay=30,
    queue="reports",
    time_limit=300,       # Hard kill after 5 minutes
    soft_time_limit=240,  # Raise SoftTimeLimitExceeded at 4 minutes (allows cleanup)
)
def generate_report(
    self: Task,
    user_id: int,
    report_type: str,
    filters: dict[str, Any],
    output_format: str = "pdf",
) -> dict[str, Any]:
    """
    Generate a data report asynchronously.

    Supports progress reporting via update_state() so the caller can poll
    for real-time progress.

    Args:
        user_id:       Owner of the report.
        report_type:   Type of report (e.g., "sales", "users", "traffic").
        filters:       Filter criteria (date range, categories, etc.).
        output_format: "pdf" or "csv".

    Returns:
        dict with report URL and metadata.
    """
    from celery.exceptions import SoftTimeLimitExceeded

    try:
        logger.info(
            "Generating %s report for user %d (format=%s)", report_type, user_id, output_format
        )

        # Update task state to show progress (client can poll AsyncResult.info)
        self.update_state(state="STARTED", meta={"current": 0, "total": 100, "status": "Collecting data..."})

        # Simulate work phases
        # Phase 1: Collect data
        self.update_state(state="PROGRESS", meta={"current": 30, "total": 100, "status": "Processing..."})

        # Phase 2: Render
        self.update_state(state="PROGRESS", meta={"current": 70, "total": 100, "status": "Generating file..."})

        # Phase 3: Upload to S3
        report_key = f"reports/{user_id}/{report_type}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.{output_format}"
        # await s3_service.upload(...)  # Upload generated report

        self.update_state(state="PROGRESS", meta={"current": 95, "total": 100, "status": "Finalizing..."})

        result = {
            "status": "complete",
            "report_key": report_key,
            "report_url": f"https://cdn.example.com/{report_key}",
            "generated_at": datetime.utcnow().isoformat(),
            "row_count": 1234,  # Replace with actual count
        }

        logger.info("Report generated: %s", report_key)
        return result

    except SoftTimeLimitExceeded:
        logger.error("Report generation timed out for user %d", user_id)
        raise self.retry(exc=TimeoutError("Report generation timed out"))

    except Exception as exc:
        logger.error("Report generation failed: %s", exc)
        raise self.retry(exc=exc)


@celery_app.task(
    name="process_image",
    bind=True,
    max_retries=3,
    queue="media",
    time_limit=60,
)
def process_image(
    self: Task,
    image_key: str,
    user_id: int,
    operations: list[dict],
) -> dict[str, Any]:
    """
    Process an uploaded image (resize, compress, generate thumbnails).

    Args:
        image_key:  S3 object key of the uploaded image.
        user_id:    Owner user ID.
        operations: List of operations to apply:
                    [{"type": "resize", "width": 800, "height": 600},
                     {"type": "thumbnail", "size": 150}]

    Returns:
        dict with processed image keys.
    """
    try:
        logger.info("Processing image %s for user %d", image_key, user_id)

        # In production: download from S3, process with Pillow, re-upload
        # from PIL import Image
        # import io
        # ...

        results = {
            "original": image_key,
            "processed": [],
        }

        for op in operations:
            if op["type"] == "resize":
                new_key = image_key.replace(".", f"_{op['width']}x{op['height']}.")
                results["processed"].append({"type": "resize", "key": new_key})
            elif op["type"] == "thumbnail":
                thumb_key = image_key.replace(".", f"_thumb{op['size']}.")
                results["processed"].append({"type": "thumbnail", "key": thumb_key})

        return results

    except Exception as exc:
        logger.error("Image processing failed for %s: %s", image_key, exc)
        raise self.retry(exc=exc)


# ---------------------------------------------------------------------------
# Periodic Tasks (triggered by Celery Beat)
# ---------------------------------------------------------------------------


@celery_app.task(name="send_weekly_digest", queue="maintenance")
def send_weekly_digest() -> dict[str, Any]:
    """
    Send weekly digest emails to all subscribed users.

    Called by Celery Beat every Monday at 9:00 AM UTC.
    Spawns individual send_email tasks for each user.
    """
    logger.info("Starting weekly digest send job")

    # In production: query DB for users with digest enabled
    # subscribed_users = db.query(User).filter(User.digest_enabled == True).all()
    subscribed_users = []  # placeholder

    tasks_dispatched = 0
    for user in subscribed_users:
        send_email.apply_async(
            kwargs={
                "to_email": user.email,
                "subject": "Your Weekly Digest",
                "template": "weekly_digest",
                "context": {"username": user.name},
            },
            queue="emails",
        )
        tasks_dispatched += 1

    logger.info("Weekly digest: dispatched %d email tasks", tasks_dispatched)
    return {"dispatched": tasks_dispatched}


@celery_app.task(name="cleanup_expired_sessions", queue="maintenance")
def cleanup_expired_sessions() -> dict[str, Any]:
    """
    Remove expired sessions from the database.

    Called by Celery Beat every 6 hours.
    """
    logger.info("Cleaning up expired sessions")

    cutoff = datetime.utcnow() - timedelta(hours=24)
    deleted_count = 0

    # In production:
    # deleted_count = db.execute(
    #     delete(Session).where(Session.expires_at < cutoff)
    # ).rowcount

    logger.info("Deleted %d expired sessions", deleted_count)
    return {"deleted": deleted_count, "cutoff": cutoff.isoformat()}


# ---------------------------------------------------------------------------
# FastAPI Lifespan Integration
# ---------------------------------------------------------------------------

# Wire Celery into FastAPI lifespan for graceful startup/shutdown:
#
# from contextlib import asynccontextmanager
# from fastapi import FastAPI
# from app.worker.celery_app import celery_app
#
# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     # Celery workers are separate processes — no startup needed here.
#     # This is for any in-process Celery usage (e.g., calling tasks).
#     yield
#     # On shutdown: no cleanup needed for Celery from within FastAPI.
#
# app = FastAPI(lifespan=lifespan)
#
# Usage in a route:
#
# @router.post("/send-email", status_code=202)
# async def trigger_email(request: EmailRequest) -> dict:
#     task = send_email.apply_async(
#         kwargs={
#             "to_email": request.to_email,
#             "subject": request.subject,
#             "template": request.template,
#             "context": request.context,
#         }
#     )
#     return {"task_id": task.id, "status": "queued"}
