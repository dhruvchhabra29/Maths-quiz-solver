#!/bin/bash
# ThemeMath Entrypoint Script for NST Cluster
# Handles startup sequence: config validation, DB init, migrations, service startup

set -euo pipefail

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[OK]${NC} $1"; }
log_warning() { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# =============================================================================
# Configuration
# =============================================================================
APP_DIR="${APP_DIR:-/app}"
DATA_DIR="${DATA_DIR:-/data/thememath}"
POSTGRES_DATA_DIR="${DATA_DIR}/postgres"
POSTGRES_VERSION="15"
POSTGRES_BIN="/usr/lib/postgresql/${POSTGRES_VERSION}/bin"
APP_PORT="${PORT:-8080}"
ENVIRONMENT="${ENVIRONMENT:-production}"
DEBUG="${DEBUG:-false}"
SECRET_KEY="${SECRET_KEY:-}"
CSRF_SECRET_KEY="${CSRF_SECRET_KEY:-}"
PUBLIC_BASE_URL="${PUBLIC_BASE_URL:-http://localhost:8080}"
DATABASE_URL="${DATABASE_URL:-}"
DB_PASSWORD="${DB_PASSWORD:-}"
DB_NAME="${DB_NAME:-thememath}"
DB_USER="${DB_USER:-thememath}"
DB_HOST="${DB_HOST:-127.0.0.1}"
DB_PORT="${DB_PORT:-5432}"
ADMIN_EMAIL="${ADMIN_EMAIL:-admin@university.edu.in}"
ADMIN_PASSWORD="${ADMIN_PASSWORD:-}"
OPENROUTER_API_KEY="${OPENROUTER_API_KEY:-}"
ANTHROPIC_API_KEY="${ANTHROPIC_API_KEY:-}"
SMTP_HOST="${SMTP_HOST:-}"
SMTP_PORT="${SMTP_PORT:-587}"
SMTP_USERNAME="${SMTP_USERNAME:-}"
SMTP_PASSWORD="${SMTP_PASSWORD:-}"
EMAIL_FROM="${EMAIL_FROM:-noreply@university.edu.in}"
ALLOWED_EMAIL_DOMAINS="${ALLOWED_EMAIL_DOMAINS:-university.edu.in}"

# =============================================================================
# Step 1: Validate Configuration
# =============================================================================
log_info "Step 1: Validating configuration..."

# Check required secrets
if [[ -z "$SECRET_KEY" ]]; then
    log_warning "SECRET_KEY not set, generating random key..."
    export SECRET_KEY=$(openssl rand -base64 48)
fi

if [[ -z "$CSRF_SECRET_KEY" ]]; then
    log_warning "CSRF_SECRET_KEY not set, generating random key..."
    export CSRF_SECRET_KEY=$(openssl rand -base64 48)
fi

# Validate PUBLIC_BASE_URL
if [[ "$PUBLIC_BASE_URL" =~ ^http://localhost|^http://127\.0 ]]; then
    log_warning "PUBLIC_BASE_URL points to localhost. QR codes and email links will not work externally."
    log_warning "Set PUBLIC_BASE_URL to your cluster-assigned hostname after startup."
fi

log_success "Configuration validated"

# =============================================================================
# Step 2: Check Persistent Storage
# =============================================================================
log_info "Step 2: Checking persistent storage at ${DATA_DIR}..."

if [[ ! -d "$DATA_DIR" ]]; then
    log_info "Creating data directory: ${DATA_DIR}"
    mkdir -p "$DATA_DIR"
fi

# Check write access
if [[ ! -w "$DATA_DIR" ]]; then
    log_error "Data directory ${DATA_DIR} is not writable"
    exit 1
fi

# Check available disk space (warn if < 1GB)
AVAIL_KB=$(df "$DATA_DIR" | awk 'NR==2 {print $4}')
if [[ -n "$AVAIL_KB" && "$AVAIL_KB" -lt 1048576 ]]; then
    log_warning "Low disk space: ${AVAIL_KB} KB available in ${DATA_DIR}"
fi

log_success "Persistent storage available at ${DATA_DIR}"

# =============================================================================
# Step 3: Initialize Required Directories
# =============================================================================
log_info "Step 3: Initializing directories..."

mkdir -p "${DATA_DIR}/postgres"
mkdir -p "${DATA_DIR}/assets"
mkdir -p "${DATA_DIR}/posters"
mkdir -p "${DATA_DIR}/qr_codes"
mkdir -p "${DATA_DIR}/uploads"
mkdir -p "${DATA_DIR}/exports"
mkdir -p "${DATA_DIR}/backups"
mkdir -p "${DATA_DIR}/config"
mkdir -p "${APP_DIR}/logs"

# Symlink data dirs to app dirs
ln -sfn "${DATA_DIR}/posters" "${APP_DIR}/posters" 2>/dev/null || true
ln -sfn "${DATA_DIR}/qr_codes" "${APP_DIR}/qr_codes" 2>/dev/null || true
ln -sfn "${DATA_DIR}/uploads" "${APP_DIR}/uploads" 2>/dev/null || true
ln -sfn "${DATA_DIR}/logs" "${APP_DIR}/logs" 2>/dev/null || true

log_success "Directories initialized"

# =============================================================================
# Step 4: Database Setup
# =============================================================================
if [[ -z "$DATABASE_URL" ]]; then
    # Standalone mode - embedded PostgreSQL
    log_info "Step 4: Standalone mode - initializing embedded PostgreSQL..."

    # Initialize PostgreSQL data directory if not exists
    if [[ ! -f "${POSTGRES_DATA_DIR}/PG_VERSION" ]]; then
        log_info "Initializing PostgreSQL data directory..."
        "${POSTGRES_BIN}/initdb" -D "${POSTGRES_DATA_DIR}" --auth=scram-sha-256 --encoding=UTF8 --locale=C 2>&1 | tail -5
    fi

    # Set database password if not set
    if [[ -z "$DB_PASSWORD" ]]; then
        export DB_PASSWORD=$(openssl rand -base64 32)
    fi

    # NOTE: PostgreSQL is started by supervisord (see supervisord.conf)
    # We only initialize the data directory and create user/database here.
    # Start PostgreSQL temporarily for user/db creation
    log_info "Starting PostgreSQL temporarily for user/database creation..."
    "${POSTGRES_BIN}/pg_ctl" -D "${POSTGRES_DATA_DIR}" -l "${APP_DIR}/logs/postgresql.log" -o "-c listen_addresses=127.0.0.1 -c port=5432" start 2>&1

    # Wait for PostgreSQL to be ready
    log_info "Waiting for PostgreSQL to be ready..."
    for i in $(seq 1 30); do
        if "${POSTGRES_BIN}/pg_isready" -h 127.0.0.1 -p 5432 -U postgres 2>/dev/null; then
            log_success "PostgreSQL is ready"
            break
        fi
        if [[ $i -eq 30 ]]; then
            log_error "PostgreSQL failed to start"
            exit 1
        fi
        sleep 1
    done

    # Create database and user if not exist
    psql -h 127.0.0.1 -p 5432 -U postgres -tAc "SELECT 1 FROM pg_roles WHERE rolname='${DB_USER}'" | grep -q 1 || \
        psql -h 127.0.0.1 -p 5432 -U postgres -c "CREATE USER ${DB_USER} WITH PASSWORD '${DB_PASSWORD}';" 2>/dev/null || true

    psql -h 127.0.0.1 -p 5432 -U postgres -tAc "SELECT 1 FROM pg_database WHERE datname='${DB_NAME}'" | grep -q 1 || \
        psql -h 127.0.0.1 -p 5432 -U postgres -c "CREATE DATABASE ${DB_NAME} OWNER ${DB_USER};" 2>/dev/null || true

    # Stop temporary PostgreSQL (supervisord will manage it)
    "${POSTGRES_BIN}/pg_ctl" -D "${POSTGRES_DATA_DIR}" -m fast stop 2>&1 || true

    # Set DATABASE_URL for the application
    export DATABASE_URL="postgresql://${DB_USER}:${DB_PASSWORD}@127.0.0.1:5432/${DB_NAME}"

    log_success "Embedded PostgreSQL initialized"
else
    # External database mode
    log_info "Step 4: External database mode - connecting to ${DB_HOST}:${DB_PORT}..."

    # Wait for external database
    for i in $(seq 1 30); do
        if pg_isready -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" 2>/dev/null; then
            log_success "External database is ready"
            break
        fi
        if [[ $i -eq 30 ]]; then
            log_error "External database not reachable"
            exit 1
        fi
        sleep 1
    done

    log_success "External database configured"
fi

# =============================================================================
# Step 5: Apply Database Migrations
# =============================================================================
log_info "Step 5: Applying database migrations..."

cd "${APP_DIR}/backend"
if [[ -f "alembic.ini" ]]; then
    # Run migrations using system Python (packages installed globally)
    alembic upgrade head 2>&1 | tail -10
    log_success "Database migrations applied"
else
    log_warning "No alembic.ini found, skipping migrations"
fi

# =============================================================================
# Step 6: Create Initial Administrator
# =============================================================================
log_info "Step 6: Creating initial administrator..."

if [[ -n "$ADMIN_EMAIL" && -n "$ADMIN_PASSWORD" ]]; then
    python3 -c "
import asyncio
from app.core.database import async_session_maker
from app.models import User, UserRole
from app.core.security import hash_password
from sqlalchemy import select

async def create_admin():
    async with async_session_maker() as session:
        result = await session.execute(select(User).where(User.email == '${ADMIN_EMAIL}'))
        existing = result.scalar_one_or_none()
        if not existing:
            admin = User(
                email='${ADMIN_EMAIL}',
                hashed_password=hash_password('${ADMIN_PASSWORD}'),
                full_name='Administrator',
                role=UserRole.SUPER_ADMIN,
                is_active=True,
                is_verified=True,
            )
            session.add(admin)
            await session.commit()
            print('Administrator created: ${ADMIN_EMAIL}')
        else:
            print('Administrator already exists: ${ADMIN_EMAIL}')

asyncio.run(create_admin())
" 2>&1 || log_warning "Could not create administrator (database may not be ready)"
elif [[ -z "$ADMIN_PASSWORD" ]]; then
    log_warning "ADMIN_PASSWORD not set. Create admin user manually after first login."
fi

# =============================================================================
# Step 7: Start Services via Supervisor
# =============================================================================
log_info "Step 7: Starting services via supervisor..."

# Export environment variables for supervisord (uses %(ENV_VAR)s syntax)
export SECRET_KEY="${SECRET_KEY}"
export CSRF_SECRET_KEY="${CSRF_SECRET_KEY}"
export ENVIRONMENT="${ENVIRONMENT}"
export DEBUG="${DEBUG}"
export DATABASE_URL="${DATABASE_URL}"
export DB_HOST="${DB_HOST}"
export DB_PORT="${DB_PORT}"
export DB_NAME="${DB_NAME}"
export DB_USER="${DB_USER}"
export DB_PASSWORD="${DB_PASSWORD}"
export PUBLIC_BASE_URL="${PUBLIC_BASE_URL}"
export OPENROUTER_API_KEY="${OPENROUTER_API_KEY}"
export ANTHROPIC_API_KEY="${ANTHROPIC_API_KEY}"
export SMTP_HOST="${SMTP_HOST}"
export SMTP_PORT="${SMTP_PORT}"
export SMTP_USERNAME="${SMTP_USERNAME}"
export SMTP_PASSWORD="${SMTP_PASSWORD}"
export EMAIL_FROM="${EMAIL_FROM}"
export ALLOWED_EMAIL_DOMAINS="${ALLOWED_EMAIL_DOMAINS}"

# Also write environment file for reference/debugging
cat > "${APP_DIR}/config/supervisor.env" <<EOF
SECRET_KEY=${SECRET_KEY}
CSRF_SECRET_KEY=${CSRF_SECRET_KEY}
ENVIRONMENT=${ENVIRONMENT}
DEBUG=${DEBUG}
DATABASE_URL=${DATABASE_URL}
DB_HOST=${DB_HOST}
DB_PORT=${DB_PORT}
DB_NAME=${DB_NAME}
DB_USER=${DB_USER}
DB_PASSWORD=${DB_PASSWORD}
PUBLIC_BASE_URL=${PUBLIC_BASE_URL}
OPENROUTER_API_KEY=${OPENROUTER_API_KEY}
ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
SMTP_HOST=${SMTP_HOST}
SMTP_PORT=${SMTP_PORT}
SMTP_USERNAME=${SMTP_USERNAME}
SMTP_PASSWORD=${SMTP_PASSWORD}
EMAIL_FROM=${EMAIL_FROM}
ALLOWED_EMAIL_DOMAINS=${ALLOWED_EMAIL_DOMAINS}
PYTHONPATH=/app/backend
PATH=/usr/local/bin:/usr/bin:/bin
EOF

# Start supervisord
exec /usr/bin/supervisord -c /etc/supervisor/conf.d/supervisord.conf