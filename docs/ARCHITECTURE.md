# ThemeMath Architecture

## Single-Container Architecture

ThemeMath runs as a single OCI-compatible container on the NST Cluster. All services are managed by supervisord.

### Service Layout

| Service | Internal Address | Public Exposure | Process User |
|---------|-----------------|-----------------|--------------|
| Nginx Reverse Proxy | 0.0.0.0:8080 | Yes (port 8080) | thememath |
| Next.js Frontend | 127.0.0.1:3000 | No (internal only) | thememath |
| FastAPI Backend | 127.0.0.1:8000 | No (internal only) | thememath |
| PostgreSQL | 127.0.0.1:5432 | No (internal only) | thememath |
| Background Worker | N/A | No (internal only) | thememath |

### Request Flow

```
Client → Nginx (8080) → /api/ → FastAPI (8000)
Client → Nginx (8080) → / → Next.js (3000)
Client → Nginx (8080) → /health/* → FastAPI (8000)
Client → Nginx (8080) → /posters/ → Static files
Client → Nginx (8080) → /qr_codes/ → Static files
```

### Data Flow

```
/data/thememath/
  postgres/     → Embedded PostgreSQL data (standalone mode)
  posters/      → Generated posters
  qr_codes/     → Generated QR codes
  uploads/      → File uploads
  exports/      → Exported reports
  backups/      → Backups
```

### Security Model

- All processes run as non-root user `thememath`
- No Docker socket access
- No Kubernetes credentials
- No privileged mode required
- Internal services bound to 127.0.0.1 only
- Public exposure only through Nginx on port 8080