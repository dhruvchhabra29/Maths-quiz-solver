# ThemeMath PRD V3 — NST Cluster Single-Container Deployment

## 1. Mission

Deploy ThemeMath as a single self-contained container image on the NST Cluster, replacing the previous multi-container Kubernetes architecture.

## 2. Hosting Environment

**NST Cluster:** https://cluster.airis.org.in

The platform provides a simplified interface with fields for:
- Application name
- Container image
- CPU cores
- Memory in MiB
- Application listening port
- GPU allocation
- Optional startup command
- Environment variables (NAME=value)
- Optional persistent storage at /data

No direct kubectl, Helm, Ingress, or custom Kubernetes resource access.

## 3. Single-Image Requirement

**Target image:** `ghcr.io/dhruvchhabra29/thememath:latest`

The image must include:
- Production Next.js frontend
- ScrollCraft-designed public website
- Administrator dashboard
- Student participation portal
- FastAPI backend
- Mathematics generation and validation engine
- Interactive puzzle engine
- AI provider integration (OpenRouter primary, Anthropic fallback)
- Background job worker
- PostgreSQL runtime (standalone mode)
- Poster rendering engine (LaTeX, PDF, PNG)
- QR code generator
- Internal reverse proxy
- Process supervisor
- Startup and migration scripts
- Health checks

No separate containers, no Docker Compose requirement, no Docker-in-Docker.

## 4. Internal Networking

- **Public port:** 8080 (0.0.0.0)
- **Next.js:** 127.0.0.1:3000
- **FastAPI:** 127.0.0.1:8000
- **PostgreSQL:** 127.0.0.1:5432

All traffic routed through Nginx reverse proxy on port 8080.

## 5. Automatic Startup Sequence

1. Validate configuration
2. Check persistent storage
3. Initialize directories
4. Initialize PostgreSQL (standalone mode)
5. Start PostgreSQL
6. Wait for database readiness
7. Apply migrations
8. Start FastAPI
9. Start background worker
10. Start Next.js
11. Start reverse proxy
12. Report readiness

## 6. Persistent Storage

Mounted at `/data`, application data at `/data/thememath/`.

Survives container restarts, replacements, and image upgrades.

## 7. Database Modes

- **Standalone (default):** Embedded PostgreSQL in container
- **External:** When DATABASE_URL is configured

## 8. Configuration

All configuration via environment variables. No secrets embedded in image. PUBLIC_BASE_URL required for QR codes.

## 9. Resource Targets

- CPU: 2 cores
- Memory: 4096 MiB
- GPU: 0
- Port: 8080

## 10. Health Checks

- GET /health/live
- GET /health/ready

## 11. Verification

Build image, run locally with /data volume, verify all functionality, test upgrades.