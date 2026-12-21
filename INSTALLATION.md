# CRM Pro — Windows PowerShell Installation Guide

## Prerequisites
- Python 3.12+
- Node.js 20+
- MongoDB 7+ (or Docker Desktop)

## Backend Setup
```powershell
cd "D:\CRM pro\backend"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

## Frontend Setup
```powershell
cd "D:\CRM pro\frontend"
npm install
npm run dev
```
