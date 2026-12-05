# BriefReady Intelligence

BriefReady Intelligence is a proposed AI-powered website that turns informal client project requests into structured, evidence-backed project briefs. It keeps original wording available, marks unresolved information as **To be confirmed**, and leaves review and editing with the user. AI extraction is not implemented in Phase 1.

Tagline: **Clarity before commitment. Evidence before assumptions.**

## Technology

- Frontend: React, Vite, Tailwind CSS
- Backend: Python, FastAPI, Pydantic
- Future AI: provider adapter to be added in a later phase

## Project structure

```text
National_Hackthon/
├── backend/
│   ├── app/
│   │   ├── api/routes/       # HTTP endpoints
│   │   ├── core/             # Environment-backed settings
│   │   ├── schemas/          # Future request/response models
│   │   ├── services/         # Future business logic and AI adapter
│   │   └── main.py           # FastAPI app and CORS
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── services/          # Backend API client
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
├── .env.example
├── .gitignore
├── pytest.ini
├── main_refined.tex           # Original proposal source (unchanged)
└── BriefReady_Round1_Proposal_202311088.pdf  # Original proposal (unchanged)
```

## Prerequisites

- Node.js 20.19+ or 22.12+
- Python 3.10+
- PowerShell on Windows

## Configure the environment

Copy `.env.example` to `.env` if you want to customize local settings. Keep `.env` private; it is excluded from Git. No AI provider is configured in this phase. The Vite development server proxies `/api` to `http://127.0.0.1:8000` by default; set `BACKEND_URL` before starting Vite to use another backend URL.

## Install dependencies

From the repository root in PowerShell:

```powershell
cd frontend
npm install
cd ..
python -m venv backend/.venv
.
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

## Run locally

Open two PowerShell terminals at the repository root.

Terminal 1, backend:

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Terminal 2, frontend:

```powershell
Set-Location frontend
npm run dev
```

Open the Vite URL shown in the terminal (normally `http://127.0.0.1:5173`). The page checks backend connectivity and displays its status in the header.

## Health endpoint

`GET http://127.0.0.1:8000/api/health` returns:

```json
{
  "status": "healthy",
  "application": "BriefReady Intelligence"
}
```

The frontend calls the same endpoint through Vite's `/api` proxy. FastAPI also allows direct browser requests from `http://localhost:5173` and `http://127.0.0.1:5173`.

## Verify

```powershell
Set-Location frontend
npm run build
Set-Location ..
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q
```
