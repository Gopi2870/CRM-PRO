# CRM Pro — System Architecture

## 1. High-Level Architecture
- **Frontend**: React 18 + TypeScript + Vite 6 + Tailwind CSS v4 (`frontend/src/`)
- **Backend**: FastAPI + Pydantic v2 + PyMongo (`backend/app/`)
- **Database**: MongoDB (`crm_pro`) with organization-level tenant isolation (`organization_id` on all tenant collections)
- **AI**: Google Gemini (`backend/app/services/ai_service.py`)
- **Telephony & Discovery**: Provider-independent adapter interfaces (`telephony_service.py`, `discovery_service.py`)

## 2. Backend Routers (`/api/v1`)
- `/auth`: Registration, login, JWT access + refresh token rotation, invitations, password reset
- `/customers`, `/leads`, `/deals`, `/tasks`, `/employees`, `/activities`, `/tickets`
- `/discovery`: Business discovery search, CSV import, deduplication, lead promotion
- `/compliance`: Consent records, DND/suppression lists
- `/calling`, `/campaigns`, `/reports`: Outbound AI calling, campaign lifecycle, recordings, AI call reports
- `/analytics`, `/ai`, `/notifications`, `/settings`
