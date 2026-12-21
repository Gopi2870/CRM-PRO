# CRM Pro — Deployment Guide

## Docker Compose
```powershell
docker compose up --build -d
```

## Render Deployment
- **Backend**: Web Service (`backend/`), Build: `pip install -r requirements.txt`, Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Frontend**: Static Site (`frontend/`), Build: `npm ci && npm run build`, Publish: `dist`
- **Environment Variables**: Set `MONGODB_URI`, `SECRET_KEY`, `CORS_ORIGINS`, and `GEMINI_API_KEY`.
