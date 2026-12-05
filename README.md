# BriefReady Intelligence

BriefReady Intelligence turns informal client project requests into structured, evidence-backed project briefs. The current frontend includes a clearly labeled demo workflow; it does not run real AI extraction or send request text to the backend. It keeps original wording visible, marks unresolved information as **To be confirmed**, and leaves review and editing with the user.

Tagline: **Clarity before commitment. Evidence before assumptions.**

## Technology

- Frontend: React, Vite, Tailwind CSS
- Backend: Python, FastAPI, Pydantic
- AI: optional Gemini structured extraction with deterministic local fallback

## Project structure

```text
National_Hackthon/
├── backend/
│   ├── app/
│   │   ├── api/routes/       # HTTP endpoints
│   │   ├── core/             # Environment-backed settings
│   │   ├── schemas/          # Pydantic v2 request/response models
│   │   ├── services/         # Extraction, verification, questions, checklist, and brief generation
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

Copy `.env.example` to `backend/.env` to customize backend settings. Keep that file private; environment files are excluded from Git. The application runs without an API key: `ANALYSIS_MODE=auto` uses Gemini only when both a key and a model ID are configured, and otherwise uses local deterministic extraction. Set `ANALYSIS_MODE=fallback` to avoid external calls or `ANALYSIS_MODE=demo` for the pre-authored clothing-store example. The Vite development server proxies `/api` to `http://127.0.0.1:8000` by default; set `BACKEND_URL` before starting Vite to use another backend URL.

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

`POST http://127.0.0.1:8000/api/v1/analyze` accepts JSON with `original_text` (1 to 20,000 characters, not whitespace-only) and `domain` (`web_development`, `mobile_applications`, or `ai_data_science`). It returns verified requirements, client-friendly clarification questions, a traceable deliverables checklist, and a structured project brief. Requirements remain linked by ID; quotes appear only when they match the original message. Questions and deliverables include review and confirmation flags. Confirmed, unclear, missing, and explicitly contradicted scope stays distinct in the brief. See [backend/API_CONTRACT.md](backend/API_CONTRACT.md) for the full contract, examples, and failure behavior.

## Gemini setup

1. Follow the [Gemini API key guide](https://ai.google.dev/gemini-api/docs/api-key) to create a key in Google AI Studio, then put it only in `backend/.env` as `GEMINI_API_KEY=...`.
2. List model IDs available to that key: `python backend/scripts/list_gemini_models.py`. The script prints only IDs that support text generation and does not make a generation call.
3. Set `GEMINI_MODEL` to one of the listed IDs, then use `ANALYSIS_MODE=auto` (or `ai`) and `LLM_ENABLED=true`.

The backend makes one structured extraction call, at most one batched semantic verification call when interpretation is needed, and one batched Phase 6 scope-generation call when the AI workflow remains healthy. Phase 6 sends the compact verified requirement set rather than resending the full client message. Each provider call has at most one bounded retry by default for transient failures. It also uses a 12,000-character default AI input cap, bounded output tokens, a 20-second timeout, jittered backoff, and bounded `Retry-After` handling. If Gemini is missing, rate-limited, unavailable, slow, or returns invalid output, local extraction, exact-quote checks, clarification templates, the checklist, and the brief preserve the workflow. Fallback can miss context and is not as semantically accurate as LLM extraction. Uncertain claims are marked for human review. Use `ANALYSIS_MODE=fallback` to run without a key. Tests use mocked providers and need no account or network.

Evidence matching accepts literal quotes, or safe whitespace/ASCII case normalization, and never treats a paraphrase as an exact quote. Semantic verification checks whether a found quote supports the complete requirement. For example, “the site should be fast” does not support a one-second load target. A missing payment provider remains separate from an explicitly requested payment integration. Phase 6 creates questions only for unresolved verified requirements, ties checklist items to requirement IDs, and marks uncertain work as needing confirmation. The brief shows included, unclear, and explicitly excluded scope where the source supports those labels. Budget and timeline default to “To be confirmed.” The API reports `confidence` as an uncalibrated estimate, and flags ambiguous, contradicted, partial, or unsupported results for human review.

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
