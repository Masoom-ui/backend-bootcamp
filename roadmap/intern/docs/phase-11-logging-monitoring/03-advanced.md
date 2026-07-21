# 🔴 Advanced — Production Observability Stack

> **Difficulty:** Advanced | **Time:** ~8 hours | **Prerequisites:** Phase 11 Intermediate completed, Docker installed

---

## Table of Contents

1. [Grafana Dashboards](#grafana)
2. [Full Prometheus + Grafana + FastAPI Stack](#full-stack)
3. [Alerting in Grafana](#alerting)
4. [Distributed Tracing with Jaeger](#jaeger)
5. [Log Aggregation: ELK Stack](#elk-stack)
6. [Log Aggregation: Loki + Grafana (Recommended)](#loki)
7. [SLI, SLO, SLA](#slo)
8. [On-Call Runbooks](#runbooks)
9. [Postmortem Culture](#postmortems)
10. [Exercises](#exercises)

---

## 1. Grafana Dashboards {#grafana}

### What is Grafana?

Grafana is the industry-standard **visualization and alerting** platform for observability. It connects to your data sources (Prometheus, Loki, Elasticsearch, etc.) and lets you build dashboards with graphs, tables, alerts, and more.

**Why Grafana instead of just Prometheus UI?**
- Prometheus UI is for ad-hoc queries, not dashboards
- Grafana has rich panel types: time-series, stat, gauge, heatmap, table
- Grafana manages alert rules and routes alerts to PagerDuty, Slack, email
- Grafana handles multiple data sources in one dashboard
- Teams can share dashboards, annotate deployments, set thresholds

### Core Grafana Concepts

#### Data Sources
Grafana connects to your data. Common data sources:
- **Prometheus** — metrics
- **Loki** — logs
- **Elasticsearch** — logs + metrics
- **Jaeger** — traces
- **PostgreSQL** — direct SQL queries
- **CloudWatch** — AWS metrics

#### Panels
Individual visualization elements:
- **Time series** — line/area chart for metrics over time
- **Stat** — single big number (e.g., "Current RPS: 1,450")
- **Gauge** — arc gauge for percentages (e.g., CPU 45%)
- **Bar chart** — compare values across categories
- **Table** — tabular data with sorting and filtering
- **Logs** — display log entries from Loki/Elasticsearch
- **Heatmap** — request latency distribution over time

#### Dashboard Design for APIs

A well-designed API dashboard has four sections (the "RED Method"):

```
┌─────────────────────────────────────────────────────────────────┐
│  MY API DASHBOARD                              Last: 1h  [Refresh]│
├─────────────────────────────────────────────────────────────────┤
│  RATE (requests/sec)    │  ERRORS (%)    │  DURATION (p99 ms)   │
│  ████████ 1,450         │  ███ 0.02%     │  ████████ 45ms       │
├─────────────────────────────────────────────────────────────────┤
│                    REQUESTS OVER TIME                            │
│  2k ┤                                                           │
│  1k ┤▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄  │
│     └──────────────────────────────────────────────────────    │
├─────────────────────────────────────────────────────────────────┤
│              LATENCY PERCENTILES                │  ERROR RATE  │
│  p50 ── 12ms                                    │  ▄ 0.05%     │
│  p95 ── 45ms                                    │  ▄ 0.02%     │
│  p99 ── 180ms                                   │             │
├─────────────────────────────────────────────────────────────────┤
│         REQUEST COUNT BY ENDPOINT                               │
│  /api/users   ████████████████████ 8,234                        │
│  /api/orders  ████████████ 4,123                                │
│  /api/health  ████ 1,234                                        │
└─────────────────────────────────────────────────────────────────┘
```

### Setting Up Grafana Panels

After starting Grafana (see Full Stack section), add panels with these PromQL queries:

**Request Rate (requests/second):**
```promql
sum(rate(http_requests_total[5m]))
```

**Error Rate (percentage):**
```promql
(
  sum(rate(http_requests_total{status=~"5.."}[5m]))
  /
  sum(rate(http_requests_total[5m]))
) * 100
```

**P99 Latency:**
```promql
histogram_quantile(0.99,
  sum by (le) (rate(http_request_duration_seconds_bucket[5m]))
)
```

**Request Rate by Endpoint (for table panel):**
```promql
sum by (path) (rate(http_requests_total[5m]))
```

**Active Connections:**
```promql
active_connections
```

---

## 2. Full Prometheus + Grafana + FastAPI Stack {#full-stack}

### Docker Compose Setup

```yaml
# docker-compose.monitoring.yml
version: "3.9"

services:
  fastapi:
    build: .
    ports:
      - "8000:8000"
    environment:
      - LOG_LEVEL=INFO
    networks:
      - monitoring

  prometheus:
    image: prom/prometheus:v2.48.0
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - ./alerts.yml:/etc/prometheus/alerts.yml:ro
      - prometheus_data:/prometheus
    command:
      - "--config.file=/etc/prometheus/prometheus.yml"
      - "--storage.tsdb.path=/prometheus"
      - "--web.enable-lifecycle"  # allows hot-reload via POST /-/reload
      - "--storage.tsdb.retention.time=15d"
    networks:
      - monitoring

  grafana:
    image: grafana/grafana:10.2.0
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin123  # Change in production!
      - GF_USERS_ALLOW_SIGN_UP=false
      - GF_DASHBOARDS_DEFAULT_HOME_DASHBOARD_PATH=/etc/grafana/provisioning/dashboards/api.json
    volumes:
      - grafana_data:/var/lib/grafana
      - ./grafana/provisioning:/etc/grafana/provisioning:ro
    depends_on:
      - prometheus
    networks:
      - monitoring

volumes:
  prometheus_data:
  grafana_data:

networks:
  monitoring:
    driver: bridge
```

### Prometheus Configuration

```yaml
# prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s
  external_labels:
    environment: "production"
    region: "us-east-1"

# Load alert rules
rule_files:
  - "alerts.yml"

# Alert manager (optional — for routing alerts)
alerting:
  alertmanagers:
    - static_configs:
        - targets: ["alertmanager:9093"]

scrape_configs:
  - job_name: "fastapi-app"
    static_configs:
      - targets: ["fastapi:8000"]
    metrics_path: "/metrics"
    scrape_interval: 15s

  # Also scrape Prometheus itself
  - job_name: "prometheus"
    static_configs:
      - targets: ["localhost:9090"]
```

### Starting the Stack

```bash
# Start all services
docker-compose -f docker-compose.yml -f docker-compose.monitoring.yml up -d

# Watch logs
docker-compose logs -f fastapi prometheus grafana

# Check Prometheus targets
open http://localhost:9090/targets

# Open Grafana
open http://localhost:3000
# Login: admin / admin123
```

---

## 3. Alerting in Grafana {#alerting}

### Prometheus Alert Rules

Define rules in `alerts.yml`:

```yaml
# alerts.yml
groups:
  - name: api_alerts
    interval: 30s
    rules:

      # High error rate
      - alert: HighErrorRate
        expr: |
          (
            sum(rate(http_requests_total{status=~"5.."}[5m]))
            /
            sum(rate(http_requests_total[5m]))
          ) * 100 > 1
        for: 2m
        labels:
          severity: critical
          team: backend
        annotations:
          summary: "High HTTP error rate"
          description: "Error rate is {{ $value | printf \"%.2f\" }}% (threshold: 1%)"
          runbook: "https://wiki.company.com/runbooks/high-error-rate"

      # High latency
      - alert: HighP99Latency
        expr: |
          histogram_quantile(0.99,
            sum by (le) (rate(http_request_duration_seconds_bucket[5m]))
          ) > 1.0
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "P99 latency exceeds 1 second"
          description: "P99 latency is {{ $value | printf \"%.3f\" }}s"

      # Service down (no metrics received)
      - alert: ServiceDown
        expr: up{job="fastapi-app"} == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "FastAPI service is down"
          description: "No metrics received from fastapi-app for 1 minute"

      # High memory usage
      - alert: HighMemoryUsage
        expr: |
          (process_resident_memory_bytes / 1024 / 1024) > 512
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Process using more than 512MB"
          description: "Memory: {{ $value | printf \"%.0f\" }}MB"
```

### Alert States

Prometheus alerts cycle through states:
1. **Inactive** — condition not met
2. **Pending** — condition met but `for` duration not elapsed yet
3. **Firing** — condition met for the full `for` duration → alert sent

The `for` duration prevents flapping (brief spikes don't trigger alerts).

### Routing Alerts (Alertmanager)

```yaml
# alertmanager.yml
global:
  resolve_timeout: 5m
  slack_api_url: "https://hooks.slack.com/services/YOUR/WEBHOOK/URL"

route:
  group_by: ["alertname", "team"]
  group_wait: 30s          # Wait 30s before sending first alert
  group_interval: 5m       # Wait 5m before sending new alerts for same group
  repeat_interval: 4h      # Re-send alert every 4h if still firing
  receiver: "slack-critical"

  routes:
    # Critical alerts → PagerDuty
    - match:
        severity: critical
      receiver: "pagerduty"

    # Warning alerts → Slack
    - match:
        severity: warning
      receiver: "slack-warnings"

receivers:
  - name: "pagerduty"
    pagerduty_configs:
      - routing_key: "YOUR_PAGERDUTY_INTEGRATION_KEY"

  - name: "slack-critical"
    slack_configs:
      - channel: "#alerts-critical"
        title: "🔴 CRITICAL: {{ .GroupLabels.alertname }}"
        text: "{{ range .Alerts }}{{ .Annotations.description }}\n{{ end }}"

  - name: "slack-warnings"
    slack_configs:
      - channel: "#alerts-warnings"
        title: "⚠️ WARNING: {{ .GroupLabels.alertname }}"
```

---

## 4. Distributed Tracing with Jaeger {#jaeger}

### Tracing Multiple Services

Jaeger lets you visualize the complete journey of a request across multiple microservices.

```
User → API Gateway (span 1)
         └── FastAPI (span 2)
                └── Auth Service (span 3)  [12ms]
                └── PostgreSQL (span 4)    [45ms] ← slow!
                └── Redis (span 5)         [2ms]
                └── Email Service (span 6) [220ms] ← very slow!
```

### Jaeger Docker Compose Setup

```yaml
# Add to docker-compose.yml
jaeger:
  image: jaegertracing/all-in-one:1.52
  ports:
    - "16686:16686"  # Jaeger UI
    - "6831:6831/udp"  # Accept Thrift spans (compact)
    - "4318:4318"      # Accept OTLP/HTTP spans
  environment:
    - COLLECTOR_OTLP_ENABLED=true
  networks:
    - monitoring
```

### FastAPI with OpenTelemetry → Jaeger

```python
import os
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.trace.sampling import TraceIdRatioBased


def configure_tracing(app: "FastAPI") -> None:
    """Configure OpenTelemetry tracing with OTLP export to Jaeger."""

    resource = Resource.create({
        "service.name": os.getenv("SERVICE_NAME", "fastapi-app"),
        "service.version": os.getenv("APP_VERSION", "1.0.0"),
        "deployment.environment": os.getenv("ENV", "development"),
    })

    # Sample 100% in dev, 10% in prod (to reduce overhead)
    sample_rate = float(os.getenv("TRACE_SAMPLE_RATE", "1.0"))
    sampler = TraceIdRatioBased(sample_rate)

    # OTLP exporter → Jaeger
    exporter = OTLPSpanExporter(
        endpoint=os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://jaeger:4318/v1/traces"),
    )

    provider = TracerProvider(resource=resource, sampler=sampler)
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)

    # Auto-instrument FastAPI
    FastAPIInstrumentor.instrument_app(app)

    # Auto-instrument SQLAlchemy (DB calls become spans)
    SQLAlchemyInstrumentor().instrument(enable_commenter=True)

    # Auto-instrument Redis
    RedisInstrumentor().instrument()
```

---

## 5. ELK Stack Overview {#elk-stack}

ELK = **Elasticsearch** + **Logstash** + **Kibana**. The traditional enterprise log aggregation stack.

### Architecture

```
FastAPI App
    │
    │ logs (stdout / file)
    ▼
[Filebeat]            ← lightweight log shipper
    │
    │ forwards logs
    ▼
[Logstash]            ← processes, transforms, enriches logs
    │
    │ stores
    ▼
[Elasticsearch]       ← indexes and stores log data
    │
    │ queries
    ▼
[Kibana]              ← visualization and search UI
```

### When to Use ELK

| Use Case | ELK | Loki |
|----------|-----|------|
| High log volume (TB/day) | ✅ Excellent | ⚠️ More challenging |
| Full-text log search | ✅ Best-in-class | ✅ Good |
| Log analytics / aggregations | ✅ Powerful | ⚠️ Limited |
| Infrastructure cost | ❌ High (memory-intensive) | ✅ Low |
| Setup complexity | ❌ Complex | ✅ Simple |
| Use with Grafana | ✅ Plugin | ✅ Native |

ELK is powerful but resource-hungry. For most startups and small teams, **Loki is a better choice**.

### Minimal ELK with Docker Compose

```yaml
elasticsearch:
  image: elasticsearch:8.11.0
  environment:
    - discovery.type=single-node
    - ES_JAVA_OPTS=-Xms512m -Xmx512m  # Limit memory for dev
    - xpack.security.enabled=false
  volumes:
    - es_data:/usr/share/elasticsearch/data
  ports:
    - "9200:9200"

kibana:
  image: kibana:8.11.0
  ports:
    - "5601:5601"
  environment:
    - ELASTICSEARCH_HOSTS=http://elasticsearch:9200
  depends_on:
    - elasticsearch
```

---

## 6. Loki + Grafana for Log Aggregation {#loki}

Loki is Grafana's log aggregation system. Think "Prometheus but for logs." It's lightweight, cheap to run, and integrates perfectly with Grafana.

### Loki vs ELK

```
Loki: indexes only LABELS (metadata), stores log text as-is
ELK:  indexes EVERY WORD in every log line

Loki:
  - Very cheap storage (no full-text index)
  - Fast label-based queries
  - Slow for full-text search (scans compressed chunks)

ELK:
  - Expensive storage (massive inverted index)
  - Fast full-text search
  - Complex to operate (Elasticsearch tuning is an art)
```

For most applications, Loki is the right choice.

### Docker Compose Setup

```yaml
loki:
  image: grafana/loki:2.9.3
  ports:
    - "3100:3100"
  command: -config.file=/etc/loki/local-config.yaml
  volumes:
    - ./loki-config.yml:/etc/loki/local-config.yaml
    - loki_data:/loki
  networks:
    - monitoring

promtail:
  image: grafana/promtail:2.9.3
  volumes:
    - /var/log:/var/log:ro              # Host logs
    - /var/lib/docker/containers:/var/lib/docker/containers:ro  # Container logs
    - ./promtail-config.yml:/etc/promtail/config.yml
  command: -config.file=/etc/promtail/config.yml
  networks:
    - monitoring
  depends_on:
    - loki
```

### Promtail Configuration

Promtail is the log shipper that reads logs and sends them to Loki:

```yaml
# promtail-config.yml
server:
  http_listen_port: 9080

positions:
  filename: /tmp/positions.yaml

clients:
  - url: http://loki:3100/loki/api/v1/push

scrape_configs:
  - job_name: docker
    docker_sd_configs:
      - host: unix:///var/run/docker.sock
        refresh_interval: 5s
    relabel_configs:
      - source_labels: ["__meta_docker_container_name"]
        target_label: container
      - source_labels: ["__meta_docker_container_label_com_docker_compose_service"]
        target_label: service
```

### Querying Logs with LogQL

LogQL is Loki's query language (similar to PromQL but for logs):

```logql
# All logs from the fastapi container
{container="fastapi"}

# ERROR logs only
{container="fastapi"} |= "ERROR"

# Filter by JSON field
{container="fastapi"} | json | level="error"

# Count errors per minute
sum by (path) (
  rate({container="fastapi"} | json | level="error" [1m])
)

# Extract latency from logs and build a histogram
{container="fastapi"} | json | duration_ms > 500

# Grep for specific request ID
{container="fastapi"} |= "req=abc-12345"
```

---

## 7. SLI, SLO, SLA {#slo}

### Why These Matter

These three acronyms define **how you measure and commit to reliability**. Every production service should have them explicitly defined.

### SLI — Service Level Indicator

An SLI is a **metric** that measures a specific aspect of service quality.

Examples:
- **Availability SLI:** `(successful_requests / total_requests) * 100`
- **Latency SLI:** `% of requests served in < 200ms`
- **Error rate SLI:** `(error_requests / total_requests) * 100`
- **Throughput SLI:** `requests per second`

```python
# PromQL SLI calculations

# Availability (% of requests that succeed)
# Good: 2xx and 3xx responses
availability_sli = """
(
  sum(rate(http_requests_total{status=~"[23].."}[30d]))
  /
  sum(rate(http_requests_total[30d]))
) * 100
"""

# Latency SLI (% of requests under 200ms)
latency_sli = """
(
  sum(rate(http_request_duration_seconds_bucket{le="0.2"}[30d]))
  /
  sum(rate(http_request_duration_seconds_count[30d]))
) * 100
"""
```

### SLO — Service Level Objective

An SLO is the **target value for an SLI** over a time window.

```
SLI: availability = (successful requests / total requests) * 100
SLO: availability >= 99.9% over any rolling 30-day window
```

```
SLI: latency = % of requests completing in < 200ms
SLO: latency >= 95% of requests in < 200ms over rolling 30 days
```

**Error Budget:**

```
SLO: 99.9% availability
Error budget = 100% - 99.9% = 0.1%
In 30 days = 30 * 24 * 60 = 43,200 minutes
Error budget = 43,200 * 0.1% = 43.2 minutes of downtime allowed per month
```

If you have 43 minutes of error budget and you burn through 40 in one incident, you're on thin ice for the rest of the month. This drives decisions: do you deploy risky changes when your error budget is nearly exhausted?

### SLA — Service Level Agreement

An SLA is the **contractual commitment** to an SLO, with financial consequences.

```
Internal SLO: 99.9% availability (you aim for this)
External SLA: 99.5% availability (you promise this to customers)

If SLA is breached: customers get service credits, refunds, legal consequences
```

Common SLA levels:

| Availability | Downtime per month | Downtime per year |
|---|---|---|
| 99% ("two nines") | 7.2 hours | 3.65 days |
| 99.5% | 3.6 hours | 1.83 days |
| 99.9% ("three nines") | 43.2 minutes | 8.76 hours |
| 99.95% | 21.6 minutes | 4.38 hours |
| 99.99% ("four nines") | 4.3 minutes | 52.6 minutes |
| 99.999% ("five nines") | 25.9 seconds | 5.26 minutes |

### Grafana SLO Dashboard Panel

```promql
# 30-day availability SLO panel
# Target: 99.9%
(
  sum_over_time(sum(rate(http_requests_total{status=~"[23].."}[5m]))[30d:5m])
  /
  sum_over_time(sum(rate(http_requests_total[5m]))[30d:5m])
) * 100
```

---

## 8. On-Call Runbooks {#runbooks}

A runbook is a **step-by-step guide** for responding to a specific alert. When an alert fires at 3 AM, the on-call engineer should not have to think — they follow the runbook.

### Anatomy of a Runbook

```markdown
# Runbook: HighErrorRate

## Alert
**Name:** HighErrorRate
**Severity:** Critical
**Description:** HTTP 5xx error rate > 1% for 2 minutes

## Impact
Users are receiving server errors. Depending on which endpoints are
affected, users may be unable to log in, place orders, or use the app.

## Diagnostic Steps

### Step 1: Assess the scope
1. Open Grafana dashboard: http://grafana.company.com/d/api-overview
2. Check: Which endpoints are erroring? (Error Rate by Endpoint panel)
3. Check: When did it start? (correlate with deployments)
4. Check: What's the error rate? 1%? 50%? 100%?

### Step 2: Check application logs
```bash
# Get the last 100 error logs
kubectl logs -n production deploy/fastapi --tail=100 | grep ERROR

# Or with Loki:
{namespace="production", app="fastapi"} | json | level="error"
```

### Step 3: Check recent deployments
```bash
# Did a deployment just happen?
kubectl rollout history deploy/fastapi -n production
```

### Step 4: Check database
- Open RDS dashboard in AWS Console
- Check: CPU, connections, slow query log
- If DB CPU > 80%: see DB-High-CPU runbook

## Remediation

### If caused by a bad deployment:
```bash
kubectl rollout undo deploy/fastapi -n production
# Wait 2 minutes, verify error rate drops
```

### If caused by DB issues:
- Page database team
- Enable circuit breaker: kubectl set env deploy/fastapi DB_CIRCUIT_BREAKER=true

### If unknown:
- Scale up replicas: kubectl scale deploy/fastapi --replicas=5
- Page backend team lead

## Escalation
- 0-15 min: On-call engineer
- 15-30 min: Engineering manager
- 30+ min: VP Engineering, CEO if customer-facing
```

---

## 9. Postmortem Culture {#postmortems}

### What is a Postmortem?

A postmortem (or "incident retrospective" at non-morbid companies) is a structured document written after a production incident. Its purpose:

1. **Document** what happened, when, and who did what
2. **Find root cause(s)** — not blame
3. **Identify action items** to prevent recurrence
4. **Share learnings** across the team

### Blameless Postmortems

The #1 rule: **No blame, no naming individuals as the cause.**

Bad: "John deployed the broken code and caused the outage."
Good: "The deployment pipeline allowed a change to reach production without adequate testing."

Why blameless? If people fear blame, they hide incidents, don't raise concerns, and mistakes go unlearned. Psychological safety → better engineering.

### Postmortem Template

```markdown
# Postmortem: Payment Service Outage
**Date:** 2024-01-15
**Duration:** 14:30 – 16:45 (2h 15m)
**Severity:** SEV-1 (complete payment failure)
**Status:** RESOLVED
**Authors:** [Names redacted for privacy]

## Impact
- 100% of payment requests failed during the window
- ~4,200 orders were not processed
- Estimated revenue impact: $42,000
- 847 customer support tickets filed

## Timeline (all times UTC)
| Time  | Event |
|-------|-------|
| 14:28 | Deploy #847 pushed to production (payment service) |
| 14:31 | HighErrorRate alert fires |
| 14:33 | On-call engineer paged |
| 14:40 | Engineer begins investigation |
| 14:55 | Root cause identified: env variable missing in deploy |
| 15:02 | Rollback initiated |
| 15:05 | Rollback complete, error rate drops to 0 |
| 16:45 | All affected orders reprocessed |

## Root Cause
The deployment pipeline did not validate that required environment
variables were present before promoting to production.

The missing variable `PAYMENT_GATEWAY_API_KEY` caused every payment
request to fail with a 500 error.

## Contributing Factors
1. No automated check for required environment variables in CI/CD
2. Staging environment had the variable set globally; production did not
3. Health check does not verify payment service connectivity
4. No runbook for payment failure scenarios

## What Went Well
- Alert fired within 3 minutes of the incident starting
- On-call engineer was paged quickly
- Rollback was fast and effective
- Communication to customers within 30 minutes

## What Went Poorly
- 25 minutes to identify root cause (should have been faster)
- No automated check would have caught this
- Customer communication was delayed

## Action Items
| Action | Owner | Due | Priority |
|--------|-------|-----|----------|
| Add env var validation to CI pipeline | DevOps | 2024-01-22 | P0 |
| Add payment service health check | Backend | 2024-01-22 | P0 |
| Create payment failure runbook | Backend | 2024-01-29 | P1 |
| Add staging/prod env parity check | DevOps | 2024-02-05 | P1 |
| Review all required env vars for each service | All | 2024-02-12 | P2 |
```

---

## 10. Exercises {#exercises}

### Exercise 1 — Full Stack Setup
Run the complete Prometheus + Grafana + FastAPI + Loki + Jaeger stack using Docker Compose. Verify:
- Prometheus scrapes your app metrics at `http://localhost:9090/targets`
- Grafana shows data at `http://localhost:3000`
- Jaeger shows traces at `http://localhost:16686`

### Exercise 2 — Build a Dashboard
In Grafana, create a dashboard with:
- Request rate (RPS) — stat panel
- Error rate (%) — stat panel with red threshold at 1%
- P99 latency — time series
- Requests by endpoint — bar chart

### Exercise 3 — Alert Rules
Add a Prometheus alert rule for high latency. Trigger it by writing a slow endpoint:
```python
@app.get("/slow")
async def slow():
    await asyncio.sleep(2.0)  # 2 second delay
    return {"ok": True}
```
Hammer it with `for i in {1..100}; do curl localhost:8000/slow; done` and watch the alert fire.

### Exercise 4 — SLO Definition
Define SLOs for your FastAPI application:
1. Write down the SLI metrics you'll track
2. Set target SLOs (availability, latency)
3. Create a Grafana panel that shows current SLI vs SLO target

### Exercise 5 — Write a Runbook
Write a runbook for the "ServiceDown" alert. Include:
- Diagnostic steps
- Common causes
- Remediation actions
- Escalation path

### Exercise 6 — Mini Postmortem
Intentionally break your app (e.g., remove a required env var, point it at a wrong DB host). Observe how long it takes to detect and fix. Then write a mini postmortem for the "incident."

---

## Summary

| Topic | Key Takeaway |
|-------|-------------|
| Grafana | Visualization platform — connect to Prometheus, Loki, Jaeger |
| Alerting | Define rules in PromQL, route via Alertmanager to Slack/PagerDuty |
| Jaeger | See the complete journey of every request across services |
| ELK | Powerful but complex log aggregation — use for high volume |
| Loki | Lightweight log aggregation — perfect for Grafana users |
| SLI | The metric you measure (e.g., % successful requests) |
| SLO | The target (e.g., 99.9% availability) |
| SLA | The contract with customers (usually lower than SLO) |
| Runbooks | Step-by-step incident response guides — write before incidents |
| Postmortems | Blameless incident retrospectives — how teams learn and improve |

---

> **Phase complete!** You now understand production observability.
> **Next phase:** [Phase 12 — Docker & Deployment](../../phase-12-docker/README.md)
