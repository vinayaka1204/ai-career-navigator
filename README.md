# AI Career Navigator

> **AI-Powered Job Recommendation and Resume Analyzer with Real-Time Job Updates and Online Job Applications**

AI Career Navigator is a full-stack career platform built for students, freshers, and experienced professionals. It combines **FastAPI + MongoDB + Celery/Redis** on the backend with **React + TypeScript + Tailwind CSS + Recharts** on the frontend.

No fake jobs or fabricated listings are ever generated. Real job vacancies are pulled directly from permitted public job APIs (**Greenhouse**, **Lever**, **Ashby**, and **Adzuna**), with honest integration status displayed in both the Job Search and Admin dashboards.

---

## Architecture Overview

- **Frontend (`/frontend`)**: React 18, TypeScript, Vite, Tailwind CSS (light/dark mode), Recharts, Lucide Icons, React Router v6 (all **25 pages** implemented).
- **Backend (`/backend`)**: Python FastAPI, Pydantic v2, Motor/PyMongo (17 indexed MongoDB collections), JWT + bcrypt auth, SlowAPI rate limiting, PyMuPDF + python-docx parsing, ReportLab PDF export, scikit-learn TF-IDF semantic similarity, optional OpenAI/Gemini LLM integration.
- **Background Sync**: Celery + Redis beat schedule syncing real job boards every 6 hours, with duplicate fingerprinting and expiration handling.
- **Deployment**: Docker Compose (`docker-compose.yml`), Render blueprint (`backend/render.yaml`), and Vercel config (`frontend/vercel.json`).

---

## MongoDB Collections (17)

1. `users`
2. `candidate_profiles`
3. `resumes`
4. `resume_analysis`
5. `jobs`
6. `job_sources`
7. `job_matches`
8. `saved_jobs`
9. `applications`
10. `interviews`
11. `notifications`
12. `career_roadmaps`
13. `chatbot_history`
14. `cover_letters`
15. `interview_results`
16. `admin_logs`
17. `synchronization_logs`

All indexes and default provider metadata are created automatically on startup in `backend/app/database.py`.

---

## Quick Start (Recommended: Docker Compose)

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Update `SECRET_KEY` and (optionally) `ADZUNA_APP_ID` / `ADZUNA_APP_KEY`, `OPENAI_API_KEY` or `GEMINI_API_KEY`, and SMTP credentials.
   - **Note:** Greenhouse, Lever, and Ashby public boards require **no API key** and sync real live jobs out of the box!
3. Start all services:
   ```bash
   docker compose up --build
   ```
4. Open the app:
   - Frontend: `http://localhost:5173`
   - Backend API Docs (Swagger): `http://localhost:8000/docs`
   - Default Admin (change immediately in `.env`): `admin@aicareernavigator.local` / `ChangeMeAdmin123!`

---

## Local Development Setup (Without Docker)

### Prerequisites
- Python 3.11+
- Node.js 20+
- MongoDB 6+ (local or MongoDB Atlas)
- Redis 7+ (optional unless running Celery background worker/beat)

### Backend
```bash
cd backend
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# macOS/Linux:
# source venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Optional Celery worker & beat scheduler:
```bash
celery -A app.tasks.celery_app.celery_app worker --loglevel=info
celery -A app.tasks.celery_app.celery_app beat --loglevel=info
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Automated Tests
```bash
cd backend
pytest -v
```

---

## Real Job Source Integrations

| Provider | Credentials Required | Notes |
| --- | --- | --- |
| **Greenhouse Job Board API** | No (public boards) | Configured via `GREENHOUSE_BOARDS` |
| **Lever Postings API** | No (public boards) | Configured via `LEVER_BOARDS` |
| **Ashby Public Job Posting API** | No (public boards) | Configured via `ASHBY_BOARDS` |
| **Adzuna API** | Yes (`ADZUNA_APP_ID`, `ADZUNA_APP_KEY`) | Supports India (`in`), US (`us`), UK (`gb`), etc. |

### Application Methods
- **Method A (Direct Application):** Used only when an employer/provider explicitly enables direct submission (`supports_direct_apply = true`).
- **Method B (External Application):** Default for Greenhouse/Lever/Ashby/Adzuna listings — tracks your application locally while sending you directly to the official employer application page. The platform never falsely claims an external application was submitted automatically.

---

## Implemented Pages (25)

1. Landing Page (`/`)
2. Signup (`/signup`)
3. Login (`/login`)
4. Forgot / Reset Password (`/forgot-password`)
5. User Dashboard (`/dashboard`)
6. Profile Management (`/profile`)
7. Resume Upload (`/resumes/upload`)
8. Resume Analysis (`/resumes/analysis`)
9. Resume Improvement & Version Compare (`/resumes/improve`)
10. Job Search (`/jobs`)
11. Job Details (`/jobs/:id`)
12. AI Recommendations (`/recommendations`)
13. Saved Jobs (`/saved-jobs`)
14. Job Application (`/apply/:jobId`)
15. Application Tracker (`/applications`)
16. Career Roadmap (`/career/roadmap`)
17. Skill Gap Analysis (`/career/skill-gap`)
18. AI Career Chatbot (`/chatbot`)
19. Interview Preparation (`/interviews`)
20. Mock Interview with Voice Input (`/mock-interview`)
21. Cover Letter Generator (`/cover-letters`)
22. Job Market Analytics (`/analytics`)
23. Notifications (`/notifications`)
24. Account Settings (`/settings`)
25. Admin Dashboard (`/admin`)

---

## Deployment

### Frontend → Vercel
1. Import the `frontend/` directory as a Vercel project.
2. Set `VITE_API_BASE_URL` to your deployed backend URL (e.g. `https://your-api.onrender.com/api/v1`).
3. `frontend/vercel.json` handles SPA route rewrites automatically.

### Backend → Render
1. Deploy using `backend/render.yaml`.
2. Configure environment variables (`MONGODB_URI` from MongoDB Atlas, `FRONTEND_URL`, `BACKEND_CORS_ORIGINS`, `REDIS_URL`, optional API keys).
3. Set start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.

---

## Disclaimers & Security
- ATS scores are automated structural/keyword indicators and **never guarantee selection**.
- API keys and secrets are loaded exclusively via backend environment variables and are never exposed in frontend code.
- File uploads are restricted to PDF/DOCX and size-limited via `MAX_UPLOAD_SIZE_MB`.
