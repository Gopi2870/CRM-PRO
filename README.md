# CRM Pro — AI-Powered Multi-Tenant CRM Platform

CRM Pro is a full-stack, multi-tenant Customer Relationship Management (CRM) SaaS platform built with **React + TypeScript + Tailwind CSS** on the frontend, **FastAPI + MongoDB (PyMongo)** on the backend, and **Google Gemini** for AI-powered business automation.

## Core Modules

- **Authentication & Multi-Tenancy**: JWT access tokens, refresh token rotation, RBAC (7 roles), organization registration, user invitations, and strict organization-level data isolation.
- **Customer Management**: Full CRUD, search, filtering, CSV import/export, duplicate email detection, and 360° customer profile aggregation.
- **Lead Management**: Lead scoring, bulk operations, CSV import/export, and one-click conversion into Customers + Deals.
- **Sales Pipeline & Deals**: Interactive Kanban pipeline, stage probability tracking, lost reason tracking, and weighted revenue forecasting.
- **Tasks & Follow-ups**: Priority management, due dates, overdue detection, and entity associations.
- **Customer Support**: Support tickets, status workflows, priority levels, and internal agent comments.
- **Team & Employees**: Role/department management, invitations, and per-employee performance metrics.
- **AI Studio (Google Gemini)**: Business Assistant grounded in live org data, Lead Scoring, Email Generator, Customer Insights, Sales Forecasting, Sentiment Analysis, Meeting Summarizer, and Report Generator.

## Quick Start

### Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Docker Compose
```bash
docker compose up --build
```

### Running Backend Tests
```bash
cd backend
pytest -v
```
