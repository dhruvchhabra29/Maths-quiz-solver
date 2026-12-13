# ThemeMath Dockerfile - Single Container for NST Cluster
# Multi-stage build: frontend, backend, runtime

# =============================================================================
# Stage 1: Frontend Build (Next.js)
# =============================================================================
FROM node:20.12-slim AS frontend-builder

WORKDIR /app/frontend

# Install build dependencies
RUN apt-get update && apt-get install -y \
    python3 \
    make \
    g++ \
    && rm -rf /var/lib/apt/lists/*

COPY frontend/package.json frontend/package-lock.json* ./
RUN npm ci --omit=dev --legacy-peer-deps 2>/dev/null || npm ci --legacy-peer-deps

COPY frontend/ ./
RUN npm run build

# =============================================================================
# Stage 2: Backend Dependencies (Python)
# =============================================================================
FROM python:3.11-slim AS backend-builder

WORKDIR /app/backend

# Install build dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    make \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt ./
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# =============================================================================
# Stage 3: Runtime Image (Python 3.11 based for compatibility)
# =============================================================================
FROM python:3.11-slim AS runtime

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install runtime dependencies
RUN apt-get update && apt-get install -y \
    postgresql \
    postgresql-contrib \
    nginx \
    supervisor \
    curl \
    wget \
    git \
    texlive-latex-base \
    texlive-latex-extra \
    texlive-fonts-recommended \
    poppler-utils \
    imagemagick \
    libpq5 \
    nodejs \
    npm \
    && rm -rf /var/lib/apt/lists/*

# Create application user (non-root)
RUN groupadd -r thememath && useradd -r -g thememath -d /app -s /bin/bash thememath

# Create application directories
WORKDIR /app
RUN mkdir -p /app/backend /app/frontend /app/posters /app/qr_codes /app/uploads /app/logs /app/config

# Copy Python backend from builder (site-packages and bin)
COPY --from=backend-builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=backend-builder /usr/local/bin /usr/local/bin

# Copy backend application code
COPY backend/ /app/backend/

# Copy frontend build (standalone output)
COPY --from=frontend-builder /app/frontend/.next/standalone /app/frontend/
COPY --from=frontend-builder /app/frontend/.next/static /app/frontend/.next/static
COPY --from=frontend-builder /app/frontend/public /app/frontend/public

# Copy deployment scripts
COPY deployment/ /app/deployment/

# Copy environment example
COPY .env.example /app/.env.example

# Set ownership
RUN chown -R thememath:thememath /app

# Note: /data/thememath is created at runtime by entrypoint.sh and mounted as persistent volume

# Expose port 8080 (public reverse proxy)
EXPOSE 8080

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8080/health/live || exit 1

# Copy supervisord and entrypoint configs
COPY deployment/container/supervisord.conf /etc/supervisor/conf.d/supervisord.conf
COPY deployment/container/entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

# Switch to non-root user
USER thememath

ENTRYPOINT ["/app/entrypoint.sh"]