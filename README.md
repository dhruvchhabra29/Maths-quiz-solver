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