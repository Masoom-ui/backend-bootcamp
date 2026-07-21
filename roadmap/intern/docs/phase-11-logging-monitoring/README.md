# Phase 11: Logging & Monitoring

> "You can't improve what you can't measure. You can't fix what you can't see."

## Overview

You've built a FastAPI backend. It works on your machine. You've written tests. You're proud.

Now imagine this: it's 2 AM. Your app crashes in production. No one knows why. You have no logs, no metrics, no traces. You're blind. 100,000 users can't use the app. Your team is in panic. You spend 3 days debugging because you have **zero observability**.

This is why Logging & Monitoring exists. This phase transforms your app from a black box into a transparent, observable system.

---

## The Three Pillars of Observability

Modern production systems are built on three pillars. Every serious engineering team uses all three:

```
┌────────────────────────────────────────────────────────────────────┐
│                     THE THREE PILLARS                              │
├──────────────────┬──────────────────────┬──────────────────────────┤
│      LOGS        │       METRICS        │        TRACES            │
├──────────────────┼──────────────────────┼──────────────────────────┤
│  What happened?  │  How is it doing?    │  Where did time go?      │
│                  │                      │                          │
│ "User login      │ 99.9% uptime         │ Request took 2.3s total: │
│  failed with     │ 450ms avg latency    │  - Auth: 50ms            │
│  error 401       │ 2,300 req/sec        │  - DB query: 2,100ms ←!  │
│  at 14:32:01"    │ CPU: 45%             │  - Response: 150ms       │
│                  │ Memory: 1.2 GB       │                          │
│  Discrete events │ Aggregated numbers   │  End-to-end journey      │
└──────────────────┴──────────────────────┴──────────────────────────┘
```

### Pillar 1 — Logs: "What happened?"

Logs are discrete, timestamped events. Think of them as your application's diary.

- `"User john@example.com logged in successfully"`
- `"Database connection failed: timeout after 5000ms"`
- `"Payment processed for order #12345, amount: $99.99"`
- `"Rate limit exceeded for IP 192.168.1.100"`

**Tools:** Python `logging`, `structlog`, `python-json-logger`
**Storage:** Elasticsearch, Loki, CloudWatch Logs, Datadog

### Pillar 2 — Metrics: "How is the system performing?"

Metrics are numerical measurements collected over time. They power dashboards and alerts.

- **Counter:** Total requests received (ever-increasing) → `http_requests_total: 1,450,023`
- **Gauge:** Current active connections (up and down) → `active_connections: 47`
- **Histogram:** Request duration distribution → `p50: 45ms, p95: 210ms, p99: 450ms`
- **Summary:** Similar to histogram, pre-calculated quantiles

**Tools:** Prometheus, StatsD, InfluxDB
**Visualization:** Grafana, Datadog, New Relic

### Pillar 3 — Traces: "Where is the bottleneck?"

A trace follows a single request through every service it touches, timing each step.

```
Trace ID: abc-123-def-456
├── [0ms   ] API Gateway received request
├── [2ms   ] FastAPI router matched /api/v1/users/42
├── [5ms   ] JWT validation middleware
├── [8ms   ] Handler started
│   ├── [8ms  - 108ms ] Redis cache lookup (MISS)
│   └── [109ms - 2109ms] PostgreSQL query ← THIS IS YOUR BUG
├── [2110ms] Response serialization
└── [2115ms] Response sent — 200 OK
```

**Tools:** OpenTelemetry, Jaeger, Zipkin, AWS X-Ray, Datadog APM

---

## Why "It Works on My Machine" Isn't Enough

| Scenario | Without Observability | With Observability |
|---|---|---|
| Production bug | 2–3 day debug marathon, guesswork | Find root cause in minutes with log correlation |
| Perf degradation | "Something feels slow..." | "DB query at line 47 went from 10ms → 2,000ms at 14:30" |
| Security incident | Never know it happened | Alert fires 3 minutes after intrusion detected |
| Capacity planning | "Add more servers and hope" | "We'll need 3x servers by December based on growth trend" |
| Customer complaint | "We can't reproduce it" | "We see 47 errors for user ID 8823 in the last hour" |
| Deployment broke something | Users complain first | Error rate alert fires 2 minutes post-deploy |

### The Real Cost of No Observability

A real story (common at every company):

> **Week 1:** New feature deployed on Friday afternoon.
>
> **Saturday 2 AM:** Users start seeing 500 errors. No one notices.
>
> **Saturday 9 AM:** Customer support gets flooded with tickets.
>
> **Saturday 10 AM:** Engineer gets paged. No logs. No metrics. Just "it's broken."
>
> **Monday:** After 48 hours of adding `print()` statements and guessing, the bug is found: a missing database index causing timeouts under load.
>
> **The fix:** One line of SQL. The debug time: 48 engineer-hours.
>
> **With observability:** P99 latency alert would have fired at 2:03 AM. The slow query would be visible in traces. Fix deployed by 2:30 AM. Total impact: 30 minutes.

---

## What This Module Covers

### 🟢 Easy — Logging in Python & FastAPI
**File:** [01-easy.md](./01-easy.md)

- Python's built-in `logging` module (levels, handlers, formatters)
- Structured JSON logging with `structlog` and `python-json-logger`
- FastAPI request/response logging middleware
- Log levels and when to use each one
- What you should NEVER log (passwords, tokens, PII)

**Time:** ~3 hours | **Difficulty:** Beginner

---

### 🟡 Intermediate — Distributed Tracing & Metrics
**File:** [02-intermediate.md](./02-intermediate.md)

- Correlation IDs / Request IDs for tracing across services
- OpenTelemetry — the open standard for observability
- Prometheus metrics (counters, gauges, histograms)
- Health check endpoints (readiness vs liveness probes)

**Time:** ~5 hours | **Difficulty:** Intermediate

---

### 🔴 Advanced — Production Observability Stack
**File:** [03-advanced.md](./03-advanced.md)

- Grafana dashboards
- Prometheus + Grafana + FastAPI full Docker Compose setup
- Alerting rules
- ELK Stack and Loki for log aggregation
- SLI, SLO, SLA definitions
- On-call culture and postmortems

**Time:** ~8 hours | **Difficulty:** Advanced

---

## Prerequisites

Before starting this phase, ensure you have:
- [ ] A working FastAPI application (from Phase 8–10)
- [ ] Basic Python knowledge
- [ ] Docker installed (for Prometheus/Grafana)
- [ ] `pip` and a virtual environment set up

---

## Learning Objectives

By the end of Phase 11, you will be able to:

- [ ] Set up structured JSON logging in a FastAPI application
- [ ] Add correlation IDs so you can trace a single request through logs
- [ ] Expose Prometheus metrics from your API (`/metrics` endpoint)
- [ ] Create production-ready health check endpoints
- [ ] Build a basic Grafana dashboard showing request rate and latency
- [ ] Define SLI/SLO/SLA for a service
- [ ] Know the steps to take when production goes down (incident response)

---

## Quick Reference — Install Everything

```bash
# Structured logging
pip install structlog python-json-logger

# OpenTelemetry (distributed tracing)
pip install opentelemetry-sdk \
            opentelemetry-instrumentation-fastapi \
            opentelemetry-exporter-otlp

# Prometheus metrics
pip install prometheus-fastapi-instrumentator prometheus-client

# Health checks (async HTTP)
pip install httpx

# All at once (add to requirements.txt)
pip install structlog python-json-logger \
            opentelemetry-sdk opentelemetry-instrumentation-fastapi \
            opentelemetry-exporter-otlp \
            prometheus-fastapi-instrumentator prometheus-client \
            httpx
```

---

## Code References

| File | Description |
|------|-------------|
| [`logging_setup.py`](../../code-refs/phase-11-logging-monitoring/logging_setup.py) | Complete structured logging configuration |
| [`middleware.py`](../../code-refs/phase-11-logging-monitoring/middleware.py) | Request logging, correlation ID, metrics middleware |
| [`health.py`](../../code-refs/phase-11-logging-monitoring/health.py) | Health check endpoints (basic, readiness, liveness) |

---

## Tools & Services Overview

| Tool | Category | What It Does | Free Tier? |
|------|----------|--------------|-----------|
| Python `logging` | Logs | Built-in log framework | Yes (built-in) |
| `structlog` | Logs | Structured/JSON logging | Yes (open source) |
| Prometheus | Metrics | Scrapes and stores metrics | Yes (self-hosted) |
| Grafana | Visualization | Dashboards and alerting | Yes (self-hosted) |
| OpenTelemetry | Tracing | Instrumentation standard | Yes (open source) |
| Jaeger | Tracing | Trace storage and UI | Yes (self-hosted) |
| Elasticsearch | Logs | Log storage and search | Yes (self-hosted) |
| Loki | Logs | Lightweight log aggregation | Yes (self-hosted) |

---

> **Start here:** [01-easy.md — Logging in Python & FastAPI](./01-easy.md)
