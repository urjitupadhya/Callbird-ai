#============================================================================
# VOIVE AGENT - PRODUCTION DOCKER IMAGE
# Multi-stage build for minimal image size and security
#============================================================================

#------------------------------------------------------------------------------
# Stage 1: Base Python image with system dependencies
#------------------------------------------------------------------------------

FROM python:3.11-slim AS base

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    # PostgreSQL client
    libpq-dev \
    postgresql-client \
    # Build tools (needed for some Python packages)
    gcc \
    g++ \
    make \
    # Network tools
    curl \
    # Cleanup
    && rm -rf /var/lib/apt/lists/*

# Create app user (don't run as root)
RUN useradd -m -u 1000 -s /bin/bash appuser

#------------------------------------------------------------------------------
# Stage 2: Dependencies builder
#------------------------------------------------------------------------------

FROM base AS builder

# Set working directory
WORKDIR /build

# Copy requirements first (for layer caching)
COPY requirements.txt requirements-redis.txt ./

# Install Python dependencies into a virtual environment
RUN python -m venv /opt/venv && \
    /opt/venv/bin/pip install --upgrade pip setuptools wheel && \
    /opt/venv/bin/pip install -r requirements.txt && \
    /opt/venv/bin/pip install -r requirements-redis.txt && \
    # Install production server
    /opt/venv/bin/pip install gunicorn uvicorn[standard] && \
    # Install monitoring
    /opt/venv/bin/pip install prometheus-client opentelemetry-api opentelemetry-sdk

#------------------------------------------------------------------------------
# Stage 3: Runtime image (minimal)
#------------------------------------------------------------------------------

FROM base AS runtime

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv

# Set PATH to use virtual environment
ENV PATH="/opt/venv/bin:$PATH"

# Set working directory
WORKDIR /app

# Copy application code
COPY --chown=appuser:appuser . /app/

# Create necessary directories
RUN mkdir -p /app/data /app/logs && \
    chown -R appuser:appuser /app/data /app/logs

# Switch to non-root user
USER appuser

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Default command (can be overridden)
CMD ["gunicorn", "api.app:app", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--workers", "4", \
     "--bind", "0.0.0.0:8000", \
     "--timeout", "120", \
     "--access-logfile", "-", \
     "--error-logfile", "-", \
     "--log-level", "info"]

#------------------------------------------------------------------------------
# Labels (for metadata)
#------------------------------------------------------------------------------

LABEL org.opencontainers.image.title="Voive Agent" \
      org.opencontainers.image.description="Enterprise Voice AI Platform" \
      org.opencontainers.image.vendor="Voive" \
      org.opencontainers.image.version="1.0.0" \
      org.opencontainers.image.created="2024-12-27" \
      maintainer="devops@voive.ai"
