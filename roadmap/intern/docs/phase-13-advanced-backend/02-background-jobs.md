# Background Jobs — Celery & Task Queues

## Table of Contents
- [Easy: The Mental Model](#easy-the-mental-model)
- [Intermediate: Celery Setup and FastAPI Integration](#intermediate-celery-setup-and-fastapi-integration)
- [Advanced: Routing, Chaining, Kafka, and Idempotency](#advanced-routing-chaining-kafka-and-idempotency)

---

## Easy: The Mental Model

### What Are Background Jobs?

Imagine you walk into a restaurant and order a burger. The waiter does not stand at your table and cook the burger himself. He takes your order, hands it to the kitchen, and comes back to tell you "Your order is placed, it will be ready in 10 minutes." The kitchen (the background worker) processes your order independently while you (the client) go on with your life.

This is a background job system. In web applications, **a background job is any task that is too slow, too heavy, or too unreliable to execute during a synchronous HTTP request/response cycle**.

The HTTP contract says: client sends request → server responds. The client will wait maybe 200ms before showing a spinner, and maybe 30 seconds before timing out. Any work that takes longer than that should be offloaded to a background job.

---

### Why Background Jobs Exist — Real Examples

| Task | Why it cannot be synchronous |
|---|---|
| Sending a welcome email | SMTP can take 2–5 seconds; third-party APIs can be slow or unavailable |
| Generating a PDF report | CPU-intensive, can take 10–60 seconds |
| Processing an uploaded image (resize, thumbnail) | 0.5–5 seconds per image |
| Sending push notifications to 10,000 users | Would take minutes |
| Indexing a product in Elasticsearch | I/O-heavy, can fail and needs retry |
| Charging a credit card | External API with variable latency |
| Sending weekly digest emails | Batch work, not triggered by user action |

Without background jobs, you would make users wait. With background jobs, you respond instantly and do the work later.

---

### The Queue Metaphor

A task queue is exactly like a physical queue (a line at a coffee shop):

```
Producers (FastAPI endpoints)  →  Queue (Redis/RabbitMQ)  →  Workers (Celery)
                                   ┌──────────────────┐
                               ┌──►│  task: send_email │
POST /register    ──── enqueue │   ├──────────────────┤
POST /upload      ──── enqueue │   │  task: resize_img │◄──── Worker 1 picks up
POST /reports     ──── enqueue └──►├──────────────────┤
                                   │  task: gen_report │◄──── Worker 2 picks up
                                   └──────────────────┘
```

- **Producer** — The FastAPI endpoint that creates a task and puts it in the queue
- **Broker** — The message queue that holds tasks (Redis or RabbitMQ)
- **Worker** — A separate process that reads tasks from the queue and executes them
- **Result Backend** — Where task results and status are stored (also Redis)

---

### ASCII Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    FastAPI Application                          │
│                                                                 │
│  POST /send-email  →  send_email.delay(user_id=123)            │
│  POST /reports     →  generate_report.apply_async(args=[user])  │
│                              │                                  │
└──────────────────────────────┼──────────────────────────────────┘
                               │ enqueue
                               ▼
                    ┌──────────────────┐
                    │   Redis / RabbitMQ│    ← Message Broker
                    │   (task queue)   │
                    └────────┬─────────┘
                             │ tasks waiting to be processed
              ┌──────────────┼──────────────┐
              │              │              │
              ▼              ▼              ▼
       ┌─────────┐    ┌─────────┐    ┌─────────┐
       │ Celery  │    │ Celery  │    │ Celery  │   ← Workers
       │ Worker  │    │ Worker  │    │ Worker  │
       │  #1     │    │  #2     │    │  #3     │
       └────┬────┘    └────┬────┘    └────┬────┘
            │              │              │
            └──────────────┼──────────────┘
                           │ results stored
                           ▼
                ┌──────────────────┐
                │   Redis           │    ← Result Backend
                │ (task results)   │
                └──────────────────┘
```

---

## Intermediate: Celery Setup and FastAPI Integration

### Installing Celery

```bash
pip install celery redis flower
# celery — the task queue framework
# redis — broker and result backend
# flower — web-based monitoring dashboard
```

### Celery Application Configuration

Create `app/worker/celery_app.py`:

```python
from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "worker",
    broker=settings.CELERY_BROKER_URL,        # redis://localhost:6379/0
    backend=settings.CELERY_RESULT_BACKEND,   # redis://localhost:6379/1
    include=["app.worker.tasks"],             # task modules to import
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,            # Acknowledge task AFTER completion, not before
    worker_prefetch_multiplier=1,   # Prevent workers from hoarding tasks
    result_expires=3600,            # Results expire after 1 hour
)
```

`task_acks_late=True` is important: if a worker crashes mid-task, the task goes back in the queue instead of being lost.

---

### Defining Tasks

```python
# app/worker/tasks.py
import logging
from celery import Task
from app.worker.celery_app import celery_app

logger = logging.getLogger(__name__)

@celery_app.task(
    name="send_email",
    bind=True,
    max_retries=3,
    default_retry_delay=60,   # retry after 60 seconds
)
def send_email(self: Task, user_id: int, template: str, context: dict) -> dict:
    """Send an email to a user. Retries up to 3 times on failure."""
    try:
        logger.info(f"Sending {template} email to user {user_id}")

        # Simulate email sending (replace with real email service)
        from app.services.email import EmailService
        EmailService.send(user_id=user_id, template=template, context=context)

        return {"status": "sent", "user_id": user_id}

    except Exception as exc:
        logger.error(f"Failed to send email to user {user_id}: {exc}")
        # Raise to trigger retry with exponential backoff
        raise self.retry(exc=exc, countdown=2 ** self.request.retries * 60)


@celery_app.task(name="generate_report", bind=True, max_retries=2)
def generate_report(self: Task, user_id: int, report_type: str, filters: dict) -> dict:
    """Generate a data report. CPU-intensive, runs in background."""
    try:
        logger.info(f"Generating {report_type} report for user {user_id}")
        # ... heavy computation ...
        return {"report_url": f"/reports/{user_id}/{report_type}.pdf", "status": "ready"}
    except Exception as exc:
        raise self.retry(exc=exc, countdown=30)
```

**Why `bind=True`?** It gives the task access to `self`, which is the Task instance. You need it for `self.retry()` and `self.request` (request metadata).

---

### Calling Tasks from FastAPI

There are two ways to enqueue a task:

```python
# Method 1: .delay() — shorthand, positional args only
send_email.delay(user_id=123, template="welcome", context={"name": "Alice"})

# Method 2: .apply_async() — full control
send_email.apply_async(
    kwargs={"user_id": 123, "template": "welcome", "context": {}},
    countdown=10,       # delay 10 seconds before executing
    expires=3600,       # discard if not consumed within 1 hour
    queue="emails",     # send to specific queue
    priority=5,         # message priority (0-9)
)
```

---

### Full FastAPI Integration Example

```python
# app/routers/reports.py
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from celery.result import AsyncResult
from app.worker.tasks import generate_report
from app.worker.celery_app import celery_app

router = APIRouter(prefix="/reports", tags=["reports"])

@router.post("/", status_code=202)
async def create_report(
    report_type: str,
    filters: dict,
    current_user: User = Depends(get_current_user),
) -> dict:
    """
    Enqueue a report generation job.
    Returns 202 Accepted with a task_id to poll for status.
    """
    task = generate_report.apply_async(
        kwargs={
            "user_id": current_user.id,
            "report_type": report_type,
            "filters": filters,
        }
    )
    return {
        "task_id": task.id,
        "status": "queued",
        "status_url": f"/reports/{task.id}/status",
    }


@router.get("/{task_id}/status")
async def get_report_status(task_id: str) -> dict:
    """
    Poll for task status.
    Returns current state and result if completed.
    """
    result = AsyncResult(task_id, app=celery_app)

    if result.state == "PENDING":
        return {"task_id": task_id, "status": "queued", "progress": 0}

    elif result.state == "STARTED":
        meta = result.info or {}
        return {
            "task_id": task_id,
            "status": "running",
            "progress": meta.get("current", 0),
        }

    elif result.state == "SUCCESS":
        return {
            "task_id": task_id,
            "status": "complete",
            "result": result.result,
        }

    elif result.state == "FAILURE":
        return {
            "task_id": task_id,
            "status": "failed",
            "error": str(result.result),
        }

    return {"task_id": task_id, "status": result.state}
```

---

### Task States

```
PENDING  → Task queued, not yet picked up by a worker
STARTED  → Worker picked it up, currently executing
SUCCESS  → Task completed successfully
FAILURE  → Task raised an unhandled exception
RETRY    → Task failed, scheduled for retry
REVOKED  → Task was cancelled before execution
```

The client polls `/reports/{task_id}/status` to see transitions through these states.

---

### Celery Worker — Running It

Start a worker in development:

```bash
celery -A app.worker.celery_app worker --loglevel=info --concurrency=4
```

- `-A app.worker.celery_app` — tells Celery where to find the app instance
- `--loglevel=info` — show info logs
- `--concurrency=4` — 4 worker processes (use CPU count in production)

In production (Docker), run workers as separate containers:

```dockerfile
# Dockerfile.worker
FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["celery", "-A", "app.worker.celery_app", "worker", "--loglevel=info"]
```

---

### Celery Beat — Periodic Tasks (Cron Jobs)

Celery Beat is the scheduler. It sends tasks on a schedule.

```python
# In celery_app.py
from celery.schedules import crontab

celery_app.conf.beat_schedule = {
    "send-weekly-digest": {
        "task": "send_weekly_digest",
        "schedule": crontab(day_of_week="monday", hour=9, minute=0),
        "args": [],
    },
    "cleanup-expired-sessions": {
        "task": "cleanup_sessions",
        "schedule": crontab(hour="*/6"),   # Every 6 hours
    },
    "check-subscription-renewals": {
        "task": "process_renewals",
        "schedule": crontab(minute=0, hour=0),   # Daily at midnight
    },
}
```

Start the beat scheduler separately from workers:

```bash
celery -A app.worker.celery_app beat --loglevel=info
```

---

### Monitoring with Flower

Flower provides a web UI to monitor queues, workers, and tasks:

```bash
celery -A app.worker.celery_app flower --port=5555
```

Open `http://localhost:5555` to see:
- Active workers
- Task history and status
- Queue lengths
- Rate statistics

In production, put Flower behind authentication — it shows your entire task queue.

---

### Error Handling and Retries

```python
@celery_app.task(
    name="process_payment",
    bind=True,
    max_retries=5,
    default_retry_delay=60,
    autoretry_for=(ConnectionError, TimeoutError),  # Auto-retry on these exceptions
    retry_backoff=True,          # Exponential backoff (1s, 2s, 4s, 8s...)
    retry_backoff_max=600,       # Cap backoff at 10 minutes
    retry_jitter=True,           # Add randomness to prevent thundering herd
)
def process_payment(self, payment_id: int):
    ...
```

**Manual retry with custom countdown:**
```python
except TemporaryFailure as exc:
    raise self.retry(exc=exc, countdown=2 ** self.request.retries * 10)
    # Retry 1: 10s, Retry 2: 20s, Retry 3: 40s
```

---

## Advanced: Routing, Chaining, Kafka, and Idempotency

### Task Routing — Different Queues for Different Priorities

Not all tasks are equal. An "upload image" task should not block a "send password reset email" task. Use separate queues:

```python
# celery_app.py
celery_app.conf.task_routes = {
    "send_email": {"queue": "emails"},
    "send_sms": {"queue": "notifications"},
    "generate_report": {"queue": "heavy_work"},
    "process_image": {"queue": "heavy_work"},
    "cleanup_sessions": {"queue": "maintenance"},
}

celery_app.conf.task_default_queue = "default"
```

Start workers for specific queues:

```bash
# High-priority worker for emails (fast tasks)
celery -A app.worker.celery_app worker -Q emails --concurrency=8

# Separate worker for heavy work (resource-intensive)
celery -A app.worker.celery_app worker -Q heavy_work --concurrency=2

# Default worker
celery -A app.worker.celery_app worker -Q default --concurrency=4
```

---

### Task Chaining, Groups, and Chords

**Chain** — Execute tasks in sequence, passing result of each to the next:

```python
from celery import chain

# download → process → notify
workflow = chain(
    download_file.s(file_url),
    process_image.s(),        # receives output of download_file
    notify_user.s(user_id=123),
)
result = workflow.apply_async()
```

**Group** — Execute tasks in parallel:

```python
from celery import group

# Send emails to 1000 users in parallel
tasks = group(send_email.s(user_id=uid) for uid in user_ids)
result = tasks.apply_async()
result.get()  # Wait for all to complete
```

**Chord** — Group + callback (run callback after all parallel tasks complete):

```python
from celery import chord

# Process 10 files in parallel, then generate a summary report
result = chord(
    group(process_file.s(file_id) for file_id in file_ids),
    generate_summary_report.s(report_id=42),  # called when all done
).apply_async()
```

---

### Rate Limiting Tasks

Prevent overloading external APIs:

```python
@celery_app.task(
    name="call_external_api",
    rate_limit="10/m",  # Maximum 10 calls per minute across ALL workers
)
def call_external_api(payload: dict):
    ...
```

---

### RabbitMQ vs Redis as Broker

| Feature | Redis | RabbitMQ |
|---|---|---|
| Setup complexity | Simple | Moderate |
| Persistence | Optional (RDB/AOF) | Yes (durable queues) |
| Message routing | Basic | Advanced (exchanges, bindings) |
| Dead letter queues | Manual | Native support |
| At-least-once delivery | Yes (acks_late) | Yes |
| Exactly-once delivery | No | No (very hard in distributed systems) |
| Throughput | Very high | High |

**Use Redis when:** You already have Redis, simple queue needs, fast setup.  
**Use RabbitMQ when:** Complex routing, guaranteed delivery, large enterprise setup.

---

### Kafka Overview — Event Streaming vs Message Queuing

Celery/RabbitMQ/Redis queues are **message queues**: each message is consumed by one worker and gone.

Kafka is an **event streaming platform**: messages (events) are appended to a log and retained. Multiple consumers can read the same event independently. Events can be replayed.

| Aspect | Celery/Queue | Kafka |
|---|---|---|
| Message retention | Deleted after consumption | Retained for configured period |
| Consumer model | Competing consumers (1 message → 1 worker) | Consumer groups (1 message → 1 per group) |
| Ordering | Per-queue (approximate) | Per-partition (strict) |
| Throughput | High | Very high (millions/sec) |
| Use case | Task distribution | Event streaming, audit log, analytics |
| Complexity | Low | High |

**Use Kafka when:** you need multiple services to react to the same event, event sourcing, audit logging, real-time analytics pipelines.

---

### Idempotency in Tasks

An idempotent task can run multiple times without causing unintended side effects. This is critical because tasks **will** be retried on failure.

**Non-idempotent (bad):**
```python
@celery_app.task
def send_welcome_email(user_id: int):
    email_service.send(user_id, "welcome")
    # If this crashes after send() but before returning, it retries → user gets 2 emails
```

**Idempotent (good):**
```python
@celery_app.task
def send_welcome_email(user_id: int):
    # Check if email was already sent
    if email_log.exists(user_id=user_id, template="welcome"):
        logger.info(f"Welcome email already sent to {user_id}, skipping")
        return {"status": "already_sent"}

    email_service.send(user_id, "welcome")
    email_log.record(user_id=user_id, template="welcome")
    return {"status": "sent"}
```

Strategies for idempotency:
1. **Check-before-act** — Query state before performing action
2. **Idempotency key** — Store a key in Redis before acting; skip if key exists
3. **Database upsert** — Use INSERT ON CONFLICT DO NOTHING
4. **Status field** — Track task completion in DB, skip if already done

---

### Dead Letter Queues

When a task fails all retry attempts, it goes to a Dead Letter Queue (DLQ). This allows you to inspect failed tasks and manually reprocess them.

With Redis as broker (manual DLQ pattern):

```python
@celery_app.task(bind=True, max_retries=3)
def fragile_task(self, payload: dict):
    try:
        perform_work(payload)
    except Exception as exc:
        if self.request.retries >= self.max_retries:
            # Send to DLQ
            dead_letter_queue.enqueue({
                "task": "fragile_task",
                "payload": payload,
                "error": str(exc),
                "failed_at": datetime.utcnow().isoformat(),
            })
            return  # Do not retry further
        raise self.retry(exc=exc)
```

With RabbitMQ, DLQs are a native broker feature configurable without application code.

---

### Summary Checklist

Before shipping your Celery setup to production:

- [ ] `task_acks_late=True` — prevents task loss on worker crash
- [ ] `worker_prefetch_multiplier=1` — prevents uneven task distribution
- [ ] All tasks are idempotent — safe to retry
- [ ] Tasks use `max_retries` — no infinite retry loops
- [ ] Retry uses exponential backoff — avoids thundering herd
- [ ] Heavy and light tasks use separate queues
- [ ] Flower is deployed and authenticated
- [ ] Worker containers restart on crash (Docker `restart: unless-stopped`)
- [ ] Result TTL is set — results do not accumulate forever
- [ ] Beat runs as exactly one instance — multiple beat schedulers will double-trigger tasks

---

*Next: [WebSockets & Real-time Features](./03-websockets.md)*
