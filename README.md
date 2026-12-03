# ThemeMath — AI-Powered Themed Mathematics Puzzle & Competition Platform

[![Version](https://img.shields.io/badge/version-2.0.0-blue.svg)](https://github.com/dhruvchhabra29/Maths-quiz-solver)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://python.org)
[![Node](https://img.shields.io/badge/node-20+-green.svg)](https://nodejs.org)
[![PostgreSQL](https://img.shields.io/badge/postgresql-15+-blue.svg)](https://postgresql.org)

ThemeMath is a production-quality web application for university-organized mathematics competitions and educational activities. It enables administrators to create themed mathematics puzzles using AI, generate beautiful printable posters with QR codes, collect verified student submissions, and analyze participation and performance.

## Features

### For Administrators
- **Campaign Management**: Create, edit, duplicate, and manage mathematics competition campaigns
- **AI-Powered Question Generation**: Generate mathematically validated questions using OpenRouter (primary) with Anthropic Claude fallback
- **Theme Engine**: Support for predefined themes (Shinchan, Doraemon, Minecraft, Marvel, Space, Cricket, Harry Potter, etc.) and custom user-defined themes
- **Difficulty Control**: Interactive 1-10 difficulty slider affecting actual mathematical complexity
- **Question Review System**: Edit, approve, reject, regenerate individual questions or entire sets
- **Poster Studio**: Create professional posters (Challenge Poster mode & Full Puzzle Sheet mode) with multiple templates
- **Export Formats**: PDF, PNG, LaTeX source with high-quality vector/raster output
- **QR Code Management**: Unique campaign tokens, PNG/SVG export, embedding in posters
- **Student Submissions Dashboard**: View, filter, export submissions with analytics
- **Leaderboard**: Campaign-level rankings with privacy-conscious display
- **Analytics**: Participation trends, question-wise correctness, category/difficulty/theme performance
- **AI Configuration**: Configure providers, models, test connections, view usage/costs

### For Students
- **No Account Required**: Access via QR code scan
- **Email Verification**: Institutional email domain restriction with OTP verification
- **Mobile-First Interface**: Clean, distraction-free question interface
- **Progress Tracking**: Question navigation, autosave, time remaining
- **Submission Confirmation**: Immediate feedback on submission

## Tech Stack

### Backend
- **Framework**: FastAPI (Python 3.11+)
- **Database**: PostgreSQL 15+ with SQLAlchemy 2.0 + Alembic migrations
- **AI Providers**: OpenRouter (primary), Anthropic Claude (fallback)
- **Math Validation**: SymPy, Decimal, Fractions
- **Poster Generation**: LaTeX (pdflatex), Cairo/PyCairo for PNG
- **QR Codes**: qrcode library with PIL
- **Email**: SMTP with OTP verification
- **Auth**: Argon2id password hashing, JWT sessions

### Frontend
- **Framework**: Next.js 14+ (App Router) with React 18+ and TypeScript
- **Styling**: Tailwind CSS + shadcn/ui
- **Forms**: React Hook Form + Zod validation
- **Charts**: Recharts
- **Math Rendering**: KaTeX

### Deployment
- **Target**: University-provided Linux server (native, no Docker)
- **Process Management**: systemd (or user-level alternative)
- **Reverse Proxy**: Nginx (subject to university approval)
- **HTTPS**: University-approved certificates
- **LaTeX**: TeX Live or university-approved distribution

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 20+
- PostgreSQL 15+
- TeX Live (for PDF poster generation)
- Git

### Development Setup

1. **Clone the repository**
```bash
git clone https://github.com/dhruvchhabra29/Maths-quiz-solver.git
cd Maths-quiz-solver
```

2. **Backend Setup**
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env
# Edit .env with your configuration
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

3. **Frontend Setup**
```bash
cd frontend
npm install
cp .env.example .env.local
# Edit .env.local with your configuration
npm run dev
```

4. **Access the Application**
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## Project Structure

```
Maths-quiz-solver/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI application entry
│   │   ├── core/                   # Core configuration & security
│   │   ├── api/v1/                 # API version 1 routes
│   │   ├── models/                 # SQLAlchemy models
│   │   ├── schemas/                # Pydantic schemas
│   │   ├── repositories/           # Data access layer
│   │   ├── services/               # Business logic
│   │   │   ├── ai/                 # AI provider integrations
│   │   │   ├── puzzle_generator.py # Question generation
│   │   │   ├── math_validator.py   # Mathematical validation
│   │   │   ├── answer_evaluator.py # Answer evaluation
│   │   │   ├── poster_generator.py # Poster generation
│   │   │   ├── latex_renderer.py   # LaTeX compilation
│   │   │   ├── qr_generator.py     # QR code generation
│   │   │   └── email_service.py    # Email/OTP service
│   │   ├── templates/              # LaTeX templates
│   │   └── utils/                  # Utilities
│   ├── migrations/                 # Alembic migrations
│   ├── tests/                      # Backend tests
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── app/                    # Next.js App Router pages
│   │   │   ├── (auth)/             # Auth pages
│   │   │   ├── (admin)/            # Admin dashboard pages
│   │   │   └── submit/             # Student submission pages
│   │   ├── components/             # React components
│   │   ├── hooks/                  # Custom hooks
│   │   ├── lib/                    # Utilities & config
│   │   ├── services/               # API services
│   │   ├── types/                  # TypeScript types
│   │   └── styles/                 # Global styles
│   ├── public/                     # Static assets
│   ├── package.json
│   └── .env.example
├── deployment/
│   ├── install.sh
│   ├── update.sh
│   ├── backup.sh
│   ├── restore.sh
│   ├── healthcheck.sh
│   ├── systemd/
│   └── nginx/
├── .gitignore
├── .env.example
├── README.md
└── LICENSE
```

## Configuration

### Required Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `DATABASE_URL` | PostgreSQL connection string | Yes |
| `SECRET_KEY` | Application secret key (32+ chars) | Yes |
| `OPENROUTER_API_KEY` | OpenRouter API key | Yes |
| `ANTHROPIC_API_KEY` | Anthropic API key (fallback) | Yes |
| `SMTP_HOST` | SMTP server hostname | Yes |
| `SMTP_USERNAME` | SMTP username | Yes |
| `SMTP_PASSWORD` | SMTP password | Yes |
| `EMAIL_VERIFICATION_DOMAIN_ALLOWLIST` | Comma-separated allowed email domains | Yes |

See `.env.example` for all configuration options.

## API Documentation

Once the backend is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Key API Endpoints

| Module | Endpoints |
|--------|-----------|
| Auth | `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me` |
| Campaigns | `POST/GET /api/v1/campaigns`, `GET/PATCH/POST /api/v1/campaigns/{id}/...` |
| Questions | `POST /api/v1/campaigns/{id}/generate`, `PATCH /api/v1/questions/{id}` |
| Posters | `POST /api/v1/campaigns/{id}/posters`, `GET /api/v1/posters/{id}/export` |
| QR Codes | `GET /api/v1/campaigns/{id}/qr`, `POST /api/v1/campaigns/{id}/qr/regenerate` |
| Student | `GET /api/v1/student/campaign/{token}`, `POST /api/v1/student/request-otp` |
| Submissions | `POST /api/v1/student/submissions`, `GET /api/v1/admin/submissions` |
| Analytics | `GET /api/v1/analytics/campaign/{id}`, `GET /api/v1/analytics/overview` |
| AI Config | `GET/PATCH /api/v1/settings/ai`, `POST /api/v1/settings/ai/test` |

## Deployment

### University Server Deployment

**IMPORTANT**: This application is designed for native Linux deployment. Docker is strictly prohibited.

1. **Review Deployment Requirements**
   - Check `deployment/README.md` for server requirements
   - Verify OS, permissions, PostgreSQL, network access, SMTP, HTTPS

2. **Run Installation Script**
```bash
chmod +x deployment/install.sh
./deployment/install.sh
```

3. **Configure Services**
   - Copy systemd service files: `deployment/systemd/*.example` → `/etc/systemd/system/`
   - Configure Nginx: `deployment/nginx/thememath.conf.example` → `/etc/nginx/sites-available/`
   - Set up HTTPS certificates

4. **Run Health Checks**
```bash
./deployment/healthcheck.sh
```

See `deployment/README.md` for detailed instructions.

## Testing

```bash
# Backend tests
cd backend
pytest -v

# Frontend tests
cd frontend
npm test

# E2E tests
npm run test:e2e
```

## Development Workflow

### Branching Strategy

We follow a **simplified GitFlow** model optimized for continuous delivery:

```
main ──────────────────────────────────────────► (production releases, tagged)
  │
  ├── develop ─────────────────────────────────► (staging deployment, integration)
  │     │
  │     ├── feature/campaign-wizard ──────────► (feature branches from develop)
  │     ├── feature/ai-validation ────────────►
  │     ├── bugfix/otp-expiry ────────────────► (bugfix branches from develop)
  │     └── docs/api-update ──────────────────► (docs branches from develop)
  │
  └── hotfix/security-patch ─────────────────► (hotfixes from main, merged to both)
```

#### Branch Naming Conventions

| Type | Prefix | Example |
|------|--------|---------|
| Feature | `feature/` | `feature/question-regeneration` |
| Bugfix | `bugfix/` | `bugfix/qr-token-validation` |
| Hotfix | `hotfix/` | `hotfix/sql-injection` |
| Documentation | `docs/` | `docs/deployment-guide` |
| Refactor | `refactor/` | `refactor/auth-service` |
| Chore | `chore/` | `chore/update-dependencies` |

### Commit Message Convention

We use **Conventional Commits** for automated changelog generation:

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types:** `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `chore`, `build`, `ci`

**Examples:**
```bash
feat(campaigns): add duplicate campaign functionality
fix(auth): resolve JWT refresh token expiration bug
docs(deployment): update SSL certificate instructions
test(math-validator): add fraction comparison edge cases
ci(github-actions): add dependabot configuration
```

### Pull Request Process

1. **Create PR** from feature branch → `develop`
2. **Fill PR template** with:
   - Description of changes
   - Related issue number
   - Testing performed
   - Screenshots (for UI changes)
3. **Automated checks must pass**:
   - Backend tests + coverage ≥ 80%
   - Frontend tests + lint + type-check
   - E2E tests (on staging)
   - Security scan (Trivy + TruffleHog)
4. **Code review** by at least 1 maintainer
5. **Squash and merge** to `develop`
6. **Delete feature branch** after merge

### Local Development Workflow

```bash
# 1. Start fresh from develop
git checkout develop && git pull origin develop

# 2. Create feature branch
git checkout -b feature/your-feature-name

# 3. Make changes with tests
# ... write code ...
# ... write tests ...

# 4. Run local checks before committing
cd backend && source venv/bin/activate && ruff check . && mypy app/ && pytest
cd ../frontend && npm run lint && npm run type-check && npm test

# 5. Commit with conventional message
git add -A
git commit -m "feat(campaigns): add campaign duplication with questions"

# 6. Push and create PR
git push origin feature/your-feature-name
# Open PR on GitHub targeting develop branch
```

## CI/CD Pipeline

### GitHub Actions Workflow (`.github/workflows/ci.yml`)

The pipeline runs on every push to `main` and `develop`, and on all PRs:

```
┌─────────────────┐
│   Push / PR     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│ Backend Tests   │     │ Backend Lint    │     │ Security Scan   │
│ (pytest + cov)  │     │ (ruff + mypy)   │     │ (Trivy +        │
└────────┬────────┘     └────────┬────────┘     │  TruffleHog)    │
         │                       │              └────────┬────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐     ┌─────────────────┐
│ Frontend Tests  │     │ Frontend Build  │
│ (jest + cov)    │     │ (next build)    │
└────────┬────────┘     └────────┬────────┘
         │                       │
         └───────────┬───────────┘
                     │
                     ▼
          ┌─────────────────┐
          │   E2E Tests     │
          │  (Playwright)   │
          └────────┬────────┘
                   │
        ┌──────────┴──────────┐
        ▼                     ▼
   ┌─────────┐           ┌─────────┐
   │ Staging │           │  Prod   │
   │ Deploy  │           │ Deploy  │
   │(develop)│           │ (tags)  │
   └─────────┘           └─────────┘
```

### Pipeline Stages

| Stage | Trigger | Duration | Artifacts |
|-------|---------|----------|-----------|
| **Backend Test** | Push/PR | ~3 min | Coverage report |
| **Backend Lint** | Push/PR | ~1 min | — |
| **Security Scan** | Push/PR | ~2 min | SARIF report |
| **Frontend Test** | Push/PR | ~2 min | Coverage report |
| **Frontend Build** | After test pass | ~3 min | `.next/` build |
| **E2E Tests** | After build | ~5 min | Playwright report |
| **Staging Deploy** | `develop` branch | ~2 min | — |
| **Production Deploy** | Version tags (`v*`) | ~2 min | GitHub Release |

### Required Status Checks

All PRs must pass these checks before merge:
- ✅ `backend-test` — Unit/integration tests + coverage
- ✅ `backend-lint` — Ruff + MyPy
- ✅ `frontend-test` — Jest + ESLint + TypeScript
- ✅ `frontend-build` — Next.js production build
- ✅ `e2e-tests` — Playwright E2E (on staging)
- ✅ `security-scan` — No critical vulnerabilities

## Deployment Workflow

### Environments

| Environment | Branch | URL | Purpose |
|-------------|--------|-----|---------|
| **Development** | Local | `localhost:3000` | Developer machines |
| **Staging** | `develop` | `staging.university.edu.in` | Integration testing, QA |
| **Production** | `main` (tagged) | `thememath.university.edu.in` | Live university use |

### Staging Deployment (Automatic)

```mermaid
graph LR
    A[Push to develop] --> B[CI Pipeline]
    B --> C{All Checks Pass?}
    C -->|Yes| D[Deploy to Staging]
    C -->|No| E[Notify Developers]
    D --> F[Health Check]
    F --> G[Smoke Tests]
    G --> H[Ready for QA]
```

**Trigger:** Push to `develop` branch
**Process:** 
1. CI pipeline completes successfully
2. SSH to staging server
3. `git pull origin develop`
3. Run `./deployment/update.sh`
4. Health check `/health` endpoint
5. Notify team via Discord/Slack

### Production Deployment (Manual + Tagged)

```mermaid
graph LR
    A[Create Release Tag] --> B[CI Pipeline]
    B --> C{All Checks + E2E Pass?}
    C -->|Yes| D[Deploy to Production]
    C -->|No| E[Block Deployment]
    D --> F[Health Check]
    F --> G[Create GitHub Release]
    G --> H[Notify Stakeholders]
```

**Trigger:** Push version tag (e.g., `v2.1.0`)
**Prerequisites:**
- All CI checks passing
- E2E tests passing on staging
- CHANGELOG.md updated
- Database migrations reviewed

**Process:**
1. `git tag -a v2.1.0 -m "Release v2.1.0"`
2. `git push origin v2.1.0`
3. GitHub Actions runs full pipeline + E2E
4. On success: deploys to production server
5. Creates GitHub Release with auto-generated notes
6. Health check + smoke tests
7. Team notification

### Rollback Procedure

```bash
# 1. Tag the rollback version
git tag -a v2.0.1-rollback -m "Rollback to v2.0.1"
git push origin v2.0.1-rollback

# 2. Or manually on server
ssh thememath@prod-server
cd /opt/thememath
git fetch --tags
git checkout v2.0.1
./deployment/update.sh

# 3. Verify health
./deployment/healthcheck.sh
```

## Release Workflow

### Versioning

We follow **Semantic Versioning** (MAJOR.MINOR.PATCH):

| Version | When | Example |
|---------|------|---------|
| **MAJOR** | Breaking API changes, major DB schema changes | `2.0.0` → `3.0.0` |
| **MINOR** | New features, backward-compatible | `2.0.0` → `2.1.0` |
| **PATCH** | Bug fixes, security patches | `2.1.0` → `2.1.1` |

### Release Checklist

- [ ] All CI checks passing on `main`
- [ ] E2E tests passing on staging
- [ ] Database migrations tested and documented
- [ ] CHANGELOG.md updated with:
  - Added features
  - Fixed bugs
  - Breaking changes
  - Security fixes
- [ ] Version bumped in:
  - `package.json` (root)
  - `backend/app/core/config.py` (APP_VERSION)
  - `frontend/package.json`
- [ ] Release tag created: `git tag -a vX.Y.Z -m "Release vX.Y.Z"`
- [ ] GitHub Release published with assets
- [ ] Stakeholders notified
- [ ] Post-deployment monitoring for 24h

## Dependency Management

### Automated Updates (Dependabot)

Configured in `.github/dependabot.yml`:
- **Weekly** (Mondays 09:00 UTC)
- **Ecosystems:** pip (backend), npm (frontend), github-actions, docker
- **PRs auto-assigned** to maintainers
- **Labels** for easy filtering

### Manual Dependency Review

```bash
# Backend
cd backend
source venv/bin/activate
pip list --outdated
pip-audit  # Security vulnerabilities

# Frontend
cd frontend
npm outdated
npm audit
```

### Security Policy

- **Critical/High** CVEs: Patch within 48 hours
- **Medium** CVEs: Patch within 1 week
- **Low** CVEs: Patch in next scheduled release
- All security patches released as PATCH versions

## Issue & Project Management

### GitHub Projects Board

We use a Kanban board with columns:
```
Backlog → Ready → In Progress → In Review → Done
```

### Labels

| Category | Labels |
|----------|--------|
| **Type** | `bug`, `feature`, `enhancement`, `docs`, `refactor`, `test` |
| **Priority** | `critical`, `high`, `medium`, `low` |
| **Area** | `backend`, `frontend`, `ai`, `database`, `deployment`, `security` |
| **Status** | `needs-triage`, `blocked`, `ready-for-review`, `approved` |
| **Size** | `xs`, `s`, `m`, `l`, `xl` |

### Issue Templates

Located in `.github/ISSUE_TEMPLATE/`:
- `bug_report.yml` — Structured bug reporting
- `feature_request.yml` — Feature proposals with acceptance criteria
- `security_vulnerability.yml` — Private security reporting

---

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push to branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

## License

This project is licensed under the MIT License - see [LICENSE](LICENSE) for details.

## Acknowledgments

- OpenRouter for AI model access
- Anthropic for Claude fallback
- shadcn/ui for beautiful components
- SymPy for mathematical validation
- KaTeX for math rendering
- All open-source contributors

## Support

For issues and feature requests, please use the [GitHub Issues](https://github.com/dhruvchhabra29/Maths-quiz-solver/issues) page.

---

## Screenshots

### Administrator Dashboard
![Admin Dashboard](docs/screenshots/admin-dashboard.png)
*Campaign overview with real-time statistics and quick actions*

### Campaign Creation Wizard
![Campaign Creation](docs/screenshots/campaign-creation.png)
*Multi-step campaign configuration with theme, categories, and difficulty selection*

### AI Question Generation
![Question Generation](docs/screenshots/question-generation.png)
*AI-powered themed question generation with mathematical validation*

### Question Review Interface
![Question Review](docs/screenshots/question-review.png)
*Review, edit, approve, or regenerate individual questions*

### Poster Studio
![Poster Studio](docs/screenshots/poster-studio.png)
*Visual poster designer with live preview and multiple export formats*

### Student Submission Portal
![Student Portal](docs/screenshots/student-portal.png)
*Mobile-first interface for students to solve and submit answers*

### Analytics & Leaderboard
![Analytics](docs/screenshots/analytics.png)
*Participation trends, question-wise correctness, and campaign leaderboards*

> **Note**: Screenshots will be added once the application is deployed. Run the application locally to see the actual UI.

---

**Built for university mathematics education** 🎓