# Step 6 — Deployment & Operations

> **Phase connection:** This draws from Phase 10 (Docker), Phase 11 (CI/CD), and Phase 12 (Observability). Deployment is where your code meets reality. Ship it safely.

---

## Docker Setup

### Development Dockerfile

```dockerfile
# docker/Dockerfile.dev
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN pip install poetry==1.7.0

# Copy dependency files
COPY pyproject.toml poetry.lock* ./

# Install dependencies (no virtualenv inside Docker)
RUN poetry config virtualenvs.create false \
    && poetry install --no-interaction --no-ansi

# Copy source
COPY . .

EXPOSE 8000
```

### Production Dockerfile (Multi-Stage)

```dockerfile
# docker/Dockerfile
# ─── Stage 1: Build dependencies ─────────────────────────────────────────────
FROM python:3.11-slim as builder

WORKDIR /build

RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

RUN pip install poetry==1.7.0

COPY pyproject.toml poetry.lock* ./

# Export requirements to a plain requirements.txt
# This avoids having Poetry in the final image
RUN poetry export -f requirements.txt --output requirements.txt --without-hashes

# ─── Stage 2: Final image ────────────────────────────────────────────────────
FROM python:3.11-slim as final

# Security: create a non-root user
RUN groupadd -r hrms && useradd -r -g hrms hrms

WORKDIR /app

# Install only runtime system dependencies
RUN apt-get update && apt-get install -y \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements from builder stage
COPY --from=builder /build/requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY --chown=hrms:hrms app/ ./app/
COPY --chown=hrms:hrms migrations/ ./migrations/
COPY --chown=hrms:hrms alembic.ini ./
COPY --chown=hrms:hrms docker/entrypoint.sh ./

RUN chmod +x entrypoint.sh

# Switch to non-root user
USER hrms

EXPOSE 8000

# Health check built into the image
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import httpx; httpx.get('http://localhost:8000/health').raise_for_status()"

ENTRYPOINT ["./entrypoint.sh"]
CMD ["api"]
```

### Entrypoint Script

```bash
#!/bin/bash
# docker/entrypoint.sh
set -e

echo "Starting HRMS — environment: $APP_ENV"

case "$1" in
  api)
    echo "Running database migrations..."
    alembic upgrade head
    
    echo "Starting API server..."
    exec uvicorn app.main:app \
      --host 0.0.0.0 \
      --port 8000 \
      --workers ${UVICORN_WORKERS:-4} \
      --log-config /app/docker/uvicorn-log-config.json
    ;;
  worker)
    echo "Starting Celery worker..."
    exec celery -A app.tasks.celery_app worker \
      --loglevel=info \
      --concurrency=${CELERY_CONCURRENCY:-4} \
      --max-tasks-per-child=1000
    ;;
  beat)
    echo "Starting Celery beat scheduler..."
    exec celery -A app.tasks.celery_app beat --loglevel=info
    ;;
  migrate)
    echo "Running migrations only..."
    alembic upgrade head
    ;;
  *)
    exec "$@"
    ;;
esac
```

---

## Production docker-compose

```yaml
# docker-compose.prod.yml
version: "3.9"

services:
  api:
    image: ${DOCKER_REGISTRY}/hrms-api:${IMAGE_TAG:-latest}
    restart: always
    ports:
      - "8000:8000"
    environment:
      APP_ENV: production
      UVICORN_WORKERS: 4
    env_file:
      - .env.prod
    depends_on:
      - postgres
      - redis
    deploy:
      replicas: 2
      update_config:
        parallelism: 1
        delay: 30s
        order: start-first    # Start new container before stopping old one

  worker:
    image: ${DOCKER_REGISTRY}/hrms-api:${IMAGE_TAG:-latest}
    restart: always
    command: ["worker"]
    env_file:
      - .env.prod
    depends_on:
      - redis
      - postgres
    deploy:
      replicas: 2

  postgres:
    image: postgres:15-alpine
    restart: always
    environment:
      POSTGRES_DB: ${POSTGRES_DB}
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./docker/postgres/postgresql.conf:/etc/postgresql/postgresql.conf
    command: postgres -c config_file=/etc/postgresql/postgresql.conf

  redis:
    image: redis:7-alpine
    restart: always
    command: redis-server --requirepass ${REDIS_PASSWORD} --appendonly yes
    volumes:
      - redis_data:/data

volumes:
  postgres_data:
  redis_data:
```

---

## GitHub Actions CI/CD

```yaml
# .github/workflows/ci.yml
name: CI

on:
  pull_request:
    branches: [main, develop]
  push:
    branches: [main, develop]

jobs:
  # ─── Job 1: Lint ────────────────────────────────────────────────────────────
  lint:
    name: Lint & Type Check
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python 3.11
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
          cache: 'pip'
      
      - name: Install Poetry
        run: pip install poetry==1.7.0
      
      - name: Install dependencies
        run: poetry install --no-interaction
      
      - name: Run Ruff linter
        run: poetry run ruff check app/ tests/
      
      - name: Run Ruff formatter check
        run: poetry run ruff format --check app/ tests/
      
      - name: Run mypy
        run: poetry run mypy app/

  # ─── Job 2: Test ────────────────────────────────────────────────────────────
  test:
    name: Test
    runs-on: ubuntu-latest
    needs: lint
    
    services:
      postgres:
        image: postgres:15-alpine
        env:
          POSTGRES_DB: hrms_test
          POSTGRES_USER: hrms_test
          POSTGRES_PASSWORD: hrms_test_pw
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
      
      redis:
        image: redis:7-alpine
        ports:
          - 6379:6379
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 10s
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python 3.11
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
          cache: 'pip'
      
      - name: Install Poetry
        run: pip install poetry==1.7.0
      
      - name: Install dependencies
        run: poetry install --no-interaction
      
      - name: Run tests with coverage
        run: poetry run pytest --cov-report=xml
        env:
          APP_ENV: testing
          POSTGRES_HOST: localhost
          POSTGRES_DB: hrms_test
          POSTGRES_USER: hrms_test
          POSTGRES_PASSWORD: hrms_test_pw
          REDIS_HOST: localhost
          JWT_SECRET_KEY: ci-test-secret-key-32-chars-minimum
          SECRET_KEY: ci-test-app-secret-key
      
      - name: Upload coverage to Codecov
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml
          fail_ci_if_error: false

  # ─── Job 3: Build Docker Image ───────────────────────────────────────────────
  build:
    name: Build Docker Image
    runs-on: ubuntu-latest
    needs: test
    if: github.ref == 'refs/heads/main'
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v3
      
      - name: Login to Docker Registry
        uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      
      - name: Build and push
        uses: docker/build-push-action@v5
        with:
          context: .
          file: docker/Dockerfile
          push: true
          tags: |
            ghcr.io/${{ github.repository }}:latest
            ghcr.io/${{ github.repository }}:${{ github.sha }}
          cache-from: type=gha
          cache-to: type=gha,mode=max
```

```yaml
# .github/workflows/deploy.yml
name: Deploy

on:
  workflow_run:
    workflows: ["CI"]
    types: [completed]
    branches: [main]

jobs:
  deploy:
    name: Deploy to Production
    runs-on: ubuntu-latest
    if: ${{ github.event.workflow_run.conclusion == 'success' }}
    environment: production
    
    steps:
      - name: Deploy via SSH
        uses: appleboy/ssh-action@v1.0.0
        with:
          host: ${{ secrets.PROD_HOST }}
          username: ${{ secrets.PROD_USER }}
          key: ${{ secrets.PROD_SSH_KEY }}
          script: |
            cd /opt/hrms
            
            # Pull new image
            docker pull ghcr.io/${{ github.repository }}:${{ github.sha }}
            
            # Update image tag
            export IMAGE_TAG=${{ github.sha }}
            
            # Rolling deploy: update API containers one at a time
            docker-compose -f docker-compose.prod.yml up -d \
              --no-deps \
              --scale api=2 \
              api
            
            echo "Deployment complete: ${{ github.sha }}"
```

---

## Zero-Downtime Database Migrations

The most dangerous part of production deployments. Follow this checklist:

### The Golden Rule
**Never run a migration that breaks the running application code.**

This means migrations and code are deployed in separate steps:

```
Step 1: Deploy migration (database change only, no code change)
Step 2: Verify migration ran successfully
Step 3: Deploy new code (that uses the new schema)
Step 4: Optional: deploy cleanup migration (remove old columns)
```

### Safe Migration Patterns

**Adding a new column (SAFE):**
```sql
-- Step 1 migration: add column with default or nullable
ALTER TABLE users ADD COLUMN department_code VARCHAR(20);
-- Step 3: deploy code that reads/writes department_code
-- Step 4 migration: add NOT NULL constraint once all rows populated
ALTER TABLE users ALTER COLUMN department_code SET NOT NULL;
```

**Renaming a column (RISKY — follow this pattern):**
```sql
-- Step 1: Add new column, copy data
ALTER TABLE users ADD COLUMN full_name VARCHAR(200);
UPDATE users SET full_name = first_name || ' ' || last_name;

-- Step 3: Deploy code that writes to BOTH columns, reads from new column

-- Step 4: Remove old columns
ALTER TABLE users DROP COLUMN first_name;
ALTER TABLE users DROP COLUMN last_name;
```

**Never do:**
```sql
-- DANGEROUS: drops column while old code still reads it
ALTER TABLE users DROP COLUMN email;
```

---

## Monitoring Setup

### Prometheus Configuration

```yaml
# docker/prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: 'hrms-api'
    static_configs:
      - targets: ['api:8000']
    metrics_path: '/metrics'
  
  - job_name: 'postgres'
    static_configs:
      - targets: ['postgres-exporter:9187']
  
  - job_name: 'redis'
    static_configs:
      - targets: ['redis-exporter:9121']
```

### Key Metrics to Alert On

```yaml
# Alerting rules (Prometheus Alertmanager)
groups:
  - name: hrms_alerts
    rules:
      # API is returning too many errors
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "High error rate: {{ $value | humanizePercentage }}"
      
      # API is slow
      - alert: SlowResponseTime
        expr: histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m])) > 2
        for: 5m
        annotations:
          summary: "95th percentile response time > 2s"
      
      # Database connections saturated
      - alert: DatabaseConnectionPoolSaturated
        expr: db_pool_checked_out / db_pool_size > 0.9
        for: 1m
        annotations:
          summary: "90% of DB connections in use"
      
      # Celery queue backed up
      - alert: CeleryQueueBacklog
        expr: celery_queue_length > 1000
        for: 5m
        annotations:
          summary: "Celery queue has {{ $value }} pending tasks"
```

---

## Production Deployment Checklist

Before every production deployment:

### Pre-Deployment
- [ ] All tests pass in CI (`make test`)
- [ ] No critical security issues in `ruff check`
- [ ] Migration script reviewed (no destructive changes)
- [ ] `.env.prod` updated with any new required variables
- [ ] Docker image built and pushed to registry
- [ ] Staging deployment tested and verified
- [ ] Rollback plan documented

### Deployment
- [ ] Run migration: `docker exec hrms_api alembic upgrade head`
- [ ] Verify migration: `docker exec hrms_api alembic current`
- [ ] Deploy new image (rolling)
- [ ] Watch health endpoint: `watch curl -s http://prod/health/ready`
- [ ] Check error rate in Grafana (should stay < 1%)
- [ ] Verify key business flows (login, leave request)

### Post-Deployment
- [ ] Monitor error logs for 15 minutes
- [ ] Check Celery worker queue is clearing
- [ ] Verify no database connection spikes
- [ ] Update deployment log (version, time, who deployed)

---

## Environment Variable Management

**Never** commit secrets to git. Use these approaches:

**Local development:** `.env` file (gitignored)

**CI/CD:** GitHub Actions Secrets (`Settings > Secrets and variables`)

**Production:** Use a secrets manager:
- Azure Key Vault (if on Azure)
- AWS Secrets Manager (if on AWS)
- HashiCorp Vault (self-hosted)

**Inject at runtime:**
```bash
# Pull secrets from Azure Key Vault at container startup
export POSTGRES_PASSWORD=$(az keyvault secret show \
  --name hrms-db-password \
  --vault-name hrms-keyvault \
  --query value -o tsv)
```

---

## Log Aggregation

In production, all application logs go to stdout (Docker captures them). Use a log shipper to aggregate:

```yaml
# Loki (log aggregation) + Promtail (log shipper) stack addition to docker-compose
loki:
  image: grafana/loki:2.9.0
  ports:
    - "3100:3100"

promtail:
  image: grafana/promtail:2.9.0
  volumes:
    - /var/lib/docker/containers:/var/lib/docker/containers:ro
    - ./docker/promtail-config.yml:/etc/promtail/config.yml
  command: -config.file=/etc/promtail/config.yml
```

Then in Grafana, add Loki as a data source and query logs alongside metrics.
