<<<<<<< HEAD
# ThemeMath — Mathematics Puzzle & Competition Platform for Universities

[![Version](https://img.shields.io/badge/version-2.0.0-blue.svg)](https://github.com/dhruvchhabra29/Maths-quiz-solver)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

---

## What is ThemeMath? (In Plain English)

**ThemeMath** helps university teachers create fun mathematics competitions without any technical hassle.

**The problem:** Traditional math contests are boring — just plain problems on paper. Students don't get excited.

**The solution:** ThemeMath wraps math questions in engaging themes (space missions, cricket matches, detective mysteries, festivals, cartoons) and handles everything automatically:
- AI writes the questions for you
- System double-checks every answer is mathematically correct
- Beautiful printable posters with QR codes generated in seconds
- Students scan a QR code, verify their university email, and solve on their phone
- You get live analytics, leaderboards, and exportable results

**Think of it as:** *"Canva meets Kahoot for university math competitions."*

---

## Who Is This For?

| If you are... | You'll use it to... |
|---------------|---------------------|
| **Professor / Lecturer** | Create themed math contests for your class in minutes |
| **Department Head** | Run department-wide math festivals, track participation across courses |
| **Student Council** | Organize inter-college math competitions |
| **Admin Staff** | Manage multiple competitions, export reports for accreditation |

---

## The Complete Journey — From Idea to Results in 5 Minutes

### 🎬 Watch How It Works (Text Version)

```
TEACHER'S SIDE                          SYSTEM                          STUDENT'S SIDE
─────────────                          ──────                          ──────────────

1. "I want a Diwali-themed          2. AI writes 15 questions          5. Scans QR code
   calculus contest"                 like: "Rama's chariot travels        from poster
                                      at 60 km/h..."                     on phone

3. Reviews & clicks "Approve"       4. Generates PDF poster            6. Enters university
   all questions                     with QR code                       email → gets OTP

7. Prints poster & puts             8. Tracks submissions,             7. Types OTP → sees
   on notice board                    calculates scores                 questions

9. Sees live dashboard:             10. Exports results to            8. Solves on phone,
   who participated, scores,         Excel/PDF for records             submits, gets
   which questions were hard                                                    confirmation

                                                                      9. Later sees results
                                                                         & rank (if enabled)
```

---

## Real Example: Professor Sharma's "Diwali Calculus Challenge"

**Goal:** First-year engineering calculus contest, 15 questions, 2-hour deadline.

### What Professor Sharma Did (5 minutes total):

| Minute | Action | Screen |
|--------|--------|--------|
| 0:00 | Clicked **"Create Campaign"** | Simple form — title, theme, topics, difficulty |
| 0:30 | Typed theme: *"Diwali festival — help Rama calculate his journey home"* | Theme picker with custom option |
| 1:00 | Selected: Calculus, difficulty 5/10, 15 questions | Checkboxes & slider |
| 1:30 | Clicked **"Generate Questions"** → waited 20 seconds | AI working indicator |
| 2:00 | Reviewed 15 questions → clicked **"Approve All"** | List with ✅/❌/🔄 buttons |
| 2:30 | Went to **Poster Studio** → picked "Challenge Poster" template | Visual designer |
| 3:00 | Added IIT logo, picked marigold/gold colors → **Export PDF** | Live preview |
| 3:30 | Clicked **"Publish"** → downloaded QR code PNG | One click |
| 4:00 | Printed A3 poster, stuck on notice board, shared QR in WhatsApp group | Physical + digital |
| 5:00 | **Done.** Students started scanning immediately. | — |

**Result:** 127 students participated in 48 hours. Average score 72%. Professor exported CSV for grading in 10 seconds.

---

## What Can It Actually Do? (Feature Walkthrough)

### For Teachers & Organizers

#### 🎯 Create Competitions Without Coding
- **Simple wizard:** Title → Theme → Math topics → Settings
- **Difficulty slider (1–10):** Actually changes math complexity, not just wording
- **15+ math categories:** Algebra, Geometry, Probability, Statistics, Number Theory, etc.
- **8 question types:** Multiple choice, numeric, fraction, algebraic, multi-step, etc.

#### 🤖 AI That Writes & Validates Questions
```
You type: "Space mission theme, 10 algebra questions, difficulty 6"

AI writes:
  "Astronaut Maya's oxygen tank holds 500L. She uses 12L/hour.
   Write equation for remaining oxygen after t hours. How long until 50L left?"

System INSTANTLY verifies:
  ✅ Answer: O = 500 - 12t, t = 37.5 hours
  ✅ Steps are mathematically sound
  ✅ No duplicates, no ambiguous wording
  ✅ Difficulty matches level 6 (multi-step algebra)
```

- **Primary AI:** OpenRouter (free models available like `solar-mini4:free`)
- **Backup AI:** Anthropic Claude (auto-switches if primary fails)
- **Every answer checked** by SymPy/Decimal/Fraction libraries — not just trusted from AI

#### 🧩 14+ Playable Puzzle Types (Not Just Questions!)
Beyond traditional questions, ThemeMath generates **playable puzzles** that students interact with:

| Puzzle Type | Category | Description |
|-------------|----------|-------------|
| **Sudoku** | Logic | Classic 9×9 (or 4×4, 6×6) with themed symbols |
| **KenKen** | Arithmetic | Caged arithmetic logic (like Calcudoku) |
| **Kakuro** | Arithmetic | Crossword-style sum puzzles |
| **Logic Grid** | Logic | Deduction puzzles with categories & clues |
| **Number Maze** | Spatial | Navigate grid following arithmetic rules |
| **CrossMath** | Arithmetic | Crossword-style equations |
| **Math Riddles** | Word | Story-based word problems with themes |
| **Visual Puzzles** | Visual | Pattern recognition, sequences, symmetry |
| **Mini-Games** | Interactive | Quick-calc, equation builder, fraction frenzy |
| **Magic Square** | Arithmetic | Rows/cols/diagonals sum to magic constant |
| **Futoshiki** | Logic | Latin square with inequality signs |
| **Hitori** | Logic | Shade cells to remove duplicates |
| **Nonogram** | Visual | Reveal picture from number clues (Picross) |
| **Slitherlink** | Logic | Draw single loop from number clues |

**Each puzzle type:**
- Has configurable grid sizes & difficulty (Beginner → Master)
- Generates algorithmically OR via AI with theme integration
- Includes interactive web player (pencil marks, hints, undo)
- Mathematically validated for unique solutions
- Scored with time bonuses, hint penalties, mistake penalties

#### ✏️ Review Before Students See Anything
- See all generated questions in a clean list
- **Per question:** Edit text, change numbers, fix wording, adjust marks
- **Bulk actions:** Approve all, reject all, regenerate specific ones
- **Version history:** Every edit saved — revert anytime

#### 🎨 Professional Posters in Seconds
**Two modes:**
| Mode | Best For | Contains |
|------|----------|----------|
| **Challenge Poster** | Notice boards, social media, handouts | Title, theme, 3 sample questions, big QR code, instructions |
| **Full Worksheet** | Exam halls, printed distribution | ALL questions with answer spaces, marks, difficulty, QR code |

**Customization:** Colors, fonts, your logo, footer text, paper size (A4/A3, portrait/landscape)
**Exports:** PDF (print-ready 300 DPI), PNG (for screens), LaTeX source (fully editable), SVG

**🎯 New: Smart QR Code Placement**
- Place QR code in any corner: top-left, top-right, bottom-left, bottom-right
- Configurable size (percentage of poster) and margin
- Custom QR styling: colors, logo embedding, themed designs
- Optional web-sourced background images for QR corner

**🌐 New: Web-Sourced Poster Backgrounds**
- Auto-searches Unsplash/Pexels/Pixabay for theme-relevant images
- Filters by license (CC0, Unsplash License) for legal use
- Caches images locally for offline use
- Auto-attribution on poster footer

**🧩 New: Puzzle Previews on Posters**
- Challenge posters show mini puzzle previews (mini Sudoku, magic square, etc.)
- Full worksheets show puzzle type badges
- Attracts students by showing what kind of puzzle they'll solve

#### 📱 QR Codes That Just Work
- One unique QR code per competition
- Students scan → instantly taken to that contest
- **Track:** Scan count, last scanned time
- **Control:** Regenerate (invalidates old), Revoke (disable entirely)
- **Secure:** No internal IDs or emails in QR — just a random token

#### 📊 Live Dashboard & Analytics
- **Overview:** Total campaigns, active students, submissions, average score
- **Per campaign:** Participation rate, score distribution, question-wise correctness
- **Leaderboards:** Privacy-safe (shows initials, not emails), configurable tie-breaking
- **Exports:** CSV, Excel, PDF reports — one click

---

### For Students (Zero Friction)

| Step | What Happens | Time |
|------|--------------|------|
| 1. Scan QR | Phone camera opens contest page | 2 sec |
| 2. Enter email | `student@university.edu` | 5 sec |
| 3. Get OTP | 6-digit code via email | 10 sec |
| 4. Enter OTP | Type code → redirected to questions | 5 sec |
| 5. Solve | Mobile-friendly, autosave, timer, hints | Contest duration |
| 6. Submit | Review → Confirm → Done | 30 sec |
| 7. Results | See score, rank, per-question breakdown (when enabled) | After contest |

**No accounts, no passwords, no app installs.** Just a browser.
=======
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
>>>>>>> dae3aa8 (Complete AI question generation, validation, and submission backends + config hardening)

---

## Screenshots

<<<<<<< HEAD
### Teacher's Dashboard — Your Command Center
![Admin Dashboard](docs/screenshots/admin-dashboard.png)
*See all competitions, quick stats, recent activity at a glance*

### Creating a Competition — Simple Wizard
![Campaign Creation](docs/screenshots/campaign-creation.png)
*Fill in title, pick theme, choose topics, set difficulty — no technical knowledge needed*

### AI Question Generation — Write & Validate
![Question Generation](docs/screenshots/question-generation.png)
*AI writes themed questions, system mathematically validates every answer instantly*

### Reviewing Questions — Full Control
![Question Review](docs/screenshots/question-review.png)
*Edit, approve, reject, or regenerate any question individually or in bulk*

### Poster Designer — Visual & Live Preview
![Poster Studio](docs/screenshots/poster-studio.png)
*Design beautiful posters visually — see exactly how it'll print*

### Student View — Mobile-First & Clean
![Student Portal](docs/screenshots/student-portal.png)
*Distraction-free interface on phone, tablet, or laptop*

### Analytics & Leaderboards — Track Everything
![Analytics](docs/screenshots/analytics.png)
*Participation trends, score distributions, question-wise breakdowns, exportable reports*

> **Note:** Screenshots show the actual running application. Try it yourself after setup at `http://localhost:3000`!

---

## Getting Started — Two Ways

### 🚀 Option A: Automated Install (Recommended for Production)

**One script does everything:** installs dependencies, sets up database, configures services, builds frontend.

```bash
# 1. Get the code
git clone https://github.com/dhruvchhabra29/Maths-quiz-solver.git
cd Maths-quiz-solver

# 2. Run installer (needs sudo/root on your Linux server)
chmod +x deployment/install.sh
sudo ./deployment/install.sh

# 3. Edit your settings
sudo nano /opt/thememath/.env
# Fill in: API keys, email settings, university name, domain

# 4. Start services
sudo systemctl start thememath-api thememath-web

# 5. Verify it works
./deployment/healthcheck.sh
```

**That's it.** Your app runs at `https://your-domain.edu`

---

### 🛠️ Option B: Manual Setup (For Developers / Testing Locally)

#### Prerequisites (install once)
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install python3.11 python3.11-venv nodejs npm postgresql texlive texlive-latex-extra poppler-utils

# macOS (Homebrew)
brew install python@3.11 node postgresql texlive poppler
```

#### Backend (API Server)
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env
# Edit .env with your settings
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

#### Frontend (Website)
```bash
cd frontend
npm install
cp .env.example .env.local
# Add: NEXT_PUBLIC_API_URL=http://localhost:8000
npm run dev
```

#### Visit
- **Website:** http://localhost:3000
- **API Docs:** http://localhost:8000/docs

---

## Configuration — The `.env` File (What Each Thing Means)

After copying `.env.example` to `.env`, **you must change these:**

### 🔐 Security (Generate New Ones!)
```bash
# Generate with: python3 -c "import secrets; print(secrets.token_urlsafe(32))"
SECRET_KEY=your-64-char-random-string-here
CSRF_SECRET_KEY=another-64-char-random-string
```

### 🤖 AI Providers (Get Free Keys)
```bash
# Primary (free tier available)
OPENROUTER_API_KEY=sk-or-v1-xxxxxxxxxxxx
OPENROUTER_MODEL=solar-mini4:free

# Backup (optional but recommended)
ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxx
```

### 📧 Email (Your University SMTP)
```bash
SMTP_HOST=smtp.university.edu.in
SMTP_PORT=587
SMTP_USERNAME=noreply@university.edu.in
SMTP_PASSWORD=your-smtp-password
EMAIL_FROM=noreply@university.edu.in
EMAIL_VERIFICATION_DOMAIN_ALLOWLIST=university.edu.in,college.edu.in
```

### 🏫 Your University Info (Shows on Posters & Emails)
```bash
INSTITUTION_NAME="Indian Institute of Technology Delhi"
INSTITUTION_CONTACT_EMAIL=math-dept@iitd.ac.in
INSTITUTION_LOGO_URL=https://your-site.edu/logo.png  # Optional
```

### 🌐 Production Settings
```bash
ENVIRONMENT=production
DEBUG=false
SESSION_COOKIE_SECURE=true        # Must be true with HTTPS
QR_CODE_BASE_URL=https://mathcontest.university.edu/submit
```

---

## First Login & Your First Competition (Step-by-Step)

### 1. Create Admin Account
- Go to `https://your-site/admin/register` (or use superadmin from install script)

### 2. Login
- `https://your-site/admin/login` → email + password

### 3. Dashboard Tour
| Section | What You'll See |
|---------|-----------------|
| **Overview** | Total campaigns, active students, submissions, avg score |
| **Charts** | Daily signups, popular themes, difficulty spread |
| **Sidebar** | Campaigns, Questions, Posters, QR, Analytics, Settings |

### 4. Create First Competition (Click "Create Campaign")
**Step 1 — Basics:** Title, description, target students (e.g., "BTech Year 1")
**Step 2 — Theme:** Pick "Space Exploration" or type custom: *"Cricket World Cup Math"*
**Step 3 — Math:** Select topics (Calculus, Algebra), difficulty 1–10, # questions
**Step 4 — Settings:** Deadline, marks per question, advanced options
→ **Save** → Campaign in **Draft** status

### 5. Generate Questions
1. Open campaign → Click **"Generate Questions"**
2. Wait 10–30 seconds
3. Review each: ✅ **Approve** | ❌ **Reject** | 🔄 **Regenerate**
4. Click **"Approve All"** when satisfied

### 6. Make & Print Poster
1. **Poster Studio** → **"New Poster"**
2. Pick **Challenge Poster** (notice boards) or **Full Worksheet** (exams)
3. Customize colors, add logo → **Export PDF**
4. Print A3/A4 → stick on walls!

### 7. Publish & Share
1. Campaign page → **"Publish"** button
2. **QR Management** → Download PNG/SVG
3. Share QR in WhatsApp, email, print on posters
4. Students scan → start solving!

---

## Daily Operations Cheat Sheet

| Task | Frequency | Where |
|------|-----------|-------|
| Check new submissions | Daily during contest | **Submissions** tab |
| View analytics | Weekly | **Analytics** → Overview |
| Export results | After contest | **Submissions** → Export CSV/PDF |
| Create new competition | As needed | **Create Campaign** button |
| System health check | Monthly | `./deployment/healthcheck.sh` |
| Backup database | Weekly (auto) | `./deployment/backup.sh` |
| Update app | When new version | `./deployment/update.sh` |

---

## Troubleshooting — Common Fixes

| Problem | Quick Check | Likely Fix |
|---------|-------------|------------|
| Students can't open QR link | Can you open `https://your-domain/submit/TOKEN`? | Ask IT to open firewall ports 80/443, or use VPN |
| Emails not sending | `telnet smtp.university.edu.in 587` works? | Use university mail relay, not Gmail (often blocked) |
| PDF poster fails | `pdflatex --version` works? | `sudo apt install texlive-latex-extra texlive-fonts-recommended` |
| AI questions fail | OpenRouter key valid? Internet from server? | Check key at openrouter.ai; system auto-tries Anthropic backup |
| Database error | `sudo systemctl status postgresql` | `sudo systemctl restart postgresql` |
| Forgot admin password | Access to server? | Run SQL to reset hash (see deployment docs) |

---

## Updates & Backups

### Update to Latest Version
```bash
cd /opt/thememath
sudo ./deployment/update.sh
# Pulls code, updates deps, runs migrations, restarts services
```

### Backup Now
```bash
sudo ./deployment/backup.sh
# Creates timestamped backup in /var/backups/thememath/
```

### Restore from Backup
```bash
ls /var/backups/thememath/          # List backups
sudo ./deployment/restore.sh thememath_20241219_143000
```

### Auto-Backup (Add to Crontab)
```bash
sudo crontab -e
# Add: daily 2 AM backup
0 2 * * * /opt/thememath/deployment/backup.sh >> /var/log/thememath-backup.log 2>&1
```

---

## Security Checklist (Do These Before Going Live!)

- [ ] `SECRET_KEY` and `CSRF_SECRET_KEY` = long random strings (64+ chars)
- [ ] `SESSION_COOKIE_SECURE=true` (requires HTTPS)
- [ ] `DEBUG=false` in production
- [ ] HTTPS enabled (get cert: `sudo certbot --nginx`)
- [ ] Database password changed from default
- [ ] API keys NOT in git (they're in `.env` which is gitignored)
- [ ] Firewall only allows 80, 443, 22 (SSH)
- [ ] Fail2ban installed for SSH protection
- [ ] Auto-backups configured

---

## Getting Help

| Issue | Where to Go |
|-------|-------------|
| Installation problems | `deployment/README.md` |
| Bug in the app | [GitHub Issues](https://github.com/dhruvchhabra29/Maths-quiz-solver/issues) |
| Feature request | [GitHub Issues](https://github.com/dhruvchhabra29/Maths-quiz-solver/issues) |
| University IT questions | Your campus IT helpdesk |
| AI not working | Check OpenRouter/Anthropic status pages |

---

## License & Credits

**MIT License** — Free to use, modify, distribute. See [LICENSE](LICENSE).

**Built with amazing open-source tools:**
- FastAPI, Next.js, React, PostgreSQL, SQLAlchemy
- OpenRouter (AI), Anthropic Claude (backup AI)
- SymPy (math validation), KaTeX (math display)
- Tailwind CSS, shadcn/ui (beautiful UI)
- TeX Live (professional PDF output)

---

## A Personal Note

This was built to make university math competitions **fun, easy to organize, and accessible to every student** — no accounts, no apps to install, just scan a QR code and start thinking.

Whether you're a professor wanting to spice up your calculus class, a student council organizing a math fest, or a department head tracking engagement across courses — ThemeMath handles the technical stuff so you can focus on the math.

**Happy puzzling!** 🧩

---

*Built with ☕ for university mathematics education*
=======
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
>>>>>>> dae3aa8 (Complete AI question generation, validation, and submission backends + config hardening)
