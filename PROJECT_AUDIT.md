# CRM Pro — Project Audit

## 1. Technology Stack
- **Frontend**: React 18, TypeScript, Vite 6, Tailwind CSS v4, React Router v7, Axios, Lucide React, Recharts.
- **Backend**: Python, FastAPI, Pydantic v2, PyMongo, python-jose (JWT), passlib (bcrypt), google-genai, slowapi.
- **Database**: MongoDB (with `mongomock` for unit tests).
- **Infrastructure**: Docker, Docker Compose.

## 2. Completed & Verified
- Frontend builds cleanly (`npm run build` / `tsc -b && vite build` passes with 0 errors).
- 12-page React UI: Overview, Business Discovery, Lead Database, AI Calling, Calling Campaigns, Call History, Call Recordings, AI Reports, Follow-ups, Analytics & AI, Employees, Settings.
- FastAPI backend routers: `auth`, `customers`, `leads`, `deals`, `tasks`, `employees`, `activities`, `tickets`, `analytics`, `ai`, `notifications`, `settings`, `discovery`, `compliance`, `calling`, `campaigns`, `reports`.
- Error handling across all frontend pages.

## 3. Incomplete / Blocked Locally
- **Python runtime**: Not installed/accessible in local PATH (`python` / `py` unavailable), so `pytest -v` and `uvicorn` have not been executed locally.
- **MongoDB / Docker**: Not installed in local PATH.
- **GitHub CLI (`gh`)**: Config access denied in sandbox (`C:\Users\Asus\AppData\Roaming\GitHub CLI\config.yml`).
- **External APIs**: `GEMINI_API_KEY`, telephony provider (Twilio/Exotel), and business directory API keys require configuration in `backend/.env`.
