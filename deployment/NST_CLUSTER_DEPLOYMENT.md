# ThemeMath NST Cluster Deployment

## Overview

ThemeMath is deployed as a single self-contained OCI-compatible container image on the NST Cluster (https://cluster.airis.org.in). The NST Cluster provides a simplified Kubernetes-backed application hosting interface — you only need to paste a container image URL, enter environment variables, attach persistent storage, and click Start.

## Container Image

- **Registry:** ghcr.io/dhruvchhabra29/thememath
- **Tags:** `latest`, commit SHA, semantic version
- **Architecture:** linux/amd64, linux/arm64
- **Size:** ~1.2 GB (optimized multi-stage build)

## Architecture

The single container runs all services internally:

```
┌─────────────────────────────────────────────┐
│              Port 8080 (Public)              │
│         Nginx Reverse Proxy                  │
├─────────────────────────────────────────────┤
│  /          → Next.js (127.0.0.1:3000)      │
│  /api/      → FastAPI (127.0.0.1:8000)      │
│  /health/*  → FastAPI health checks          │
│  /posters/  → Static file serving            │
│  /qr_codes/ → Static file serving            │
├─────────────────────────────────────────────┤
│  Background Worker                          │
│  Embedded PostgreSQL (127.0.0.1:5432)       │
│  Supervisord (process manager)              │
└─────────────────────────────────────────────┘
                    │
        /data/thememath/ (Persistent Storage)
```

## NST Cluster Form Configuration

| Field | Value | Notes |
|-------|-------|-------|
| Application type | An app that keeps running | |
| Name | thememath | |
| Container image | ghcr.io/dhruvchhabra29/thememath:latest | |
| CPU cores | 2 | Provisional target |
| Memory (MiB) | 4096 | Provisional target |
| Application listening port | 8080 | |
| GPU allocation | 0 | Not required |
| Start command | (empty) | Default entrypoint used |
| Attach saved folder at /data | Enabled | Required |

## Required Environment Variables

Enter as NAME=value in the cluster settings form:

| Variable | Required | Example |
|----------|----------|---------|
| SECRET_KEY | Yes | 64+ char random string |
| CSRF_SECRET_KEY | Yes | 32+ char random string |
| PUBLIC_BASE_URL | Yes | https://your-cluster-hostname |
| ADMIN_EMAIL | Yes | admin@university.edu.in |
| ADMIN_PASSWORD | Yes | Strong password |
| OPENROUTER_API_KEY | Recommended | sk-or-... |
| ANTHROPIC_API_KEY | Optional | sk-ant-... |
| SMTP_HOST | Recommended | smtp.university.edu.in |
| SMTP_PORT | Recommended | 587 |
| SMTP_USERNAME | Recommended | noreply@university.edu.in |
| SMTP_PASSWORD | Recommended | your-password |
| EMAIL_FROM | Recommended | noreply@university.edu.in |
| ALLOWED_EMAIL_DOMAINS | Recommended | university.edu.in |
| DATABASE_URL | Optional | External PostgreSQL (standalone if empty) |

## First-Time Startup

1. Open NST Cluster dashboard → Create new application
2. Fill in the form as shown above
3. Attach persistent storage at /data
4. Click Start
5. Wait for health checks (~40-60 seconds)
6. Access at your cluster-assigned URL
7. Log in as administrator at `/admin/login`
8. Set PUBLIC_BASE_URL to your cluster hostname
9. Generate QR codes for campaigns

## Health Checks

- **GET /health/live** — Liveness probe
- **GET /health/ready** — Readiness probe (database connectivity)

## Persistent Storage Structure

```
/data/thememath/
  postgres/     # Embedded PostgreSQL data
  posters/      # Generated PDF/PNG posters
  qr_codes/     # Generated QR codes
  uploads/      # File uploads
  exports/      # Exported reports
  backups/      # Database backups
  config/       # Application config
```

Data persists across container restarts, replacements, and image upgrades.

## Security Features

- Non-root user (`thememath`)
- JWT secrets validated (64+ chars, no defaults)
- Secure session cookies (Secure, HttpOnly, SameSite)
- CSRF protection
- Rate limiting on auth endpoints
- Account lockout after 5 failed attempts
- LaTeX injection prevented
- SQL query logging disabled in production
- Security headers (CSP, HSTS, X-Frame-Options, etc.)

## QR Codes and Public URL

After the cluster assigns a public hostname:

1. Log in as administrator
2. Navigate to System Settings
3. Set `PUBLIC_BASE_URL` to `https://your-cluster-hostname`
4. Regenerate QR codes for all published campaigns
5. Verify email verification links work correctly

## Upgrades

To upgrade, simply change the container image tag in the NST Cluster form and restart. Persistent data under /data/thememath/ is preserved.

## Troubleshooting

| Issue | Action |
|-------|--------|
| Container won't start | Check NST Cluster logs |
| Health check fails | Wait for startup (40s+), then check /health/ready |
| QR codes point to localhost | Set PUBLIC_BASE_URL environment variable |
| OTP emails not sent | Verify SMTP configuration |
| AI generation fails | Verify OpenRouter/Anthropic API keys |
| Database errors | Check /health/ready endpoint |