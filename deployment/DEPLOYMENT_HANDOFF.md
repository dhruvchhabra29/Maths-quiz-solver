# ThemeMath NST Cluster Deployment Handoff

**Document Version**: 1.0  
**Date**: 2025-12-13  
**Status**: Ready for deployment — no container image published yet

---

## ⚠️ Critical Prerequisites

**Container image must be built and published to GHCR before deployment.**  
The GitHub Actions workflow (`.github/workflows/container-build.yml`) is configured but **has not been executed**. No image exists at `ghcr.io/dhruvchhabra29/thememath:latest` at the time of this document.

**Required actions before deployment:**
1. Push to `main` branch to trigger the build workflow, OR manually trigger workflow
2. Verify image is published and pullable from GHCR
3. Confirm image digest and tags match expected values

---

## 1. Exact NST Cluster Form Values

Navigate to: **https://cluster.airis.org.in** → Create New Application

| Field | Value | Notes |
|---|---|---|
| Application type | **An app that keeps running** | Not a batch job |
| Name | **thememath** | Lowercase, no spaces |
| Container image | **ghcr.io/dhruvchhabra29/thememath:latest** | Must match published image |
| CPU cores | **2** | Minimum; 4 recommended for AI workloads |
| Memory (MiB) | **4096** | Minimum; 8192 recommended |
| Application listening port | **8080** | Nginx reverse proxy listens here |
| GPU allocation | **0** | Not required |
| Start command | *(leave empty)* | Default entrypoint used |
| Attach saved folder at /data | **Enabled** | **Required** — persistent storage |

**Important**: The cluster assigns a public hostname (e.g., `thememath-xyz123.cluster.airis.org.in`). Record this value — you need it for `PUBLIC_BASE_URL`.

---

## 2. Environment Variable Template

Enter as `NAME=value` pairs in the NST Cluster environment variables section.

### Required (Must Set)

| Variable | Format | Example |
|---|---|---|
| `SECRET_KEY` | 64+ char random string | `openssl rand -base64 48` |
| `CSRF_SECRET_KEY` | 32+ char random string | `openssl rand -base64 32` |
| `PUBLIC_BASE_URL` | `https://<cluster-hostname>` | `https://thememath-abc123.cluster.airis.org.in` |
| `ADMIN_EMAIL` | Valid email | `admin@university.edu.in` |
| `ADMIN_PASSWORD` | Strong password (16+ chars) | `Gen3r@teStr0ngP@ss!` |

### Recommended (AI & Email)

| Variable | Format | Example |
|---|---|---|
| `OPENROUTER_API_KEY` | `sk-or-...` | Obtain from https://openrouter.ai |
| `ANTHROPIC_API_KEY` | `sk-ant-...` | Obtain from https://console.anthropic.com |
| `SMTP_HOST` | FQDN | `smtp.university.edu.in` |
| `SMTP_PORT` | Integer | `587` (TLS) or `465` (SSL) |
| `SMTP_USERNAME` | Email | `noreply@university.edu.in` |
| `SMTP_PASSWORD` | SMTP auth password | *your app-specific password* |
| `EMAIL_FROM` | Email | `noreply@university.edu.in` |
| `ALLOWED_EMAIL_DOMAINS` | Comma-separated | `university.edu.in,college.edu.in` |

### Optional

| Variable | Format | Default |
|---|---|---|
| `DATABASE_URL` | `postgresql://user:pass@host:port/db` | Empty = embedded PostgreSQL |
| `ENVIRONMENT` | `production` | `production` |
| `DEBUG` | `false` | `false` |

### Complete Copy-Paste Template

```bash
SECRET_KEY=<generate-with-openssl-rand-base64-48>
CSRF_SECRET_KEY=<generate-with-openssl-rand-base64-32>
PUBLIC_BASE_URL=https://<your-cluster-hostname>
ADMIN_EMAIL=admin@university.edu.in
ADMIN_PASSWORD=<strong-16-char-password>
OPENROUTER_API_KEY=sk-or-...
ANTHROPIC_API_KEY=sk-ant-...
SMTP_HOST=smtp.university.edu.in
SMTP_PORT=587
SMTP_USERNAME=noreply@university.edu.in
SMTP_PASSWORD=<smtp-password>
EMAIL_FROM=noreply@university.edu.in
ALLOWED_EMAIL_DOMAINS=university.edu.in,college.edu.in
ENVIRONMENT=production
DEBUG=false
```

---

## 3. Secure Secret Generation Instructions

### Method 1: OpenSSL (Recommended — Available on macOS/Linux/WSL)

```bash
# SECRET_KEY (64+ chars, base64 = 88 chars)
openssl rand -base64 48

# CSRF_SECRET_KEY (32+ chars, base64 = 44 chars)
openssl rand -base64 32

# Strong admin password (16 chars, URL-safe)
openssl rand -base64 12 | tr -d "=+/" | cut -c1-16
```

### Method 2: Python (If OpenSSL Unavailable)

```bash
# SECRET_KEY
python3 -c "import secrets; print(secrets.token_urlsafe(48))"

# CSRF_SECRET_KEY
python3 -c "import secrets; print(secrets.token_urlsafe(32))"

# Admin password
python3 -c "import secrets, string; alphabet = string.ascii_letters + string.digits + '!@#$%^&*'; print(''.join(secrets.choice(alphabet) for _ in range(16)))"
```

### Method 3: Using `pwgen` (If Installed)

```bash
# SECRET_KEY
pwgen -s 64 1

# CSRF_SECRET_KEY
pwgen -s 32 1

# Admin password
pwgen -sy 16 1
```

### Security Rules

1. **Never reuse secrets** across environments (dev/staging/prod)
2. **Never commit secrets** to git — use the cluster's env var form only
3. **Store generated secrets** in a password manager (Bitwarden, 1Password, KeePass)
4. **Rotate secrets** if ever exposed (regenerate and update cluster env vars)
5. **SECRET_KEY** must be 64+ characters — the application validates this at startup
6. **CSRF_SECRET_KEY** must be 32+ characters — validated at startup

---

## 4. Public Hostname Configuration Procedure

### Step 1: Record Cluster-Assigned Hostname

After clicking "Start" on the NST Cluster form, wait for the application to show "Running" status. The cluster displays a public URL:

```
https://thememath-<random-suffix>.cluster.airis.org.in
```

**Copy this exact hostname** (e.g., `thememath-abc123.cluster.airis.org.in`).

### Step 2: Update PUBLIC_BASE_URL

1. Go to the NST Cluster dashboard → your application → **Settings** → **Environment Variables**
2. Find `PUBLIC_BASE_URL`
3. Change value from `http://localhost:8080` to:
   ```
   https://thememath-abc123.cluster.airis.org.in
   ```
   (Use your actual assigned hostname)
4. Click **Save** → **Restart Application**

### Step 3: Verify Configuration

Wait for restart (30-60 seconds), then verify:

```bash
# Health checks
curl https://thememath-abc123.cluster.airis.org.in/health/live
curl https://thememath-abc123.cluster.airis.org.in/health/ready

# Should return JSON with "status": "ok" or "ready"
```

### Step 4: Administrator First Login

1. Open: `https://thememath-abc123.cluster.airis.org.in/admin/login`
2. Login with:
   - Email: `admin@university.edu.in` (your `ADMIN_EMAIL`)
   - Password: your `ADMIN_PASSWORD`
3. Navigate to **System Settings** (or Admin Panel → Settings)
4. Confirm `PUBLIC_BASE_URL` shows the correct `https://...` value
5. If not, update and save again

### Step 5: Regenerate QR Codes

After `PUBLIC_BASE_URL` is set correctly:

1. Go to **Campaigns** → select each published campaign
2. Click **Regenerate QR Codes** (or "Export QR")
3. Verify QR code URLs resolve to `https://thememath-abc123.cluster.airis.org.in/submit/...`
4. Test by scanning with a phone — should open the student submission page

### Step 6: Test Email Verification Flow

1. Create a test campaign
2. Publish it
3. Use a test email from an allowed domain (e.g., `student@university.edu.in`)
4. Submit — should receive OTP email
5. Verify OTP works and submission is recorded

---

## 5. Post-Deployment Verification Checklist

| Check | Command/Action | Expected |
|---|---|---|
| Container running | NST Cluster dashboard | "Running" status |
| Liveness probe | `curl /health/live` | `{"status":"ok"}` |
| Readiness probe | `curl /health/ready` | `{"status":"ready"}` |
| Frontend loads | Open in browser | ThemeMath homepage |
| Admin login | `/admin/login` | Dashboard accessible |
| PUBLIC_BASE_URL | Admin → Settings | Shows `https://...` |
| QR codes | Campaign → Export | URLs use cluster hostname |
| Email OTP | Test submission | Email received, OTP works |
| AI generation | Admin → AI Test | Returns questions |
| Persistent data | Restart container | Data survives |

---

## 6. Upgrade Procedure

To deploy a new version:

1. Push changes to `main` branch (triggers GitHub Actions build)
2. Wait for workflow to complete and publish new image tags
3. In NST Cluster dashboard → Settings → **Container image**
4. Update tag: `ghcr.io/dhruvchhabra29/thememath:latest` (or specific SHA)
5. Click **Restart Application**
6. Verify health checks pass
7. Confirm `PUBLIC_BASE_URL` still correct (persists across restarts)

**Data persistence**: `/data/thememath/` is preserved across restarts and image upgrades.

---

## 7. Troubleshooting Quick Reference

| Symptom | Likely Cause | Action |
|---|---|---|
| Container won't start | Missing required env vars | Check all required vars set |
| Health check fails | Startup not complete | Wait 60s, check `/health/ready` |
| QR codes show localhost | `PUBLIC_BASE_URL` not updated | Update env var, restart |
| OTP emails not sent | SMTP config wrong | Verify SMTP_HOST/PORT/USER/PASS |
| AI generation fails | API key invalid/missing | Verify OPENROUTER_API_KEY |
| Database errors | Migration not run | Check `/health/ready`, restart |
| Admin login fails | Wrong password | Verify ADMIN_PASSWORD env var |

---

## 8. Support Contacts

- **GitHub Issues**: https://github.com/dhruvchhabra29/Maths-quiz-solver/issues
- **NST Cluster Admin**: Contact cluster.airis.org.in administrators
- **Application Logs**: NST Cluster dashboard → Logs tab

---

## Appendix: File References

| File | Purpose |
|---|---|
| `Dockerfile` | Multi-stage container build |
| `deployment/container/entrypoint.sh` | 7-step startup sequence |
| `deployment/container/supervisord.conf` | Process manager config |
| `deployment/container/nginx.conf` | Reverse proxy config |
| `deployment/NST_CLUSTER_DEPLOYMENT.md` | Full deployment guide |
| `.env.example` | All environment variables documented |
| `.github/workflows/container-build.yml` | CI/CD pipeline |
| `docker-compose.yml` | Local development (optional) |

---

**End of Handoff Document**  
*This document reflects the implementation state as of 2025-12-13. No container image has been published to GHCR yet — the GitHub Actions workflow must be executed first.*