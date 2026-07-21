# 🔴 Advanced — CI/CD Pipeline

> **Difficulty:** Advanced | **Time:** ~6 hours | **Prerequisites:** Phase 12 Intermediate, GitHub account

---

## Table of Contents

1. [Gunicorn + Uvicorn for Production](#gunicorn)
2. [Nginx as Reverse Proxy](#nginx)
3. [GitHub Actions CI/CD Pipeline](#github-actions)
4. [Docker Registry Strategies](#registry)
5. [Docker Security Best Practices](#security)
6. [Exercises](#exercises)

---

## 1. Gunicorn + Uvicorn for Production {#gunicorn}

### Why Not Just Use Uvicorn?

In development, you run FastAPI with:

```bash
uvicorn app.main:app --reload
```

This starts **a single process** with a single worker. Under low load this is fine.

In production:
- Your server has 4+ CPU cores
- A single process uses only ONE core
- You're leaving 75%+ of your CPU unused

**Gunicorn** solves this as a production-grade process manager:
- Manages multiple worker processes
- Monitors workers and restarts them if they crash
- Handles graceful restarts and zero-downtime deploys (SIGHUP)
- Works with **Uvicorn workers** to keep async capabilities

```
Without Gunicorn:
    Client Requests → [ Uvicorn Worker ] → FastAPI (1 CPU core)

With Gunicorn (4 workers):
    Client Requests → [ Gunicorn Manager ]
                           ├── [ Uvicorn Worker 1 ] → FastAPI (CPU 1)
                           ├── [ Uvicorn Worker 2 ] → FastAPI (CPU 2)
                           ├── [ Uvicorn Worker 3 ] → FastAPI (CPU 3)
                           └── [ Uvicorn Worker 4 ] → FastAPI (CPU 4)
```

### Installation

```bash
pip install gunicorn uvicorn[standard]
```

### The Production Start Command

```bash
gunicorn app.main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --timeout 120 \
  --graceful-timeout 30 \
  --keepalive 5 \
  --access-logfile - \
  --error-logfile - \
  --log-level info
```

**Flag explanations:**

| Flag | Value | Meaning |
|------|-------|---------|
| `--workers` | `4` | Number of worker processes |
| `--worker-class` | `uvicorn.workers.UvicornWorker` | Use Uvicorn as the worker (preserves async) |
| `--bind` | `0.0.0.0:8000` | Listen on all interfaces, port 8000 |
| `--timeout` | `120` | Kill worker if it takes >120s to respond |
| `--graceful-timeout` | `30` | Wait 30s for workers to finish before force kill |
| `--keepalive` | `5` | Keep HTTP connections alive for 5 seconds |
| `--access-logfile` | `-` | Write access logs to stdout (Docker picks it up) |
| `--error-logfile` | `-` | Write error logs to stdout |

### Worker Count Formula

```
workers = (2 × CPU_CORES) + 1

For 2-core server: workers = 5
For 4-core server: workers = 9
For 8-core server: workers = 17
```

In Docker/Kubernetes, use an environment variable:

```dockerfile
# Dockerfile
ENV WEB_CONCURRENCY=4  # Override at runtime with: -e WEB_CONCURRENCY=8
CMD gunicorn app.main:app \
    --workers ${WEB_CONCURRENCY:-4} \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:8000
```

### Gunicorn Config File

For complex configs, use `gunicorn.conf.py`:

```python
# gunicorn.conf.py
import os

# Server socket
bind = "0.0.0.0:8000"

# Workers
workers = int(os.getenv("WEB_CONCURRENCY", "4"))
worker_class = "uvicorn.workers.UvicornWorker"
worker_connections = 1000

# Timeout
timeout = 120
graceful_timeout = 30
keepalive = 5

# Logging
accesslog = "-"   # stdout
errorlog = "-"    # stdout
loglevel = os.getenv("LOG_LEVEL", "info").lower()
access_log_format = (
    '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" in %(D)sµs'
)

# Process naming
proc_name = "fastapi-app"

# Security
limit_request_line = 4096
limit_request_fields = 100
limit_request_field_size = 8190
```

```bash
# Start with config file
gunicorn -c gunicorn.conf.py app.main:app
```

---

## 2. Nginx as Reverse Proxy {#nginx}

### What is a Reverse Proxy?

A reverse proxy sits in front of your application server and:
- Terminates SSL/TLS (handles HTTPS so your app doesn't have to)
- Routes requests to the right backend
- Rate limits traffic
- Caches static files
- Compresses responses
- Handles slow clients (buffering)

```
Internet
    │
    ▼
[Nginx - port 443]   ← Handles SSL, rate limiting, compression
    │
    ▼
[FastAPI - port 8000] ← Just handles business logic
```

Without Nginx, your FastAPI app would need to:
- Handle SSL certificates and renewal
- Handle very slow HTTP/1.0 clients
- Handle connection buffering
- Rate limit itself

### nginx.conf Explained

See the full config at [nginx.conf](../../code-refs/phase-12-docker/nginx.conf).

Key sections:

```nginx
# Upstream: where to send requests
upstream fastapi {
    server app:8000;  # "app" = docker service name
}

server {
    listen 80;
    server_name example.com;

    # Redirect HTTP → HTTPS
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;

    # SSL certificates
    ssl_certificate     /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;

    # Proxy to FastAPI
    location /api/ {
        proxy_pass http://fastapi;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

---

## 3. GitHub Actions CI/CD Pipeline {#github-actions}

### What is CI/CD?

**Continuous Integration (CI):** Automatically run tests and quality checks every time code is pushed.

**Continuous Deployment (CD):** Automatically deploy code to production after it passes CI.

```
Developer pushes to main
        │
        ▼
GitHub Actions triggers:
  1. Checkout code
  2. Install dependencies
  3. Run linting (ruff)
  4. Run type checking (mypy)
  5. Run tests (pytest)
  6. Build Docker image
  7. Push to registry
  8. Deploy to production
        │
        ▼
Production is updated
```

### Complete CI/CD Workflow

See the full workflow at [`.github/workflows/ci.yml`](../../code-refs/phase-12-docker/.github/workflows/ci.yml).

The pipeline has these jobs:

```
lint → type-check → test → build → deploy
         (parallel if independent)
```

### Setting Up GitHub Secrets

Your workflow uses secrets like `DOCKER_PASSWORD`, `SSH_PRIVATE_KEY`. Set these in:

`GitHub repo → Settings → Secrets and Variables → Actions → New repository secret`

```
Required secrets:
DOCKER_USERNAME    → Your Docker Hub username
DOCKER_PASSWORD    → Docker Hub access token (not your password!)
SSH_PRIVATE_KEY    → Private key for deploying to production server
SSH_HOST           → Production server IP or hostname
SSH_USER           → SSH username (e.g., ubuntu, deploy)
```

### Generating a Docker Hub Access Token

Never use your Docker Hub password in CI. Use an access token:
1. Login to hub.docker.com
2. Account Settings → Security → Access Tokens
3. Generate new token with `Read, Write, Delete` permissions
4. Store as `DOCKER_PASSWORD` secret in GitHub

---

## 4. Docker Registry Strategies {#registry}

### Image Tagging Strategy

Good tagging lets you:
- Deploy specific versions
- Roll back to previous versions
- Know exactly what code is running

```bash
# Tag with multiple labels for different use cases:
APP_VERSION="1.2.3"
GIT_SHA=$(git rev-parse --short HEAD)  # e.g., "abc1234"
BRANCH=$(git branch --show-current)

# Push three tags for the same image:
docker tag myapp:latest myusername/myapp:latest
docker tag myapp:latest myusername/myapp:v${APP_VERSION}
docker tag myapp:latest myusername/myapp:${GIT_SHA}

docker push myusername/myapp:latest
docker push myusername/myapp:v${APP_VERSION}
docker push myusername/myapp:${GIT_SHA}
```

| Tag | Example | When to use |
|-----|---------|------------|
| `latest` | `myapp:latest` | Most recent build (default) |
| Semantic version | `myapp:v1.2.3` | Stable releases |
| Git SHA | `myapp:abc1234` | Exact traceability |
| Branch | `myapp:main` | Staging deploys |
| Environment | `myapp:prod` | Environment-specific |

### Docker Hub vs GHCR

| | Docker Hub | GitHub Container Registry (GHCR) |
|--|--|--|
| URL | `docker.io/user/image` | `ghcr.io/org/image` |
| Free tier | 1 private repo, unlimited public | Unlimited (tied to GitHub storage) |
| Integration | Universal | Best with GitHub Actions |
| Rate limiting | Yes (pull limits) | Yes (GitHub limits) |

**GHCR with GitHub Actions:**

```yaml
- name: Log in to GHCR
  uses: docker/login-action@v3
  with:
    registry: ghcr.io
    username: ${{ github.actor }}
    password: ${{ secrets.GITHUB_TOKEN }}  # Built-in, no setup needed!

- name: Build and push
  uses: docker/build-push-action@v5
  with:
    push: true
    tags: ghcr.io/${{ github.repository }}:latest
```

---

## 5. Docker Security Best Practices {#security}

Security is not optional. Here are the most important Docker security practices:

### 1. Never Run as Root

```dockerfile
# ❌ Dangerous: runs as root by default
FROM python:3.11-slim
CMD ["python", "app.py"]

# ✅ Safe: create and use non-root user
FROM python:3.11-slim
RUN groupadd -g 1000 appgroup && \
    useradd -u 1000 -g appgroup -m appuser
USER appuser
CMD ["python", "app.py"]
```

Why? If your app is compromised (e.g., code execution vulnerability), the attacker has root access to the container. With a non-root user, the blast radius is limited.

### 2. Use Specific Image Tags, Not `latest`

```dockerfile
# ❌ Unpredictable: image changes silently
FROM python:latest

# ✅ Pinned: exact, reproducible builds
FROM python:3.11.7-slim-bookworm
```

### 3. Scan Images for Vulnerabilities

```bash
# Docker Scout (built into Docker Desktop)
docker scout cves myapp:latest

# Trivy (open source, very comprehensive)
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
  aquasec/trivy image myapp:latest

# Add to GitHub Actions:
- name: Scan for vulnerabilities
  uses: aquasecurity/trivy-action@master
  with:
    image-ref: myapp:${{ github.sha }}
    format: sarif
    output: trivy-results.sarif
    severity: CRITICAL,HIGH
    exit-code: 1  # Fail the build on critical/high CVEs
```

### 4. Use Read-Only Filesystem

```dockerfile
# Mark the filesystem as read-only in compose
services:
  app:
    read_only: true
    tmpfs:
      - /tmp           # Apps often need /tmp for temp files
      - /app/logs      # If logging to files
```

### 5. Drop Linux Capabilities

```yaml
# docker-compose.yml
services:
  app:
    security_opt:
      - no-new-privileges:true   # Prevent privilege escalation
    cap_drop:
      - ALL                       # Drop ALL Linux capabilities
    cap_add:
      - NET_BIND_SERVICE           # Only add back what's needed
```

### 6. Never Embed Secrets in Images

```dockerfile
# ❌ NEVER DO THIS: secret baked into image layer
ENV DATABASE_PASSWORD=mysecretpassword

# ❌ NEVER DO THIS: copies .env file into image
COPY .env .

# ✅ Pass secrets at runtime via environment
# docker run -e DATABASE_PASSWORD=... myapp
# Or use Docker secrets / Kubernetes secrets
```

Check if secrets are in your image:
```bash
# Inspect image layers for secrets
docker history --no-trunc myapp:latest | grep -i password
docker inspect myapp:latest | grep -i password
```

### 7. Set Resource Limits

```yaml
# docker-compose.yml — prevent container from consuming all resources
services:
  app:
    deploy:
      resources:
        limits:
          cpus: "2.0"     # Max 2 CPU cores
          memory: 1G      # Max 1 GB RAM
        reservations:
          cpus: "0.5"     # Reserve 0.5 CPU cores (guaranteed)
          memory: 256M    # Reserve 256 MB RAM
```

Without limits, a memory leak or runaway process can kill the entire server.

### 8. Use .dockerignore Properly

```
# CRITICAL items to exclude:
.env                    # Never copy secrets into image
.env.*                  # All env files
*.key                   # Private keys
*.pem                   # Certificates
secrets/                # Any secrets directory
.git/                   # Git history (large + may contain secrets)
```

### 9. Image Signing (Advanced)

```bash
# Sign images with Docker Content Trust
export DOCKER_CONTENT_TRUST=1
docker push myusername/myapp:v1.0.0
# You'll be prompted to create signing keys

# Verify signature before pulling
docker pull myusername/myapp:v1.0.0
# Docker verifies the signature automatically when DOCKER_CONTENT_TRUST=1
```

### 10. Minimal Base Images

```
Image size comparison:
python:3.11                →  1.02 GB  (full Debian)
python:3.11-slim           →  131 MB   (minimal Debian)
python:3.11-alpine         →  53 MB    (Alpine Linux — but musl libc, not glibc)
python:3.11-slim-bookworm  →  131 MB   (Debian bookworm — stable choice)
```

Smaller image = smaller attack surface + faster pulls.

Use `python:3.11-slim` for most FastAPI apps. Use Alpine only if you've tested your dependencies work with musl libc (some C-extension packages don't).

### Docker Security Checklist

```
[ ] Non-root user in Dockerfile
[ ] Specific image tags pinned (not :latest)
[ ] .dockerignore excludes .env and secrets
[ ] No secrets in ENV instructions
[ ] Vulnerability scanning in CI/CD
[ ] Resource limits set in docker-compose.yml
[ ] Read-only filesystem where possible
[ ] no-new-privileges security option
[ ] All capabilities dropped, only needed ones added back
[ ] Regular base image updates (schedule monthly rebuilds)
```

---

## 6. Exercises {#exercises}

### Exercise 1 — Gunicorn Configuration
Replace your Uvicorn command with Gunicorn in your Dockerfile. Test that 4 workers start:
```bash
docker logs myapp | grep "Booting worker"
# You should see 4 "Booting worker" lines
```

### Exercise 2 — Nginx Reverse Proxy
Add Nginx to your `docker-compose.yml`. Configure it to proxy `/api/` to your FastAPI app. Test:
```bash
curl http://localhost/api/health
# Should return 200 through Nginx
```

### Exercise 3 — GitHub Actions
Set up a GitHub Actions workflow that:
1. Runs `ruff check .` on every push
2. Runs `pytest tests/` on every push
3. Fails if either step fails

Push a deliberate linting error and verify the workflow fails.

### Exercise 4 — Docker Security Audit
Run a security scan on your image:
```bash
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
  aquasec/trivy image myapp:latest
```
Fix any CRITICAL vulnerabilities found.

### Exercise 5 — Full CI/CD Pipeline
Extend your GitHub Actions workflow to:
1. Build and push the Docker image on push to `main`
2. Use GitHub Container Registry (GHCR) — no additional secrets needed
3. Tag with both `latest` and the git SHA

### Exercise 6 — Production Hardening
Audit your Docker setup against the security checklist. Implement all items that are currently missing.

---

## Summary

| Topic | Key Takeaway |
|-------|-------------|
| Gunicorn | Use `(2 × CPUs) + 1` workers with `UvicornWorker` class in production |
| Nginx | Handles SSL, rate limiting, compression — your app just does business logic |
| GitHub Actions | Automate lint → test → build → push → deploy on every push to main |
| Image tagging | Tag with `latest`, semantic version, and git SHA for full traceability |
| Security | Non-root user, no secrets in image, vulnerability scanning, resource limits |

---

> **Phase complete!** You can now build, secure, monitor, and deploy a production FastAPI application.
> **Celebrate:** You've completed Phases 11 and 12! 🎉
