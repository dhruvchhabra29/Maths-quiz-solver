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

## Application Workflows

This section documents the complete end-to-end user workflows in ThemeMath.

---

### 🎯 Administrator Workflow

The administrator (teacher/university staff) manages the complete competition lifecycle.

#### 1. Campaign Creation
```
┌─────────────────────────────────────────────────────────────────┐
│                    CREATE NEW CAMPAIGN                           │
├─────────────────────────────────────────────────────────────────┤
│  Step 1: Basic Information                                      │
│  ├─ Campaign Title (e.g., "Space Mission Math Challenge")      │
│  ├─ Description & Instructions                                  │
│  ├─ Target Grade/Level (e.g., "Undergraduate Year 1")          │
│  └─ Language (English, Hindi, etc.)                            │
├─────────────────────────────────────────────────────────────────┤
│  Step 2: Theme Selection                                        │
│  ├─ Choose from predefined themes:                              │
│  │   • Shinchan, Doraemon, Minecraft, Marvel, Harry Potter    │
│  │   • Space Exploration, Cricket, Football, Detective        │
│  │   • Indian Mythology, Nature, Sci-Fi, Custom               │
│  └─ Or enter custom theme in natural language:                 │
│      "A space mission where students solve math to save        │
│       a spacecraft running low on oxygen"                      │
├─────────────────────────────────────────────────────────────────┤
│  Step 3: Mathematics Configuration                              │
│  ├─ Categories (multi-select):                                  │
│  │   Arithmetic, Algebra, Geometry, Probability, Statistics,  │
│  │   Number Theory, Fractions, Decimals, Logical Reasoning    │
│  ├─ Difficulty Level: 1–10 slider (affects actual complexity)  │
│  ├─ Mixed Difficulty: Optional per-question variation          │
│  ├─ Question Types: Multiple Choice, Numeric, Integer,        │
│  │   Decimal, Fraction, Algebraic, Short Text, Multi-step     │
│  └─ Number of Questions: 1–100                                 │
├─────────────────────────────────────────────────────────────────┤
│  Step 4: Competition Settings                                   │
│  ├─ Duration (minutes) & Submission Deadline                   │
│  ├─ Marks per Question (default: 5)                            │
│  ├─ Advanced: Negative marking, Calculator allowed,            │
│  │   Hints/Explanations, Random order, Resubmission policy    │
│  └─ Campaign Status: Draft → Review → Approved → Published    │
└─────────────────────────────────────────────────────────────────┘
```

#### 2. AI Question Generation
```
┌─────────────────────────────────────────────────────────────────┐
│                    GENERATE QUESTIONS                            │
├─────────────────────────────────────────────────────────────────┤
│  1. Click "Generate Questions" on campaign                     │
│  2. System builds structured prompt with:                      │
│     • Campaign title, theme, context, categories               │
│     • Difficulty level, question types, marks                  │
│     • Required JSON output schema                              │
│  3. AI Provider Orchestration:                                 │
│     ├─ Primary: OpenRouter (configurable model)                │
│     ├─ Fallback: Anthropic Claude (auto on failure)            │
│     ├─ Retry logic: 3 attempts with exponential backoff        │
│     └─ Timeout: Configurable (default 120s)                   │
│  4. Mathematical Validation (deterministic):                   │
│     ├─ SymPy for symbolic expressions                          │
│     ├─ Decimal for precise arithmetic                          │
│     ├─ Fractions for exact rational values                     │
│     ├─ Validates: answers, solution steps, consistency         │
│     └─ Flags ambiguous questions for manual review             │
│  5. Questions saved with status: PENDING                       │
└─────────────────────────────────────────────────────────────────┘
```

#### 3. Question Review & Approval
```
┌─────────────────────────────────────────────────────────────────┐
│                    REVIEW QUESTIONS                              │
├─────────────────────────────────────────────────────────────────┤
│  Question List View:                                            │
│  ├─ Shows: Question #, Category, Difficulty, Type, Status      │
│  ├─ Filter by: Status (Pending/Approved/Rejected)              │
│  └─ Bulk actions: Approve All, Reject All, Regenerate          │
│                                                                 │
│  Per-Question Actions:                                          │
│  ├─ View/Edit: Question text, answer, steps, explanation       │
│  ├─ Change: Category, Difficulty, Marks, Type                  │
│  ├─ Regenerate: Single question (preserves others)             │
│  ├─ Approve: Locks question for poster/submission              │
│  ├─ Reject: With reason, returns to pending                    │
│  └─ Duplicate: Creates copy for variation                      │
│                                                                 │
│  Version History:                                               │
│  ├─ Every edit creates version record                          │
│  ├─ Shows diff, author, timestamp, reason                      │
│  └─ Can revert to any previous version                         │
└─────────────────────────────────────────────────────────────────┘
```

#### 4. Poster Generation
```
┌─────────────────────────────────────────────────────────────────┐
│                    POSTER STUDIO                                 │
├─────────────────────────────────────────────────────────────────┤
│  Two Poster Modes:                                              │
│                                                                 │
│  MODE A: Challenge Poster (Promotional)                         │
│  ├─ Title, theme, description, selected sample questions       │
│  ├─ QR code for student access                                 │
│  ├─ Participation instructions                                 │
│  └─ Best for: Notice boards, social media, handouts            │
│                                                                 │
│  MODE B: Full Puzzle Sheet (Worksheet)                          │
│  ├─ All approved questions with answer spaces                  │
│  ├─ Marks, difficulty, category per question                   │
│  ├─ QR code for submission                                     │
│  └─ Best for: Exam halls, printed distribution                 │
│                                                                 │
│  Design Customization:                                          │
│  ├─ Templates: Multiple built-in LaTeX templates               │
│  ├─ Color Palette: Primary, secondary, accent, background      │
│  ├─ Typography: Font sizes, families for each element          │
│  ├─ Layout: Question arrangement, QR placement                 │
│  ├─ Branding: Institution logo, name, footer text              │
│  └─ Print Sizes: A4/A3 Portrait/Landscape, Custom dimensions   │
│                                                                 │
│  Export Formats:                                                │
│  ├─ PDF (300 DPI, vector where possible)                       │
│  ├─ PNG (300 DPI raster)                                       │
│  ├─ LaTeX Source (.tex - fully editable, compilable)           │
│  └─ SVG (vector)                                               │
└─────────────────────────────────────────────────────────────────┘
```

#### 5. QR Code Management
```
┌─────────────────────────────────────────────────────────────────┐
│                    QR CODE MANAGEMENT                            │
├─────────────────────────────────────────────────────────────────┤
│  • One unique QR token per published campaign                   │
│  • URL format: https://domain/submit/{PUBLIC_TOKEN}            │
│  • Token: Cryptographically random 32-char string              │
│  • No internal IDs or emails in QR code                        │
│  • PNG/SVG export for poster embedding                         │
│  • Scan tracking: Count, last scanned timestamp                │
│  • Actions: Regenerate (invalidates old), Revoke (disable)     │
│  • Validation endpoint checks:                                 │
│    - Token exists and active                                   │
│    - Campaign is PUBLISHED                                     │
│    - Not expired                                               │
└─────────────────────────────────────────────────────────────────┘
```

#### 6. Campaign Lifecycle & Publishing
```
┌─────────────────────────────────────────────────────────────────┐
│                    CAMPAIGN LIFECYCLE                            │
├─────────────────────────────────────────────────────────────────┤
│  DRAFT → REVIEW → APPROVED → PUBLISHED → CLOSED → ARCHIVED     │
│    │        │          │           │        │        │          │
│    │        │          │           │        │        └─ Hidden  │
│    │        │          │           │        └─ No new subs      │
│    │        │          │           └─ Live, QR works            │
│    │        │          └─ Questions approved, ready            │
│    │        └─ Questions generated, awaiting review            │
│    └─ Initial creation, editable                               │
│                                                                 │
│  Rules:                                                         │
│  • Only DRAFT/ARCHIVED can be deleted                          │
│  • Only PUBLISHED campaigns accessible to students             │
│  • Publishing requires ≥1 approved question                    │
│  • Closing stops submissions, enables results                  │
│  • Archived campaigns hidden from lists                        │
└─────────────────────────────────────────────────────────────────┘
```

#### 7. Submissions Dashboard & Analytics
```
┌─────────────────────────────────────────────────────────────────┐
│                    MONITOR & ANALYZE                             │
├─────────────────────────────────────────────────────────────────┤
│  Submissions Table:                                             │
│  ├─ Filters: Campaign, Student, Score range, Date, Status      │
│  ├─ Columns: Student (masked), Score, %, Status, Date, Attempt │
│  ├─ Actions: View details, Re-evaluate, Export                 │
│  └─ Pagination for large datasets                              │
│                                                                 │
│  Leaderboard (per campaign):                                    │
│  ├─ Rank, Display Name (privacy-safe), Score, %, Time          │
│  ├─ Tie-breaking: Configurable (time, accuracy, etc.)          │
│  └─ Export: CSV, XLSX, PDF                                     │
│                                                                 │
│  Analytics:                                                     │
│  ├─ Overview: Total campaigns, students, submissions, avg %    │
│  ├─ Campaign: Participation, correctness by question/category  │
│  ├─ Trends: Daily submissions, theme popularity, difficulty    │
│  ├─ Question-wise: Attempts, correct %, common wrong answers   │
│  └─ Export: CSV, PDF reports                                   │
└─────────────────────────────────────────────────────────────────┘
```

---

### 🎓 Student Workflow

Students participate without creating accounts - just scan and solve.

#### 1. Access Campaign
```
┌─────────────────────────────────────────────────────────────────┐
│                    STUDENT ACCESS FLOW                           │
├─────────────────────────────────────────────────────────────────┤
│  1. Scan QR code from poster (phone camera or QR app)          │
│  2. Opens: https://university.edu/submit/{CAMPAIGN_TOKEN}      │
│  3. Sees: Campaign title, theme, description, instructions     │
│  4. Clicks "Start Competition" → Email verification            │
└─────────────────────────────────────────────────────────────────┘
```

#### 2. Email Verification
```
┌─────────────────────────────────────────────────────────────────┐
│                    EMAIL VERIFICATION                            │
├─────────────────────────────────────────────────────────────────┤
│  1. Enter institutional email (e.g., student@university.edu.in)│
│  2. System validates domain against allowlist                  │
│  3. Sends 6-digit OTP via SMTP (configurable expiry: 10 min)   │
│  4. Student enters OTP                                         │
│  5. On success:                                                 │
│     ├─ Email marked verified                                   │
│     ├─ Student record created/updated                          │
│     ├─ Session token issued (no password needed)               │
│     └─ Redirected to questions                                 │
│                                                                 │
│  Security:                                                      │
│  • Max 3 attempts per OTP                                      │
│  • Resend cooldown: 60 seconds                                 │
│  • OTP hashed before storage (SHA-256)                         │
│  • Rate-limited per IP                                         │
└─────────────────────────────────────────────────────────────────┘
```

#### 3. Answer Questions
```
┌─────────────────────────────────────────────────────────────────┐
│                    SOLVE QUESTIONS                               │
├─────────────────────────────────────────────────────────────────┤
│  Interface:                                                     │
│  ├─ Mobile-first, responsive design                            │
│  ├─ Progress bar: Question X of Y                              │
│  ├─ Timer: Countdown if duration set                           │
│  ├─ Navigation: Previous/Next, jump to question                │
│  ├─ Autosave: Draft saved locally every 30s                    │
│  └─ Math rendering: KaTeX for beautiful notation               │
│                                                                 │
│  Question Types Supported:                                      │
│  ├─ Multiple Choice: Radio buttons                             │
│  ├─ Numeric/Integer/Decimal: Number input                      │
│  ├─ Fraction: Special input (e.g., "3/4" or "1 1/2")           │
│  ├─ Algebraic: Text input (e.g., "x^2 + 2x + 1")               │
│  ├─ Short Text: Free-form answer                               │
│  └─ Multi-step: Multiple sub-questions                         │
│                                                                 │
│  Features:                                                      │
│  ├─ Hints (if enabled by admin)                                │
│  ├─ Explanations (shown after submit if enabled)               │
│  ├─ Confirmation before final submit                           │
│  └─ Accessibility: Keyboard nav, screen reader support         │
└─────────────────────────────────────────────────────────────────┘
```

#### 4. Submit & Confirmation
```
┌─────────────────────────────────────────────────────────────────┐
│                    SUBMIT ANSWERS                                │
├─────────────────────────────────────────────────────────────────┤
│  1. Review all answers on summary screen                        │
│  2. Click "Submit Final Answers"                                │
│  3. Confirmation modal: "Are you sure?"                         │
│  4. On confirm:                                                 │
│     ├─ Answers sent to backend                                  │
│     ├─ Submission record created with timestamp                │
│     ├─ Status: SUBMITTED                                        │
│     ├─ Auto-evaluation queued (numeric/choice questions)       │
│     ├─ Email confirmation sent                                 │
│     └─ Success screen with submission ID                       │
│                                                                 │
│  Policies:                                                      │
│  • One submission per verified email per campaign (default)    │
│  • Resubmission allowed if configured by admin                 │
│  • Duplicate prevention: DB unique constraint                  │
│  • No answer key revealed until campaign CLOSED                │
└─────────────────────────────────────────────────────────────────┘
```

#### 5. View Results (After Campaign Closed)
```
┌─────────────────────────────────────────────────────────────────┐
│                    VIEW RESULTS                                  │
├─────────────────────────────────────────────────────────────────┤
│  When admin enables results:                                    │
│  ├─ Student sees: Total score, percentage, rank                │
│  ├─ Per-question: Correct/incorrect, marks, explanation        │
│  ├─ Comparison: Class average, percentile                      │
│  └─ Download: PDF certificate (if configured)                  │
└─────────────────────────────────────────────────────────────────┘
```

---

### 🔄 Complete End-to-End Flow

```
┌────────────────────────────────────────────────────────────────────┐
│                    COMPLETE WORKFLOW                                │
├────────────────────────────────────────────────────────────────────┤
│                                                                    │
│  ADMIN SIDE                    SYSTEM                  STUDENT    │
│  ─────────                    ──────                  ────────    │
│     │                           │                        │         │
│     ├── Create Campaign ───────►│                        │         │
│     │                           │                        │         │
│     ├── Select Theme/Categories │                        │         │
│     │                           │                        │         │
│     ├── Generate Questions ────►│ (AI + Validation)      │         │
│     │                           │                        │         │
│     ├── Review & Approve ──────►│ (Lock questions)       │         │
│     │                           │                        │         │
│     ├── Design Posters ────────►│ (LaTeX → PDF/PNG)      │         │
│     │                           │                        │         │
│     ├── Generate QR ───────────►│ (Unique token)         │         │
│     │                           │                        │         │
│     ├── Print & Distribute ─────┼──────────────────────►│         │
│     │                           │                        │         │
│     │                           │               ┌───────┴───────┐  │
│     │                           │               │ Scan QR Code  │  │
│     │                           │               │ Enter Email   │  │
│     │                           │               │ Verify OTP    │  │
│     │                           │               └───────┬───────┘  │
│     │                           │                        │         │
│     │                           │               ┌───────┴───────┐  │
│     │                           │               │ Solve Questions│  │
│     │                           │               │ (Auto-saved)  │  │
│     │                           │               └───────┬───────┘  │
│     │                           │                        │         │
│     │                           │               ┌───────┴───────┐  │
│     │                           │               │ Submit        │  │
│     │                           │               │ Confirm       │  │
│     │                           │               └───────┬───────┘  │
│     │                           │                        │         │
│     ├── Auto-Evaluation ────────►│ (Score calculated)     │         │
│     │                           │                        │         │
│     ├── View Analytics ─────────►│ (Dashboard)            │         │
│     │                           │                        │         │
│     ├── Close Campaign ─────────►│ (Enable results)       │         │
│     │                           │                        │         │
│     │                           │               ┌───────┴───────┐  │
│     │                           │               │ View Results  │  │
│     │                           │               │ (If enabled)  │  │
│     │                           │               └───────────────┘  │
│     │                           │                        │         │
└────────────────────────────────────────────────────────────────────┘
```

---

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