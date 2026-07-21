# syntax=docker/dockerfile:1
# ==============================================================================
# Production-ready multi-stage Dockerfile for a FastAPI application.
#
# Stage 1 (builder): Install Python packages into a virtual environment.
#                    Includes build tools that are NOT needed at runtime.
# Stage 2 (final):   Minimal runtime image — copies only the venv and app code.
#                    No build tools, no build cache, no dev dependencies.
#
# Usage:
#   docker build -t myapp:latest .
#   docker build --build-arg APP_VERSION=1.2.3 -t myapp:1.2.3 .
#   docker run -p 8000:8000 -e DATABASE_URL=... myapp:latest
#
# Image sizes (approximate):
#   builder stage:  ~600 MB (discarded after build)
#   final image:    ~180 MB
# ==============================================================================

# ── Global build arguments (available in all stages) ──────────────────────────
ARG PYTHON_VERSION=3.11
ARG DEBIAN_CODENAME=bookworm

# ==============================================================================
# Stage 1: builder
# Install all Python dependencies into /opt/venv.
# ==============================================================================
FROM python:${PYTHON_VERSION}-slim-${DEBIAN_CODENAME} AS builder

# Build-only system packages
# - build-essential: gcc and friends (needed to compile C extensions like psycopg2)
# - libpq-dev:       PostgreSQL development headers (for psycopg2-binary alternative)
# Clean up apt lists immediately to reduce layer size.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build

# Create a virtual environment.
# All packages are installed here; we'll copy just this directory to the final image.
RUN python -m venv /opt/venv

# Activate the venv for subsequent RUN commands in this stage.
ENV PATH="/opt/venv/bin:$PATH"

# Upgrade pip first — old pip can fail to resolve packages correctly.
RUN pip install --upgrade pip --no-cache-dir

# Copy requirements file BEFORE copying the rest of the code.
# This ensures the pip install layer is cached as long as requirements.txt
# doesn't change — even if your application code changes frequently.
COPY requirements.txt .

# Install production dependencies only.
# --no-cache-dir    → don't write the pip cache to disk (saves ~50 MB)
# --no-compile      → skip .pyc compilation here; done in final stage if needed
RUN pip install --no-cache-dir --no-compile -r requirements.txt

# ==============================================================================
# Stage 2: final
# Minimal runtime image — no build tools, no build cache.
# ==============================================================================
FROM python:${PYTHON_VERSION}-slim-${DEBIAN_CODENAME} AS final

# Build arguments available in final stage
ARG APP_VERSION=dev
ARG BUILD_DATE
ARG VCS_REF

# OCI image labels (shows up in `docker inspect` and registries)
LABEL org.opencontainers.image.title="FastAPI Application" \
      org.opencontainers.image.description="Production FastAPI backend service" \
      org.opencontainers.image.version="${APP_VERSION}" \
      org.opencontainers.image.created="${BUILD_DATE}" \
      org.opencontainers.image.revision="${VCS_REF}" \
      org.opencontainers.image.source="https://github.com/myorg/myapp" \
      maintainer="backend-team@company.com"

# Runtime-only system packages.
# - libpq5: PostgreSQL client library (runtime, NOT the dev headers)
# - curl:   Used by the HEALTHCHECK instruction below
# Note: NO build-essential, NO libpq-dev — those are only needed at compile time.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libpq5 \
        curl \
    && rm -rf /var/lib/apt/lists/* \
    # Verify the packages installed correctly
    && python -c "import sys; assert sys.version_info >= (3, 11), 'Python 3.11+ required'"

# ── Security: create a non-root user ─────────────────────────────────────────
# Running as root inside a container is a security risk.
# If the app is compromised (e.g., RCE), the attacker gets root.
# With a non-root user, the blast radius is limited.
RUN groupadd --gid 1000 appgroup \
    && useradd \
        --uid 1000 \
        --gid appgroup \
        --shell /bin/bash \
        --create-home \
        --no-log-init \
        appuser

# Set the working directory.
# All subsequent COPY, CMD, and ENTRYPOINT paths are relative to this.
WORKDIR /app

# Copy the virtual environment from the builder stage.
# This is the key to multi-stage: we get all the Python packages
# without any of the build tools that installed them.
COPY --from=builder /opt/venv /opt/venv

# Copy application source code.
# --chown ensures files are owned by appuser, not root.
COPY --chown=appuser:appgroup . .

# ── Python environment configuration ─────────────────────────────────────────
ENV PATH="/opt/venv/bin:$PATH" \
    # Don't write .pyc files to disk (we don't need them in a container)
    PYTHONDONTWRITEBYTECODE=1 \
    # Don't buffer stdout/stderr — we want logs immediately
    PYTHONUNBUFFERED=1 \
    # Make sure our app directory is in the Python path
    PYTHONPATH=/app \
    # Application metadata
    APP_VERSION=${APP_VERSION}

# ── Application configuration (override with docker run -e KEY=VALUE) ────────
ENV HOST=0.0.0.0 \
    PORT=8000 \
    LOG_LEVEL=info \
    WEB_CONCURRENCY=4

# Expose the application port.
# This is documentation — it doesn't actually publish the port.
# Use -p 8000:8000 in docker run or ports: in docker-compose.yml.
EXPOSE 8000

# ── Health check ──────────────────────────────────────────────────────────────
# Docker will call this command every 30 seconds.
# If it fails 3 times in a row → container is marked "unhealthy".
# Docker Compose depends_on: condition: service_healthy uses this.
#
# --interval:     Time between checks (30s)
# --timeout:      How long to wait for response (10s)
# --start-period: Grace period at startup before checks count as failures (15s)
# --retries:      Failures before marking unhealthy (3)
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:${PORT}/health/live \
        -H "User-Agent: Docker-Healthcheck" \
        || exit 1

# ── Switch to non-root user ───────────────────────────────────────────────────
# Do this AFTER COPY so files can be installed first (some installers need root)
USER appuser

# ── Default start command ─────────────────────────────────────────────────────
# Production: gunicorn with uvicorn workers
# - ${WEB_CONCURRENCY:-4}: use env var or default to 4 workers
# - UvicornWorker: preserves FastAPI's async capabilities
# - bind: listen on all interfaces
# - timeout: kill worker after 120s (prevents hung workers)
# - access-logfile -: send access logs to stdout (picked up by Docker)
#
# Override in docker-compose.yml for development:
#   command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
CMD ["sh", "-c", \
     "gunicorn app.main:app \
      --workers ${WEB_CONCURRENCY:-4} \
      --worker-class uvicorn.workers.UvicornWorker \
      --bind ${HOST}:${PORT} \
      --timeout 120 \
      --graceful-timeout 30 \
      --keepalive 5 \
      --access-logfile - \
      --error-logfile - \
      --log-level ${LOG_LEVEL}"]
