# NutriPulse – AI-Powered Calorie Deficit, Maintenance & Nutrition Tracker

[![Frontend - Vercel](https://img.shields.io/badge/Frontend-Vercel-000000?style=flat-square&logo=vercel)](https://ai-calorie-calculator-pink.vercel.app)
[![Backend - Render](https://img.shields.io/badge/Backend-FastAPI%20on%20Render-46E3B7?style=flat-square&logo=render&logoColor=black)](https://calorie-tracker-backend-m1vj.onrender.com/api/health)
[![Database - Supabase PostgreSQL](https://img.shields.io/badge/Database-Supabase%20PostgreSQL-3ECF8E?style=flat-square&logo=supabase&logoColor=black)](https://supabase.com)
[![Tech - React & Python](https://img.shields.io/badge/Stack-React%2019%20%7C%20FastAPI%20%7C%20OpenCV%20%7C%20TensorFlow-10b981?style=flat-square)](#technology-stack)

**NutriPulse** is a full-stack AI nutrition, calorie-deficit, and meal-tracking web application built with **React + Vite**, **FastAPI**, **PostgreSQL (Supabase)**, **OpenCV**, and **MobileNetV2 (TensorFlow/Keras)**. It helps users calculate BMR/TDEE calorie targets, plan daily macronutrients and water intake, search 139+ Indian and international foods, estimate food portions from images, log daily meals, and analyze weekly/monthly nutrition and weight trends.

---

## Live Demo & Production Links

| Service | Platform | Region / Notes | Live URL |
|---|---|---|---|
| **Frontend Web App** | Vercel | Global Edge CDN + SPA Rewrites | [https://ai-calorie-calculator-pink.vercel.app](https://ai-calorie-calculator-pink.vercel.app) |
| **Backend REST API** | Render | Python 3.12 Web Service (FastAPI + Uvicorn) | [https://calorie-tracker-backend-m1vj.onrender.com](https://calorie-tracker-backend-m1vj.onrender.com) |
| **API Health Check** | Render | Verifies API + Supabase PostgreSQL status | [https://calorie-tracker-backend-m1vj.onrender.com/api/health](https://calorie-tracker-backend-m1vj.onrender.com/api/health) |
| **Interactive Swagger Docs** | Render | OpenAPI 3.1 interactive API explorer | [https://calorie-tracker-backend-m1vj.onrender.com/docs](https://calorie-tracker-backend-m1vj.onrender.com/docs) |
| **ReDoc Documentation** | Render | Structured API reference | [https://calorie-tracker-backend-m1vj.onrender.com/redoc](https://calorie-tracker-backend-m1vj.onrender.com/redoc) |
| **Database** | Supabase | `postgres`, Asia Pacific (Tokyo); Session Pooler (SSL) | [Supabase](https://supabase.com) |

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

- **Supabase PostgreSQL:** Production uses the `postgres` database in the **Asia Pacific (Tokyo)** region. The schema contains 11 application tables (`users`, `user_profiles`, `foods`, `favorite_foods`, `food_diary`, `nutrition_goals`, `nutrition_history`, `water_logs`, `weight_history`, `calorie_preferences`, and `calorie_history`), plus Alembic's `alembic_version` table.
- **Session Pooler Connection:** The Render backend connects through the **Supabase Session Pooler** (`port 5432`) so FastAPI's persistent SQLAlchemy pool and Alembic migrations work reliably over IPv4 with **SSL enforced** (`sslmode=require` via both `DATABASE_URL` and `backend/app/database.py`).
- **Driver Normalization:** [`backend/app/config.py`](backend/app/config.py) normalizes supported PostgreSQL URL schemes to SQLAlchemy's `postgresql+psycopg` driver for `psycopg[binary]`. [`backend/alembic/env.py`](backend/alembic/env.py) imports the same environment-derived URL used by FastAPI.
- **Schema Migrations:** All schema updates are strictly version-controlled with **Alembic** (`backend/alembic/versions/0001` through `0006`), never created ad hoc in production with `create_all`.

### Configure `DATABASE_URL` Securely
Never place database credentials or connection strings in source code, `alembic.ini`, `render.yaml`, documentation, logs, or screenshots. Set `DATABASE_URL` as a private environment variable in the Render dashboard for production and in the ignored `backend/.env` file for local development. Use the Supabase Session Pooler value, enable SSL, and URL-encode reserved characters in a password before configuring it. The application normalizes the URL for the existing psycopg driver.

---

## Completed Database Migration: Render PostgreSQL → Supabase PostgreSQL

The production database migration from the former Render PostgreSQL database to **Supabase PostgreSQL (Tokyo)** has been **completed and successfully verified**. Verification covered the expected 12 tables (11 application tables plus `alembic_version`), migrated data using aggregate record counts, Alembic revision `0006_phase10_food_diary`, existing-account login, food search, food diary access, and the production health endpoint. No personal records or credentials are included here.

The following commands document the backup/restore procedure used. They use environment variable names rather than embedding connection strings. Supply those values privately in your shell or a secure password manager; do not paste them into source files or commit them.

### 1. Back up the source database

Run `pg_dump` from a machine with PostgreSQL client tools installed and access to the source database. Custom format preserves a portable archive; `--no-owner` and `--no-acl` avoid restoring source-specific role and permission metadata.
```bash
pg_dump --format=custom --no-owner --no-acl \
  --file=render_backup.dump "$SOURCE_DATABASE_URL"
```

Keep database archives in a secure, access-restricted location. The existing `render_backup.dump` is ignored by Git; do not add it to a commit or publish it.

### 2. Restore into Supabase PostgreSQL

Confirm the target is the intended Supabase `postgres` database, then restore through the Supabase Session Pooler:
```bash
pg_restore --verbose --no-owner --no-acl \
  --dbname="$TARGET_DATABASE_URL" render_backup.dump
```

### 3. Verify schema, migrated records, and migration revision

List the expected tables in the `public` schema; there should be 12 entries:
```bash
psql "$TARGET_DATABASE_URL" -c "\dt public.*"
```

The expected tables are `alembic_version`, `calorie_history`, `calorie_preferences`, `favorite_foods`, `food_diary`, `foods`, `nutrition_goals`, `nutrition_history`, `user_profiles`, `users`, `water_logs`, and `weight_history`. Compare aggregate row counts for the application tables between source and target; do not select or publish personal user data.

Verify the database revision directly:
```bash
psql "$TARGET_DATABASE_URL" -c "SELECT version_num FROM alembic_version;"
```

It should report `0006_phase10_food_diary`. You can also run Alembic from the `backend/` directory, with `DATABASE_URL` set to the target in your private environment:
```powershell
.\.venv\Scripts\alembic.exe current
```

### 4. Configure the existing Render service and smoke-test

1. In **Render Dashboard → `calorie-tracker-backend-m1vj` → Environment**, set the existing `DATABASE_URL` variable to the Supabase Session Pooler value and redeploy the existing backend service. Do not create a new Render PostgreSQL database.
2. Check the production health endpoint:
   ```bash
   curl https://calorie-tracker-backend-m1vj.onrender.com/api/health
   ```
   The response should show a healthy API and a connected database.
3. Use the deployed application to verify that an existing account can log in, food search returns results, and food diary entries are available. These checks were completed successfully after migration.

---

## Database Backup & Restore Commands (Ongoing Maintenance)

For a future backup or restore, first set the relevant environment variable securely in your shell. Avoid putting a database URL directly in a command that may be saved to shell history.
```bash
pg_dump --format=custom --no-owner --no-acl \
  --file=nutripulse_backup.dump "$DATABASE_URL"

# Restore only to a deliberately selected target database
pg_restore --verbose --no-owner --no-acl \
  --dbname="$TARGET_DATABASE_URL" nutripulse_backup.dump
```
Backups can contain personal data. Store them securely, restrict access, and never commit or upload them to a public repository.

---

## Local Installation & Running Instructions

### 1. Prerequisites
- **Node.js** 20.19+ or 22.12+ and **npm** (required by the Vite version in this project)
- **Python** 3.12+
- **PostgreSQL** 14+ (local database `calorie_tracker_db`, or a dev Supabase project)
- PostgreSQL client tools (`psql`, `pg_dump`, and `pg_restore`) for database setup and backup tasks

### 2. Backend Setup (`backend/`)
```powershell
cd .\backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Edit .env and set DATABASE_URL and a private JWT_SECRET_KEY
```

Create a local database named `calorie_tracker_db` using your local PostgreSQL tools (for example, `createdb calorie_tracker_db`), then run the migrations:
```powershell
.\.venv\Scripts\alembic.exe upgrade head
```

Run the API from the repository root in a second terminal:
```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```
The backend seeds its food catalogue at startup. Local API documentation is available at `http://127.0.0.1:8000/docs`.

### 3. Frontend Setup (Root)
```powershell
# Run these commands from the repository root in a separate terminal.
npm install
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
npm run dev
```
The root `.env.example` points the frontend to the local API. Keep the Vercel production API URL in Vercel's environment settings, not in a local secrets file.

### 4. AI Model Setup (Optional / External GPU)
Model training stays decoupled from FastAPI. Follow [`backend/ai/README_TRAINING.md`](backend/ai/README_TRAINING.md) on **Google Colab (T4 GPU)** or a local GPU, then place `food_classifier.keras`, `class_names.json`, and `model_config.json` into `backend/ai/models/`. Without `.keras` weights, FastAPI skips importing TensorFlow to conserve RAM while OpenCV portion estimation and manual food logging remain active. Uploaded food photos are processed transiently and deleted immediately in a `finally` block.

---

## Environment Variables (Placeholders Only)

### Backend (`backend/.env` locally / Render Environment in Production)

| Variable | Local Example | Production Setting (Render) |
|---|---|---|
| `DATABASE_URL` | Configure for your local PostgreSQL database; keep credentials private | Supabase Session Pooler value with SSL required; configure privately in Render |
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

## Deployment Instructions

The production deployment is already live. These steps describe how to redeploy the existing services without creating a replacement database or changing their public URLs.

### Frontend: Vercel

1. Import the repository into the existing Vercel project and select the `main` branch.
2. Use the repository root, `npm install`, `npm run build`, and `dist` as the output directory. [`vercel.json`](vercel.json) already configures the Vite build and SPA rewrites.
3. Set `VITE_API_BASE_URL` in the Vercel project environment to the existing Render backend base URL. Set it for the intended deployment environments, then redeploy.
4. Confirm the application loads at [https://ai-calorie-calculator-pink.vercel.app](https://ai-calorie-calculator-pink.vercel.app) and can reach the API.

### Backend: Render

1. Keep using the existing `calorie-tracker-backend-m1vj` web service and its current public URL.
2. The [`render.yaml`](render.yaml) blueprint defines the backend root directory (`backend`), existing build command, Alembic pre-deploy migration, start command, and `/api/health` check. Do not add a Render PostgreSQL database.
3. Configure `DATABASE_URL` privately in the Render dashboard to use the Supabase Session Pooler. Configure the JWT secret and frontend/CORS settings there as well.
4. Deploy the service and check [the production health endpoint](https://calorie-tracker-backend-m1vj.onrender.com/api/health).

### Database: Supabase

The existing production database is Supabase PostgreSQL, database `postgres`, in Asia Pacific (Tokyo). Render receives its database setting externally; do not put credentials in the Blueprint or repository. Database schema changes must be reviewed and applied through Alembic migrations.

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
$env:PYTHONPATH = (Resolve-Path .\backend).Path
.\backend\.venv\Scripts\python.exe -m pytest .\backend\tests -v

# Frontend lint and production Vite build
npm run lint
npm run build
```
