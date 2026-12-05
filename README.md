# BriefReady Intelligence

BriefReady Intelligence turns informal client project requests into structured, evidence-backed project briefs. The current frontend includes a clearly labeled demo workflow; it does not run real AI extraction or send request text to the backend. It keeps original wording visible, marks unresolved information as **To be confirmed**, and leaves review and editing with the user.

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
│   │   ├── schemas/          # Pydantic v2 request/response models
│   │   ├── services/         # Deterministic demo service; future AI adapter
│   │   └── main.py           # FastAPI app and CORS
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── brief/
│   │   │   ├── checklist/
│   │   │   ├── common/
│   │   │   ├── layout/
│   │   │   ├── questions/
│   │   │   ├── requirements/
│   │   │   └── sections/
│   │   ├── data/              # Explicit demonstration data
│   │   ├── hooks/             # Demo workflow state
│   │   ├── services/          # Backend API client
│   │   ├── utils/             # Brief formatting helpers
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

Open the Vite URL shown in the terminal (normally `http://127.0.0.1:5173`). The Phase 2 frontend remains in demo mode and does not send request text to FastAPI. The backend's separate versioned analysis endpoint is documented below.

## Frontend demo mode

Load the clearly identified synthetic clothing-store example or enter any request and select a domain. The result screen always uses the separately bundled example output, regardless of the text or domain selected, and states this before the results. Filters, checklist progress, editing, and clipboard copy work in the browser. These results are not AI-generated, and checklist or brief edits are not saved permanently. PDF export is planned for a later phase.

## Backend API

FastAPI docs are available at `http://127.0.0.1:8000/docs` and OpenAPI JSON at `/openapi.json`.

`GET http://127.0.0.1:8000/api/v1/health` returns the versioned health response. The legacy `GET /api/health` remains available for the current frontend.

`POST http://127.0.0.1:8000/api/v1/analyze` accepts JSON with `original_text` (1 to 20,000 characters, not whitespace-only) and `domain` (`web_development`, `mobile_applications`, or `ai_data_science`). It returns a typed analysis contract with requirements, clarification questions, deliverables, and a ten-field project brief. This endpoint is deterministic demonstration data about a clothing store for every input; it does not analyze or transmit the submitted text to an LLM. See [backend/API_CONTRACT.md](backend/API_CONTRACT.md) for the complete contract.

## Legacy health endpoint

`GET http://127.0.0.1:8000/api/health` returns the same typed health fields as the versioned endpoint. Its current response is:

```json
{
  "status": "healthy",
  "application": "BriefReady Intelligence",
  "version": "0.1.0"
}
```

The frontend calls the legacy endpoint through Vite's `/api` proxy. FastAPI also allows direct browser requests from `http://localhost:5173` and `http://127.0.0.1:5173`.

## Verify

```powershell
Set-Location frontend
npm run build
Set-Location ..
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q
```
