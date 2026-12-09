# NutriPulse — AI-Powered Calorie Deficit, Maintenance & Nutrition Tracker

A full-stack **React + Vite + FastAPI + PostgreSQL + TensorFlow/OpenCV** web application for personalized calorie calculation, macronutrient planning, Indian & international food nutrition lookup, AI food image recognition, OpenCV portion estimation, daily food diary tracking, and multi-period dashboard analytics.

---

## Live Deployment (Pending User Account Setup)

- **Live Frontend URL (Vercel):** `<Set after Vercel deployment>`
- **Live Backend API URL (Render):** `<Set after Render Web Service deployment>`
- **Swagger API Documentation:** `<YOUR-RENDER-BACKEND-URL>/docs`
- **ReDoc API Documentation:** `<YOUR-RENDER-BACKEND-URL>/redoc`

---

## Main Features

1. **Authentication & User Profile (Phase 4):** Registration with Argon2 password hashing, JWT authentication (`HttpOnly` cookie + Bearer header + CSRF double-submit protection), mandatory profile completion, password change, and strict user data isolation.
2. **Calorie Calculator (Phase 5):** Mifflin-St Jeor BMR (with clinician/custom BMR support for `Other`), activity-multiplied TDEE, maintenance, moderate safety-bounded deficits, conservative surpluses, weight-goal timeline estimation, and Recharts visualizations.
3. **Nutrition & Water Calculator (Phase 6):** Dynamic protein (`g/kg`), fat (`%`), carbohydrate remainder, fiber, and water (`L` / `mL`) calculations integrated directly with Phase 5 calorie targets, plus custom macro plans and daily water intake logging.
4. **Indian & International Food Database (Phase 7):** 139+ seeded South Indian, North Indian, Rice, Protein, Fruit, Vegetable, Snack, and Beverage items stored per 100 g in PostgreSQL with partial search, category tabs, dynamic gram/serving calculators, and private user favourites.
5. **AI Food Image Recognition (Phase 8):** MobileNetV2 transfer learning pipeline (`backend/ai/`) supporting 20 initial classes, SHA-256 dataset leakage prevention, Pillow/OpenCV image preprocessing (`.jpg`, `.jpeg`, `.png`, `.webp`), top-5 predictions, confidence thresholds, and Phase 7 DB matching.
6. **Portion Size Estimation (Phase 9):** OpenCV multi-cue border/contour segmentation with visual mask overlays, optional reference object calibration (`standard_plate`, `standard_spoon`, `reference_card`), optional depth input (`estimated_depth_cm`), `Mass = Volume × Density` across 14 food groups, Small/Medium/Large presets, and custom gram recalculation.
7. **Food Diary Tracking (Phase 10):** Date selector (blocking future dates), meal categorization (`Breakfast`, `Lunch`, `Evening Snacks` / `Snacks`, `Dinner`), manual & AI scanner sources, immutable nutrition snapshots, gram editing, delete confirmations, and summary charts.
8. **Dashboard & Analytics (Phase 11):** Live summary cards (`Daily Target`, `Consumed`, `Remaining / Excess`), circular calorie progress, macro/fiber progress bars & donut chart, meal-wise bar chart, 7-day weekly analytics (preserving missing days honestly), monthly averages/adherence, weight progress line chart, and paginated recent food activity.

---

## Technology Stack

- **Frontend:** React 19, Vite 8, Tailwind CSS v4, Shadcn-style UI primitives, Lucide React, Recharts, React Router DOM, Axios, Sonner
- **Backend:** Python 3.12, FastAPI, Uvicorn, SQLAlchemy 2, Alembic, Pydantic v2, Argon2 (`passlib`), PyJWT
- **AI / Computer Vision:** TensorFlow / Keras (MobileNetV2), OpenCV (`opencv-python-headless`), Pillow, NumPy, scikit-learn
- **Database:** PostgreSQL (`psycopg[binary]`)

---

## Project Architecture

```text
AI_Calorie_calculator/
├── src/
│   ├── components/         # Reusable UI, charts, modals, ImageUploader, MacroProgress
│   ├── context/            # AuthContext (JWT/CSRF) & AppContext (Diary/Profile state)
│   ├── layouts/            # DashboardLayout (responsive sidebar + navbar)
│   ├── pages/              # Landing, Login, Register, Dashboard, Calculators, Scanner, DB, Diary
│   ├── services/api.js     # Centralized Axios client configured via VITE_API_BASE_URL
│   ├── App.jsx             # Route-level React.lazy code splitting & protected routing
│   └── main.jsx
├── backend/
│   ├── ai/
│   │   ├── models/         # class_names.json, model_config.json (+ food_classifier.keras when trained)
│   │   ├── training/       # dataset_loader.py, train.py, evaluate.py (Colab / local GPU)
│   │   ├── prediction.py   # FoodModelPredictor singleton wrapper
│   │   └── README_TRAINING.md
│   ├── alembic/            # Database schema migrations (0001 -> 0006)
│   ├── app/
│   │   ├── models/         # SQLAlchemy ORM models (User, UserProfile, Food, FoodDiary, NutritionGoal, WeightHistory, CaloriePreference/History)
│   │   ├── routes/         # auth, user, profile, dashboard, analytics, food, diary, weight, nutrition, calorie, scanner
│   │   ├── schemas/        # Pydantic v2 request/response schemas
│   │   ├── services/       # Business logic, calorie/nutrition engines, CV segmentation, AI predictor
│   │   ├── config.py       # Env config, CORS, cookie security & Render PostgreSQL URL normalization
│   │   ├── database.py     # Engine, SessionLocal, get_db, health check
│   │   └── main.py         # FastAPI lifespan, CORS, global exception handler, routers
│   ├── tests/              # Comprehensive pytest suite (Phases 4-12)
│   └── requirements.txt
├── vercel.json             # Vercel SPA routing rewrites & Vite build settings
├── render.yaml             # Render Web Service + Managed PostgreSQL blueprint
├── .env.example            # Frontend env template
└── README.md
```

---

## Local Setup & Installation

### 1. Prerequisites
- **Node.js** 18+ and **npm**
- **Python** 3.12+
- **PostgreSQL** 14+ (local database named `calorie_tracker_db`)

### 2. Backend & PostgreSQL Setup
```powershell
cd d:\AI_Calorie_calculator\backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
Copy-Item .env.example .env
# Edit backend\.env with your PostgreSQL password and strong JWT_SECRET_KEY
.\.venv\Scripts\alembic.exe upgrade head
```

### 3. Frontend Setup
```powershell
cd d:\AI_Calorie_calculator
npm install
Copy-Item .env.example .env
# VITE_API_BASE_URL defaults to http://localhost:8000 for local development
```

### 4. Run Locally
```powershell
# Terminal 1 — FastAPI Backend
backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000

# Terminal 2 — React Vite Frontend
npm run dev
```

### 5. AI Model Training (Optional / External GPU)
Trained `.keras` weights (`~14 MB` for MobileNetV2) are trained separately from FastAPI (e.g. Google Colab T4 GPU) using [README_TRAINING.md](backend/ai/README_TRAINING.md). Place `food_classifier.keras`, `class_names.json`, and `model_config.json` into `backend/ai/models/` and restart FastAPI. Uploaded meal images are temporarily validated in `UPLOAD_DIR` and deleted right after inference.

---

## Environment Variables (No Secrets Committed)

### Backend (`backend/.env` or Render Environment)
- `DATABASE_URL` — PostgreSQL URL (`postgres://` and `postgresql://` are normalized automatically to `postgresql+psycopg://`)
- `JWT_SECRET_KEY` (or `SECRET_KEY`) — Long random cryptographic signing key
- `ENVIRONMENT` — `development` or `production`
- `FRONTEND_URL` — Production Vercel origin (`https://your-app.vercel.app`)
- `CORS_ORIGINS` — Comma-separated explicit origins (never `*` with credentials)
- `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` — Token lifetime in minutes (default `60`)
- `COOKIE_SECURE` / `COOKIE_SAMESITE` — Auto-default to `true` / `none` in `production`

### Frontend (`.env` or Vercel Environment)
- `VITE_API_BASE_URL` — Live Render backend URL (`https://your-api.onrender.com`)

---

## Cloud Deployment Guide (Render + Vercel)

### Step A: Deploy PostgreSQL & FastAPI Backend on Render
1. Push your repository to GitHub (`git push origin main`).
2. In Render Dashboard, create a **PostgreSQL** instance (`calorie_tracker_db`) or apply the [render.yaml](render.yaml) Blueprint.
3. Create a **Web Service** pointing to the GitHub repo:
   - **Root Directory:** `backend`
   - **Build Command:** `pip install -r requirements.txt`
   - **Pre-Deploy Command:** `alembic upgrade head`
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/api/health`
   - **Recommended Instance RAM:** `Standard` (`2 GB` RAM) when deploying the full TensorFlow MobileNetV2 model alongside OpenCV (since Render Free `512 MB` RAM may OOM when importing TensorFlow + loading `.keras` weights; without `.keras` loaded, OpenCV portion estimation runs with much lower memory footprint).
4. Set all backend environment variables in Render (`DATABASE_URL`, `JWT_SECRET_KEY`, `ENVIRONMENT=production`, `FRONTEND_URL=https://<your-vercel-app>.vercel.app`, `CORS_ORIGINS=https://<your-vercel-app>.vercel.app`).

### Step B: Deploy React Frontend on Vercel
1. In Vercel Dashboard, import the GitHub repository:
   - **Framework Preset:** `Vite`
   - **Root Directory:** `./` (repo root)
   - **Install Command:** `npm install`
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
2. Add Environment Variable in Vercel:
   - `VITE_API_BASE_URL=https://<your-render-service>.onrender.com`
3. Deploy (included [vercel.json](vercel.json) handles React Router SPA rewrites on refresh).
4. Copy the live Vercel URL back into Render's `FRONTEND_URL` and `CORS_ORIGINS` environment variables and redeploy Render if needed.

---

## Running Automated Tests

```powershell
# Backend full suite (Auth, Calorie, Nutrition, Foods, AI Scanner, Portion Estimation, Diary, Analytics, Security & Perf)
$env:PYTHONPATH="d:\AI_Calorie_calculator\backend"; backend\.venv\Scripts\python.exe -m pytest backend\tests\ -v

# Frontend lint & production bundle
npm run lint
npm run build
```

---

## Screenshots

*(Add screenshots of your deployed Landing Page, Dashboard Analytics, AI Food Scanner + OpenCV Overlay, and Food Diary after completing public Vercel + Render deployment.)*
