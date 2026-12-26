# AAU Campus Q&A Forum with Reputation

Pilot academic Q&A, reputation, procedure verification, bilingual search, moderation, analytics, and student support platform for the **School of Information Science, Addis Ababa University**.

- **Backend:** Django 5.2 + Django REST Framework (`backend/`)
- **Frontend:** Next.js 15 App Router PWA (`frontend/`), bilingual English / አማርኛ, warm-canvas editorial design system
- **Database:** PostgreSQL 16+ (tested on **19.0**) with `pgvector`, `pg_trgm`, and `pgcrypto` (`sql/`)

---

## Project Structure

```text
├── sql/
│   ├── 001_schema.sql          # Full 27-table PostgreSQL DDL (ENUMs, constraints, 13 indexes)
│   ├── 002_seed.sql            # Pilot seed data (IS department, 8 courses, 10 tags)
│   └── pilot_faqs_100.csv      # 109 bilingual (EN + አማርኛ) School of IS pilot FAQs
├── scripts/
│   ├── backup_db.ps1           # Windows compressed custom-format pg_dump backup (NFR-14)
│   ├── restore_db.ps1          # Windows pg_restore with -VerifyOnly & confirmation prompt
│   └── backup_db.sh            # POSIX bash backup script for Linux deployments
├── backend/
│   ├── config/                 # settings (hardened headers), urls, wsgi, asgi
│   ├── apps/core/              # Department, Course, Tag, AuditLog, /health/, seed_pilot
│   ├── apps/accounts/          # @aau.edu.et OTP auth, Argon2, RBAC, preferences, seed_admin
│   ├── apps/qa/                # Questions, answers, revisions, anonymous mode, uploads
│   ├── apps/reputation/        # Atomic voting, +200/day cap, ranking, verification/expiry
│   ├── apps/search/            # Amharic homophone normalizer, FTS+trigram+pgvector hybrid search
│   ├── apps/community/         # Notices, flags, rollback, CSV export, anti-abuse, notifications, Telegram fallback
│   ├── apps/admin_tools/       # CSV FAQ bulk import (FRM-08) & analytics/health (RPT-05)
│   ├── apps/campus_extras/     # Experiences, resources, guided forms, deadlines, prereq planner
│   └── run_all_tests.py        # Unified runner for Phases 1–9 + performance benchmarks
└── frontend/                   # Next.js 15 PWA (22 routes, 104–117 kB First Load JS)
```

---

## Quick Start (Windows PowerShell)

### 1. Database Setup (pgAdmin 4)
1. Create database **`campus_qa`** with **UTF-8** encoding.
2. Run `sql/001_schema.sql` and then `sql/002_seed.sql` inside Query Tool.

### 2. Backend Setup & Seeding
```powershell
cd "C:\Users\kaleab\Pictures\SAD Implementation\backend"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env with your PostgreSQL password for DB_PASSWORD

python manage.py seed_pilot
python manage.py seed_admin
python manage.py seed_pilot_faqs   # Idempotently imports 109 bilingual FAQs
python manage.py seed_phase8       # Form templates, prerequisite DAG, deadlines, experiences
python manage.py runserver
```

### 3. Frontend Setup
```powershell
cd "C:\Users\kaleab\Pictures\SAD Implementation\frontend"
Copy-Item .env.example .env.local
npm install
npm run dev
```

Open `http://localhost:3000`. Seeded local admin account: `admin@aau.edu.et` / `AdminPass123` (change in production!).

---

## Key Frontend Routes (22 Total)

- **Core Q&A & Search:** `/` · `/questions` · `/questions/ask` · `/questions/[id]`
- **Accounts & Profile:** `/register` · `/login` · `/profile` · `/settings` · `/notifications`
- **Notices & Academic Hub:** `/notices` · `/hub` · `/experiences` · `/resources` · `/forms` · `/forms/verify/[ref]` · `/deadlines` · `/planner`
- **Admin Console:** `/admin/users` · `/admin/moderation` · `/admin/analytics` · `/admin/import`

---

## Automated Tests & Benchmarks

```powershell
cd "C:\Users\kaleab\Pictures\SAD Implementation\backend"
.\.venv\Scripts\python.exe run_all_tests.py
```

Frontend verification:
```powershell
cd "C:\Users\kaleab\Pictures\SAD Implementation\frontend"
npx tsc --noEmit
npm run build
```

---

## Backups & Restore (NFR-14)

```powershell
# Create compressed custom-format dump in backups\ (retains 14 days)
.\scripts\backup_db.ps1

# Verify archive table of contents without overwriting DB
.\scripts\restore_db.ps1 -DumpFile .\backups\campus_qa_YYYYMMDD_HHMMSS.dump -VerifyOnly

# Restore (prompts to type RESTORE)
.\scripts\restore_db.ps1 -DumpFile .\backups\campus_qa_YYYYMMDD_HHMMSS.dump
```

Linux/cron equivalent: `scripts/backup_db.sh`.

---

## Production Hardening Checklist
- Set `DJANGO_DEBUG=False`, strong unique `DJANGO_SECRET_KEY`, explicit `DJANGO_ALLOWED_HOSTS`, and `CORS_ALLOWED_ORIGINS`.
- Enable HTTPS and set `DJANGO_COOKIE_SECURE=True` and `DJANGO_SECURE_SSL_REDIRECT=True`.
- Configure SMTP (`EMAIL_BACKEND`, `EMAIL_HOST`, etc.) for live `@aau.edu.et` OTP emails.
- Optionally set `TELEGRAM_BOT_TOKEN` (alerts gracefully fall back to in-app notifications when unset, `NFR-20`).
- Optionally install `sentence-transformers` for CPU 384-dim multilingual semantic search (`python manage.py reindex_questions`).
- Schedule `python manage.py dispatch_reminders` and `scripts/backup_db.ps1` / `backup_db.sh` via Task Scheduler or cron.

---

## Phased Roadmap (Complete)
- [x] **Phase 1:** Foundation, 27-table PostgreSQL DDL, DRF API shell, Next.js PWA + design tokens
- [x] **Phase 2:** Accounts, `@aau.edu.et` OTP auth, RBAC & User Preferences
- [x] **Phase 3:** Core Q&A Engine (questions, answers, revisions, tags, anonymous mode)
- [x] **Phase 4:** Voting, Time-Decayed Ranking, Reputation (+200/day cap) & Answer Verification
- [x] **Phase 5:** Bilingual Search (Amharic normalization, `pg_trgm`) & Semantic Duplicate Detection (`pgvector`)
- [x] **Phase 6:** Official Notices, Moderation/Rollback, Anti-Abuse, In-App Notifications & Telegram Fallback
- [x] **Phase 7:** CSV FAQ Bulk Import (109 bilingual FAQs) & Analytics / System Health Dashboard
- [x] **Phase 8:** Experience Memory Bank, Course Resources, Guided Forms/UUID, Deadlines & Prerequisite Planner
- [x] **Phase 9:** Hardening, Automated Tests, Performance Benchmarks & Backup/Restore Scripts
