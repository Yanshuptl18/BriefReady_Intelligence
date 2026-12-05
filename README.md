# BriefReady Intelligence

BriefReady Intelligence turns informal client project requests into structured, evidence-backed project briefs. The frontend submits the selected request and domain to FastAPI, shows returned execution and verification modes, and keeps review, checklist progress, and brief edits under the user's control. A backend demonstration response remains visibly labeled as demonstration data.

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
│   │   ├── hooks/             # Analysis workflow state
│   │   ├── services/          # Backend API client
│   │   ├── utils/             # Brief formatting helpers
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   ├── package-lock.json
│   ├── vite.config.js
│   ├── e2e/                  # Playwright workflow, accessibility, and performance checks
│   └── playwright.config.js
├── .env.example
├── .gitignore
├── .github/workflows/ci.yml  # Backend, frontend, and browser CI
├── render.yaml               # Render FastAPI Web Service configuration
├── BASELINE_REPORT.md
├── DEPLOYMENT_GUIDE.md
├── EVALUATION_GUIDE.md
├── SUBMISSION_GUIDE.md
├── pytest.ini
├── main_refined.tex           # Original proposal source (unchanged)
└── BriefReady_Round1_Proposal_202311088.pdf  # Original proposal (unchanged)
```

## Prerequisites

- Node.js 20.19+ or 22.12+
- Python 3.10+
- PowerShell on Windows

## Configure the environment

Copy `.env.example` to `backend/.env` to customize backend settings. Keep that file private; environment files are excluded from Git. The application runs without an API key: `ANALYSIS_MODE=auto` uses Gemini only when both a key and a model ID are configured, and otherwise uses local deterministic extraction. Set `ANALYSIS_MODE=fallback` to avoid external calls or `ANALYSIS_MODE=demo` for the pre-authored clothing-store example. The Vite development server proxies `/api` to `http://127.0.0.1:8000` by default; set `BACKEND_URL` before starting Vite to use another backend URL. Frontend `VITE_API_BASE_URL` is optional and defaults to same-origin `/api` requests through that proxy. To configure it explicitly, copy `frontend/.env.example` to `frontend/.env` and set the backend origin, for example `VITE_API_BASE_URL=http://127.0.0.1:8000`. Never place provider keys in frontend environment variables.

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

Open the Vite URL shown in the terminal (normally `http://127.0.0.1:5173`). The frontend calls `GET /api/health` and `POST /api/v1/analyze`. If analysis fails, it preserves entered text and shows a safe error rather than substituting fabricated results.

## Frontend review workflow

Load the sample request or enter a client request and select a domain. Requirements and questions can be filtered; deliverables can be checked off locally. The editable brief can be saved or reset in the current page, copied as text, or downloaded as a PDF. Local edits are not persisted after refresh. Mode badges and warnings come from the API response; fallback and demonstration output are never presented as AI output. Deterministic fallback is conservative and may miss context.

## Backend API

FastAPI docs are available at `http://127.0.0.1:8000/docs` and OpenAPI JSON at `/openapi.json`.

`GET http://127.0.0.1:8000/api/v1/health` returns the versioned health response. The legacy `GET /api/health` remains available for the current frontend.

`POST http://127.0.0.1:8000/api/v1/analyze` accepts JSON with `original_text` (1 to 20,000 characters, not whitespace-only) and `domain` (`web_development`, `mobile_applications`, or `ai_data_science`). It returns verified requirements, client-friendly clarification questions, a traceable deliverables checklist, and a structured project brief. Requirements remain linked by ID; quotes appear only when they match the original message. Questions and deliverables include review and confirmation flags. Confirmed, unclear, missing, and explicitly contradicted scope stays distinct in the brief. See [backend/API_CONTRACT.md](backend/API_CONTRACT.md) for the full contract, examples, and failure behavior.

## Gemini setup

1. Follow the [Gemini API key guide](https://ai.google.dev/gemini-api/docs/api-key) to create a key in Google AI Studio, then put it only in `backend/.env` as `GEMINI_API_KEY=...`.
2. List model IDs available to that key: `python backend/scripts/list_gemini_models.py`. The script prints only IDs that support text generation and does not make a generation call.
3. The deployment template retains the requested `GEMINI_MODEL=gemini-3.5-flash-lite`; verify that ID is listed for your API key with the script before enabling AI. Then use `ANALYSIS_MODE=auto` (or `ai`) and `LLM_ENABLED=true`.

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

## Frontend checks

```powershell
Set-Location frontend
npm test
npm run build
```

Frontend tests mock the API and PDF save operation; they do not need a Gemini account, API key, or network connection.

## Phase 8 evaluation

The Playwright suite exercises UI modes, errors, editing, clipboard, real PDF output, a no-key FastAPI fallback workflow, keyboard focus, Axe accessibility checks, five viewport sizes, and fallback response timing at three request sizes. It starts a local backend with Gemini disabled. Install the browser once with `npx playwright install chromium`, then run `npm run test:e2e` in `frontend`.

The CI workflow in `.github/workflows/ci.yml` runs the complete backend suite on Ubuntu/Python 3.12 plus frontend tests, build, and Playwright. See [EVALUATION_GUIDE.md](EVALUATION_GUIDE.md) for a judge walkthrough and [BASELINE_REPORT.md](BASELINE_REPORT.md) for the Phase 8 baseline, final results, and local TestClient limitation.

## Production deployment preparation

The repository is prepared for a manually initiated Vercel frontend and Render FastAPI backend deployment. `render.yaml` defines the backend service; configure the Vercel `VITE_API_BASE_URL` and update Render's `FRONTEND_ALLOWED_ORIGINS` to the exact production origin after Vercel assigns it. No public deployment has been performed. Follow [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) and keep Gemini credentials only in Render's backend environment. The default mode falls back locally without a key; demo mode is available for labeled demonstration output.

For the actual project story, architecture, limitations, test status, and judging steps, see [SUBMISSION_GUIDE.md](SUBMISSION_GUIDE.md). The public live URL is pending manual deployment.

## Backend checks

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q
```
