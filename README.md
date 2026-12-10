# NutriPulse – AI-Powered Calorie Deficit, Maintenance & Nutrition Tracker

[![Frontend - Vercel](https://img.shields.io/badge/Frontend-Vercel-000000?style=flat-square&logo=vercel)](https://ai-calorie-calculator-pink.vercel.app)
[![Backend - Render](https://img.shields.io/badge/Backend-FastAPI%20on%20Render-46E3B7?style=flat-square&logo=render&logoColor=black)](https://calorie-tracker-backend-m1vj.onrender.com/api/health)
[![Database - Supabase PostgreSQL](https://img.shields.io/badge/Database-Supabase%20PostgreSQL-3ECF8E?style=flat-square&logo=supabase&logoColor=black)](https://supabase.com)
[![Tech - React & Python](https://img.shields.io/badge/Stack-React%2019%20%7C%20FastAPI%20%7C%20OpenCV%20%7C%20TensorFlow-10b981?style=flat-square)](#technology-stack)

**NutriPulse** is a full-stack AI nutrition, calorie-deficit, and meal-tracking web application built with **React + Vite**, **FastAPI**, **PostgreSQL (Supabase)**, **OpenCV**, and **MobileNetV2 (TensorFlow/Keras)**. It helps users calculate BMR/TDEE calorie targets, plan daily macronutrients and water intake, search 139+ Indian and international foods, estimate food portions from images, log daily meals, and analyze weekly/monthly nutrition and weight trends.

---

## Live Deployment

| Service | Platform | Region / Notes | Live URL |
|---|---|---|---|
| **Frontend Web App** | Vercel | Global Edge CDN + SPA Rewrites | [https://ai-calorie-calculator-pink.vercel.app](https://ai-calorie-calculator-pink.vercel.app) |
| **Backend REST API** | Render | Python 3.12 Web Service (FastAPI + Uvicorn) | [https://calorie-tracker-backend-m1vj.onrender.com](https://calorie-tracker-backend-m1vj.onrender.com) |
| **API Health Check** | Render | Verifies API + Supabase PostgreSQL status | [https://calorie-tracker-backend-m1vj.onrender.com/api/health](https://calorie-tracker-backend-m1vj.onrender.com/api/health) |
| **Interactive Swagger Docs** | Render | OpenAPI 3.1 interactive API explorer | [https://calorie-tracker-backend-m1vj.onrender.com/docs](https://calorie-tracker-backend-m1vj.onrender.com/docs) |
| **ReDoc Documentation** | Render | Structured API reference | [https://calorie-tracker-backend-m1vj.onrender.com/redoc](https://calorie-tracker-backend-m1vj.onrender.com/redoc) |
| **Database** | Supabase | Managed PostgreSQL (`postgres`, Asia Pacific - Tokyo) | Managed via Session Pooler (SSL) |

---

## Production Architecture

NutriPulse uses a decoupled 3-tier cloud architecture:

```text
┌────────────────────────────────────┐
│  React 19 + Vite + Tailwind UI     │
│  Hosted on Vercel                  │
│  ai-calorie-calculator-pink        │
└─────────────────┬──────────────────┘
                  │ HTTPS (REST JSON + HttpOnly Cookie / CSRF + Bearer JWT)
                  ▼
┌────────────────────────────────────┐
│  FastAPI + SQLAlchemy + Alembic    │
│  Hosted on Render Web Service      │
│  OpenCV Segmentation + MobileNetV2 │
└─────────────────┬──────────────────┘
                  │ SSL PostgreSQL (psycopg v3, Session Pooler)
                  ▼
┌────────────────────────────────────┐
│  PostgreSQL Database (`postgres`)  │
│  Hosted on Supabase                │
│  Region: Asia Pacific (Tokyo)      │
└────────────────────────────────────┘
```

- **Frontend (Vercel):** Serves the production Vite SPA from `https://ai-calorie-calculator-pink.vercel.app` with React Router deep-link rewrites configured in [`vercel.json`](vercel.json) and API requests directed via `VITE_API_BASE_URL`.
- **Backend (Render):** Runs the FastAPI server from the `backend/` root directory (`https://calorie-tracker-backend-m1vj.onrender.com`), handling authentication, calorie/nutrition engines, OpenCV segmentation, MobileNetV2 food inference, and SQLAlchemy queries.
- **Database (Supabase):** Production PostgreSQL is hosted externally on **Supabase** (Region: **Asia Pacific (Tokyo)**, Database: **`postgres`**). Render connects securely over SSL using the **Supabase Session Pooler** `DATABASE_URL` environment variable.

---

## Main Features

| Module | Implemented Capabilities |
|---|---|
| **Authentication & Profiles** | Registration, Argon2 password hashing, JWT authentication (`HttpOnly; Secure; SameSite=None` cookies + CSRF header + Bearer support), mandatory profile onboarding, password change, and user data isolation. |
| **Calorie Calculator** | Mifflin-St Jeor BMR (plus clinician/custom BMR for `Other`), TDEE across 5 activity levels, maintenance calories, safety-bounded deficits, conservative surpluses, and weight-goal duration estimates. |
| **Nutrition & Water Targets** | Dynamic `g/kg` protein, fat percentage, remaining carbohydrate grams, fiber, and water targets tied directly to the active calorie target, plus Balanced/High-Protein/Low-Carb/Custom macro distributions and daily water logging. |
| **Indian Food Database** | 139+ seeded foods across South Indian, North Indian, Rice, Protein, Fruits, Vegetables, Snacks, and Beverages stored per 100 g with partial search, category tabs, dynamic gram scaling, and private user favourites. |
| **AI Food Image Recognition** | Separate MobileNetV2 training/evaluation pipeline (`backend/ai/`) supporting 20 food classes, SHA-256 split leakage checks, Pillow/OpenCV preprocessing (`.jpg`, `.jpeg`, `.png`, `.webp`), top-5 predictions, confidence thresholds, and DB lookup. |
| **Portion Size Estimation** | OpenCV multi-cue border & contour segmentation with optional overlay visualization, reference object scale calibration (`standard_plate`, `standard_spoon`, `reference_card`), optional depth input, `Mass = Volume × Density` across 14 food groups, Small/Medium/Large presets, and manual gram correction. |
| **Daily Food Diary** | Date selector (blocking future dates), meal categorization (`Breakfast`, `Lunch`, `Evening Snacks` / `Snacks`, `Dinner`), manual & AI scanner source tracking, immutable historical nutrient snapshots, inline gram/meal edits, delete confirmation, and Recharts visualizations. |
| **Dashboard & Analytics** | Live summary cards, circular calorie progress, macro/fiber progress bars & donut chart, meal-wise calorie distribution, 7-day weekly analytics (honestly distinguishing missing days from `0 kcal`), monthly recorded-day averages/adherence, weight progress chart, and paginated recent activity. |

---

## Technology Stack

- **Frontend:** React 19, Vite 8, Tailwind CSS v4, Shadcn-style UI components, Lucide React, Recharts, React Router DOM, Axios, Sonner
- **Backend:** Python 3.12, FastAPI, Uvicorn, SQLAlchemy 2, Alembic, Pydantic v2, Passlib (Argon2), PyJWT
- **Database:** PostgreSQL hosted on **Supabase** (local development supported via local PostgreSQL), `psycopg[binary]`
- **AI / Computer Vision:** TensorFlow / Keras (MobileNetV2), OpenCV (`opencv-python-headless`), Pillow, NumPy, scikit-learn
- **Cloud Hosting:** Vercel (Frontend), Render (Backend Web Service), Supabase (Managed PostgreSQL)

---

## Repository Structure

```text
AI_Calorie_calculator/
├── src/
│   ├── components/         # Reusable UI primitives, Recharts graphs, modals, ImageUploader
│   ├── context/            # AuthContext (JWT/CSRF state) & AppContext (Diary/Profile state)
│   ├── layouts/            # DashboardLayout (responsive sidebar & navbar)
│   ├── pages/              # Landing, Login, Register, Dashboard, Calculators, Scanner, DB, Diary
│   ├── services/api.js     # Centralized Axios client configured via VITE_API_BASE_URL
│   └── App.jsx             # React Router routes with React.lazy code splitting
├── backend/
│   ├── ai/
│   │   ├── models/         # class_names.json, model_config.json (+ optional food_classifier.keras)
│   │   ├── training/       # dataset_loader.py, train.py, evaluate.py (Colab / local GPU)
│   │   ├── prediction.py   # FoodModelPredictor singleton wrapper
│   │   └── README_TRAINING.md
│   ├── alembic/            # Schema migration scripts (0001 -> 0006)
│   ├── app/
│   │   ├── models/         # User, UserProfile, Food, FavoriteFood, FoodDiary, NutritionGoal, WeightHistory, CaloriePreference/History
│   │   ├── routes/         # auth, user, profile, dashboard, analytics, food, diary, weight, nutrition, calorie, scanner
│   │   ├── schemas/        # Pydantic v2 validation & response models
│   │   ├── services/       # Business logic, calorie/nutrition engines, CV portion estimation, AI inference
│   │   ├── config.py       # Env loading, CORS, cookie security & postgres:// URL normalization
│   │   ├── database.py     # SQLAlchemy engine, SSL enforcement, SessionLocal, get_db, health check
│   │   └── main.py         # FastAPI lifespan, CORS middleware, exception handler, routers
│   ├── tests/              # Automated pytest suite (Phases 4-12)
│   ├── .env.example        # Backend environment variable template (placeholders only)
│   └── requirements.txt
├── .env.example            # Frontend environment variable template
├── .gitignore              # Excludes .env, .venv, __pycache__, *.dump, *.sql, temp DBs
├── render.yaml             # Render Web Service blueprint (connects to external Supabase DATABASE_URL)
├── vercel.json             # Vercel Vite build & React Router SPA rewrites
└── README.md
```

---

## Production Database Architecture (Supabase + SQLAlchemy + Alembic)

- **Supabase PostgreSQL:** All production application data (`users`, `user_profiles`, `foods`, `favorite_foods`, `food_diary`, `nutrition_goals`, `nutrition_history`, `water_logs`, `weight_history`, `calorie_preferences`, `calorie_history`) is stored in **Supabase PostgreSQL** (`postgres` database, **Asia Pacific (Tokyo)** region).
- **Session Pooler Connection:** The Render backend connects through the **Supabase Session Pooler** (`port 5432`) so FastAPI's persistent SQLAlchemy pool and Alembic migrations work reliably over IPv4 with **SSL enforced** (`sslmode=require` via both `DATABASE_URL` and `backend/app/database.py`).
- **Driver Normalization:** [`backend/app/config.py`](backend/app/config.py) automatically converts `postgres://` or `postgresql://` connection strings into `postgresql+psycopg://` for SQLAlchemy + `psycopg[binary]` and shares the exact same `DATABASE_URL` with [`backend/alembic/env.py`](backend/alembic/env.py).
- **Schema Migrations:** All schema updates are strictly version-controlled with **Alembic** (`backend/alembic/versions/0001` through `0006`), never created ad hoc in production with `create_all`.

### Configure `DATABASE_URL` Securely
Never place real database credentials in code, `alembic.ini`, `render.yaml`, or `README.md`:
- Store the production Supabase Session Pooler connection string **only** inside **Render → Environment → Environment Variables** as `DATABASE_URL`:
  ```text
  DATABASE_URL=postgresql+psycopg://postgres.<PROJECT_REF>:<URL_ENCODED_PASSWORD>@aws-0-ap-northeast-1.pooler.supabase.com:5432/postgres?sslmode=require
  ```
- Store local development credentials **only** inside `backend/.env` (which is ignored by `.gitignore`).

---

## Completed Migration Guide: Render PostgreSQL → Supabase

To preserve all historical users, profiles, food logs, nutrition goals, and weight records when transitioning from Render's managed PostgreSQL to **Supabase PostgreSQL (Tokyo)**, the following zero-data-loss workflow was used:

### 1. Backup Source Database (`pg_dump`)
Export a custom-format archive (`.dump`) without role/ACL locks so it restores cleanly into Supabase's `postgres` database:
```bash
pg_dump -Fc --no-owner --no-acl -f render_backup.dump "$SOURCE_RENDER_DATABASE_URL"
```

### 2. Restore Backup into Supabase (`pg_restore`)
Restore the archive into the Supabase database using the **Supabase Session Pooler** URI:
```bash
pg_restore --no-owner --no-acl -d "$SUPABASE_SESSION_POOLER_URL" render_backup.dump
```
*(Delete `render_backup.dump` afterward or keep it locally outside Git — `*.dump` and `render_backup.dump` are excluded in `.gitignore`.)*

### 3. Verify Restored Tables & Alembic Version
Connect with `psql` or run Alembic against the target URL to confirm all tables, records, and migration revision history match:
```bash
psql "$SUPABASE_SESSION_POOLER_URL" -c "\dt"
psql "$SUPABASE_SESSION_POOLER_URL" -c "SELECT version_num FROM alembic_version;"
```
From `backend/`:
```powershell
.\.venv\Scripts\alembic.exe current
# Expected head: 0006_phase10_food_diary (head)
```

### 4. Update Render Environment & Verify Live Endpoints
1. In **Render Dashboard → `calorie-tracker-backend-m1vj` → Environment**, replace `DATABASE_URL` with the **Supabase Session Pooler** connection string and redeploy.
2. Verify `/api/health`:
   ```bash
   curl https://calorie-tracker-backend-m1vj.onrender.com/api/health
   # Expected: {"status":"healthy","environment":"production","backend":"FastAPI","database":"connected",...}
   ```
3. Verify existing user login (`POST /api/auth/login`), food search (`GET /api/foods/search?q=Idli`), food diary entries (`GET /api/diary`), and dashboard summaries (`GET /api/dashboard/summary`) persist seamlessly against Supabase.

---

## Database Backup & Restore Commands (Ongoing Maintenance)

Create a portable backup anytime using environment variables:
```bash
# Create compressed backup (ignored by .gitignore)
pg_dump -Fc --no-owner --no-acl -f nutripulse_backup.dump "$DATABASE_URL"

# Restore into a fresh PostgreSQL target
pg_restore --no-owner --no-acl -d "$TARGET_DATABASE_URL" nutripulse_backup.dump
```

---

## Local Installation & Running Instructions

### 1. Prerequisites
- **Node.js** 18+ and **npm**
- **Python** 3.12+
- **PostgreSQL** 14+ (local database `calorie_tracker_db`, or a dev Supabase project)

### 2. Backend Setup (`backend/`)
```powershell
cd d:\AI_Calorie_calculator\backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
Copy-Item .env.example .env
# Edit backend\.env with your local PostgreSQL DATABASE_URL and JWT_SECRET_KEY
```

Run Alembic migrations to initialize tables and verify current head:
```powershell
cd d:\AI_Calorie_calculator\backend
.\.venv\Scripts\alembic.exe upgrade head
```

Start the FastAPI backend locally:
```powershell
cd d:\AI_Calorie_calculator
backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

### 3. Frontend Setup (Root)
```powershell
cd d:\AI_Calorie_calculator
npm install
Copy-Item .env.example .env
# .env defaults VITE_API_BASE_URL=http://localhost:8000 for local development
npm run dev
```

### 4. AI Model Setup (Optional / External GPU)
Model training stays decoupled from FastAPI. Follow [`backend/ai/README_TRAINING.md`](backend/ai/README_TRAINING.md) on **Google Colab (T4 GPU)** or a local GPU, then place `food_classifier.keras`, `class_names.json`, and `model_config.json` into `backend/ai/models/`. Without `.keras` weights, FastAPI skips importing TensorFlow to conserve RAM while OpenCV portion estimation and manual food logging remain active. Uploaded food photos are processed transiently and deleted immediately in a `finally` block.

---

## Environment Variables (Placeholders Only)

### Backend (`backend/.env` locally / Render Environment in Production)

| Variable | Local Example | Production Setting (Render) |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg://postgres:YOUR_PASS@localhost:5432/calorie_tracker_db` | Supabase Session Pooler URI with `?sslmode=require` |
| `JWT_SECRET_KEY` | Random 32+ char string | Generated/stored privately in Render |
| `ENVIRONMENT` | `development` | `production` |
| `FRONTEND_URL` | `http://localhost:5173` | `https://ai-calorie-calculator-pink.vercel.app` |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | `https://ai-calorie-calculator-pink.vercel.app` |
| `COOKIE_SECURE` | `false` | `true` |
| `COOKIE_SAMESITE` | `lax` | `none` |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | `60` |

### Frontend (`.env` locally / Vercel Environment in Production)

| Variable | Local Example | Production Setting (Vercel) |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000` | `https://calorie-tracker-backend-m1vj.onrender.com` |

---

## Cloud Deployment Overview (Current Architecture)

- **Backend on Render:** Uses [`render.yaml`](render.yaml) (`rootDir: backend`, `buildCommand: pip install -r requirements.txt`, `preDeployCommand: alembic upgrade head`, `startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT`, `healthCheckPath: /api/health`). Note that **no Render PostgreSQL database is created** — Render connects directly to your external **Supabase PostgreSQL** instance via `DATABASE_URL`.
- **Frontend on Vercel:** Uses [`vercel.json`](vercel.json) (`npm install`, `npm run build`, output directory `dist`, SPA rewrites `/(.*) -> /index.html`) with `VITE_API_BASE_URL` pointing to `https://calorie-tracker-backend-m1vj.onrender.com`.

---

## API Documentation

Explore and test all endpoints directly via FastAPI's auto-generated docs:
- **Swagger UI:** [https://calorie-tracker-backend-m1vj.onrender.com/docs](https://calorie-tracker-backend-m1vj.onrender.com/docs)
- **ReDoc:** [https://calorie-tracker-backend-m1vj.onrender.com/redoc](https://calorie-tracker-backend-m1vj.onrender.com/redoc)
- **Local Swagger UI:** `http://127.0.0.1:8000/docs`

Key route groups: `/api/auth/*`, `/api/profile/*`, `/api/calorie/*`, `/api/nutrition/*`, `/api/foods/*`, `/api/scanner/*`, `/api/diary/*`, `/api/dashboard/*`, `/api/analytics/*`, `/api/weight/*`, `/api/health`.

---

## Security Practices

- **No Secrets in GitHub:** `.env`, `backend/.env`, `*.dump`, `*.sql`, `.venv/`, and temporary database files are ignored via [`.gitignore`](.gitignore). Never commit database URIs, JWT secrets, or API tokens.
- **Credential Hygiene:** Passwords are hashed using **Argon2** (`passlib`); JWT tokens are signed via `JWT_SECRET_KEY` and delivered using `HttpOnly`, `Secure`, `SameSite=None` cookies in production alongside double-submit `X-CSRF-Token` validation.
- **Database & Upload Safety:** SQLAlchemy ORM parameterized queries protect against SQL injection, CORS rejects wildcard `*` origins when credentials are enabled, production `500` handlers hide internal tracebacks, and uploaded meal images are validated by MIME type, size (`<= 5 MB`), and dimensions before temporary deletion.

---

## Running Automated Tests & Checks

```powershell
# Backend test suite (Auth, Calorie, Nutrition, Foods, AI Scanner, Portion, Diary, Analytics, Security & Perf)
$env:PYTHONPATH="d:\AI_Calorie_calculator\backend"
backend\.venv\Scripts\python.exe -m pytest backend\tests\ -v

# Frontend lint and production Vite build
npm run lint
npm run build
```
