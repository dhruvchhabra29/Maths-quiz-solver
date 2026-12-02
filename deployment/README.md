# ThemeMath Deployment Guide

This guide covers deploying ThemeMath on a university-provided Linux server without Docker.

## Prerequisites

### Server Requirements
- **OS**: Ubuntu 22.04+/Debian 12+ or RHEL 9+/Rocky 9+/AlmaLinux 9+
- **CPU**: 2+ cores recommended
- **RAM**: 4GB minimum, 8GB recommended
- **Storage**: 20GB+ free space
- **Network**: Outbound HTTPS (for OpenRouter/Anthropic APIs), SMTP access
- **User**: Root/sudo access for initial setup

### Required Software
- Python 3.11+
- Node.js 20+
- PostgreSQL 15+
- Nginx
- TeX Live (for PDF generation)
- poppler-utils (for PDF→PNG)
- ImageMagick (fallback PDF→PNG)

## Quick Installation

```bash
# Clone the repository
git clone https://github.com/dhruvchhabra29/Maths-quiz-solver.git
cd Maths-quiz-solver

# Run installation script (as root)
sudo ./deployment/install.sh
```

The installation script will:
1. Install system dependencies
2. Create `thememath` user
3. Clone repository to `/opt/thememath`
4. Setup Python virtual environment
5. Build frontend
6. Create PostgreSQL database
7. Run migrations
8. Setup systemd services
9. Configure Nginx

## Post-Installation Configuration

### 1. Configure Environment Variables

Edit `/opt/thememath/.env` with your settings:

```bash
# Required - Database (auto-configured by install script)
DATABASE_URL=postgresql://thememath:password@localhost:5432/thememath

# Required - Application
SECRET_KEY=your-32-char-min-secret-key
ENVIRONMENT=production
DEBUG=false

# Required - AI Providers
OPENROUTER_API_KEY=your-openrouter-key
OPENROUTER_MODEL=solar-mini4:free
ANTHROPIC_API_KEY=your-anthropic-key
ANTHROPIC_MODEL=claude-3-5-sonnet-20241022

# Required - Email (SMTP)
SMTP_HOST=smtp.university.edu.in
SMTP_PORT=587
SMTP_USERNAME=noreply@university.edu.in
SMTP_PASSWORD=your-smtp-password
EMAIL_VERIFICATION_DOMAIN_ALLOWLIST=university.edu.in,college.edu.in

# Required - Institution
INSTITUTION_NAME="Your University Name"
INSTITUTION_CONTACT_EMAIL=math-dept@university.edu.in

# Security
SESSION_COOKIE_SECURE=true  # Set to true with HTTPS
CSRF_SECRET_KEY=your-csrf-secret
```

### 2. Start Services

```bash
sudo systemctl start thememath-api thememath-web
sudo systemctl status thememath-api thememath-web
```

### 3. Configure SSL (HTTPS)

```bash
# Using Let's Encrypt
sudo certbot --nginx -d your-domain.university.edu.in

# Or manually configure SSL in /etc/nginx/sites-available/thememath
```

### 4. Verify Installation

```bash
# Run health check
sudo ./deployment/healthcheck.sh

# Check API
curl https://your-domain.university.edu.in/health

# Check Web
curl https://your-domain.university.edu.in
```

## Service Management

### API Service
```bash
sudo systemctl start thememath-api
sudo systemctl stop thememath-api
sudo systemctl restart thememath-api
sudo systemctl status thememath-api
sudo journalctl -u thememath-api -f
```

### Web Service
```bash
sudo systemctl start thememath-web
sudo systemctl stop thememath-web
sudo systemctl restart thememath-web
sudo systemctl status thememath-web
sudo journalctl -u thememath-web -f
```

### Nginx
```bash
sudo systemctl reload nginx
sudo nginx -t
```

## Updates

```bash
# Run update script
sudo ./deployment/update.sh
```

The update script:
1. Pulls latest code
2. Updates Python dependencies
3. Runs database migrations
4. Rebuilds frontend
5. Restarts services
6. Performs health checks

## Backup & Restore

### Create Backup
```bash
sudo ./deployment/backup.sh
```

Backups stored in `/var/backups/thememath/` with timestamp.

### Restore from Backup
```bash
# List available backups
ls /var/backups/thememath/

# Restore specific backup
sudo ./deployment/restore.sh thememath_20241219_143000
```

## Directory Structure

```
/opt/thememath/
├── backend/           # FastAPI application
│   ├── venv/         # Python virtual environment
│   └── app/
├── frontend/         # Next.js application
│   └── .next/        # Built frontend
├── posters/          # Generated PDF/PNG posters
├── qr_codes/         # Generated QR code images
├── uploads/          # User uploads
├── logs/             # Application logs
├── .env              # Environment configuration
└── deployment/       # Deployment scripts
```

## Logs

- **API**: `sudo journalctl -u thememath-api -f`
- **Web**: `sudo journalctl -u thememath-web -f`
- **Nginx**: `/var/log/nginx/access.log` and `/var/log/nginx/error.log`
- **Application**: `/opt/thememath/logs/thememath.log`

## Troubleshooting

### API Won't Start
```bash
# Check logs
sudo journalctl -u thememath-api -n 100

# Check database connection
sudo -u thememath /opt/thememath/venv/bin/python -c "
from app.core.database import engine
import asyncio
asyncio.run(engine.connect())
print('DB OK')
"
```

### Frontend Build Fails
```bash
cd /opt/thememath/frontend
sudo -u thememath npm run build 2>&1 | tail -50
```

### Database Issues
```bash
# Check PostgreSQL
sudo systemctl status postgresql
sudo -u postgres psql -U thememath -d thememath -c "SELECT 1;"

# Reset migrations (CAREFUL - destroys data)
cd /opt/thememath/backend
sudo -u thememath /opt/thememath/venv/bin/alembic downgrade base
sudo -u thememath /opt/thememath/venv/bin/alembic upgrade head
```

### Permission Issues
```bash
sudo chown -R thememath:thememath /opt/thememath/posters /opt/thememath/qr_codes /opt/thememath/uploads /opt/thememath/logs
```

### TeX Live Not Found
```bash
# Ubuntu/Debian
sudo apt-get install texlive texlive-latex-extra texlive-fonts-recommended

# RHEL/Rocky/AlmaLinux
sudo dnf install texlive texlive-latex texlive-fonts-recommended
```

## Security Checklist

- [ ] Strong `SECRET_KEY` (32+ chars)
- [ ] Strong database password
- [ ] `SESSION_COOKIE_SECURE=true` with HTTPS
- [ ] `DEBUG=false` in production
- [ ] SSL/TLS configured
- [ ] Firewall allows only 80/443 (and SSH)
- [ ] Fail2ban configured for SSH
- [ ] Regular backups scheduled
- [ ] Monitoring/alerting configured
- [ ] API keys stored securely (not in git)

## University-Specific Considerations

1. **Network**: Verify outbound access to:
   - `api.openrouter.ai` (port 443)
   - `api.anthropic.com` (port 443)
   - Your SMTP server (port 587/465)

2. **Firewall**: Request openings if needed

3. **SMTP**: Use university mail relay, not external providers

4. **Domain**: Request subdomain (e.g., `thememath.university.edu.in`)

5. **SSL**: Use university certificate authority or Let's Encrypt

6. **User Management**: Integrate with university SSO if available (future enhancement)

## Support

For issues:
1. Check logs: `journalctl -u thememath-api -f`
2. Run health check: `./deployment/healthcheck.sh`
3. Review this guide
4. Open GitHub issue: https://github.com/dhruvchhabra29/Maths-quiz-solver/issues