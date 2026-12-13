# BriefReady Intelligence

**Clarity before commitment. Evidence before assumptions.**

BriefReady Intelligence converts informal client messages into structured project briefs. It identifies requirements, checks supporting evidence, highlights unclear or conflicting information, generates clarification questions, and prepares an editable brief and PDF.

## What the Application Does

- Accepts informal client project messages across **Web Development**, **Mobile Applications**, and **AI/Data Science**.
- Separates confirmed scope from ambiguous wording, conflicts, and missing specifications before development starts.
- Keeps the original client message visible alongside every extracted requirement and verification status.
- Helps teams and consultants prepare actionable clarification questions, track deliverables, and export client-ready briefs.

## Key Features

- **Requirement extraction:** Organizes client text into categorized functional, non-functional, integration, constraint, platform, role, timeline, budget, and deliverable items.
- **Evidence verification and source highlighting:** Maps claims to exact or normalized character offsets in the source message, with multi-span highlighting.
- **Separate requirement and verification statuses:** Distinguishes requirement clarity (`Confirmed`, `Unclear`, `Missing`) from evidence support (`Supported`, `Partially supported`, `Contradicted`, `Insufficient evidence`).
- **Role and permission conflict detection:** Identifies incompatible constraints and role-action-resource conflicts, flagging ambiguous cases for human review.
- **Prioritized clarification questions:** Generates deduplicated `Blocking`, `Important`, and `Minor` questions with one-click clipboard copy and priority filters.
- **Deliverables checklist:** Tracks deliverables linked to extracted requirements with immediate progress calculation.
- **Editable project brief:** Maintains an 11-section brief that synchronizes requirement reviews while preserving manual section edits.
- **Multi-format export:** Downloads structured A4 PDFs (including KPI summary, requirement register with evidence quotes, questions, and deliverables), Markdown (`.md`), JSON (`.json`), or copied text.
- **Browser draft persistence:** Auto-saves active working drafts locally in browser `localStorage`.
- **Preview Demo mode:** Loads an interactive AI document analysis sample in memory without overwriting saved browser drafts or calling the backend.
- **Deterministic fallback:** Automatically uses rule-based local extraction, verification, and scope generation when external AI credentials are unavailable.

## Technology Stack

- **Frontend:** React, Vite, Tailwind CSS, jsPDF
- **Backend:** Python, FastAPI, Pydantic, Uvicorn, httpx
- **AI integration:** Gemini provider abstraction with deterministic fallback handling
- **Testing:** Pytest, Vitest, React Testing Library, Playwright, Axe (`@axe-core/playwright`)
- **Deployment:** Vercel (frontend) and Render (backend)

## Project Structure

```text
BriefReady_Intelligence/
├── .github/
│   └── workflows/          # CI workflow definitions
├── backend/
│   ├── app/
│   │   ├── api/            # Health and analysis routes
│   │   ├── core/           # Environment configuration
│   │   ├── providers/      # Gemini and mock provider adapters
│   │   ├── schemas/        # Pydantic request and response models
│   │   └── services/       # Extraction, verification, conflict, and brief services
│   ├── scripts/            # Utility scripts
│   ├── tests/              # Pytest test suite
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/     # Layout, input, workspace, checklist, and brief UI
│   │   ├── data/           # Static Preview Demo dataset
│   │   ├── hooks/          # Analysis workflow and draft persistence hook
│   │   ├── services/       # API client and response validation
│   │   └── utils/          # Brief formatting, review sync, storage, and PDF export
│   ├── e2e/                # Playwright end-to-end and accessibility tests
│   ├── .env.example
│   └── package.json
├── benchmark/              # Evaluation scripts, dataset metadata, and test fixtures
├── .env.example            # Backend environment template
├── pytest.ini
├── render.yaml             # Render backend deployment config
└── README.md
```

## Local Setup Instructions

**Prerequisites:** Python `3.10+` (`3.12` recommended) and Node.js `20.19+` or `22.12+`.

1. **Set up the backend virtual environment and dependencies:**

```powershell
python -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Copy-Item .env.example backend\.env
```

2. **Install frontend dependencies:**

```powershell
Push-Location frontend
npm ci
Copy-Item .env.example .env
Pop-Location
```

## Environment Configuration

BriefReady runs in deterministic fallback and Preview Demo modes without any API keys.

- **Backend (`backend\.env`, copied from `.env.example`):**
  - `ANALYSIS_MODE`: `auto`, `ai`, `fallback`, or `demo`
  - `LLM_ENABLED`: enables Gemini usage when configured (`true` by default)
  - `LLM_FALLBACK_TO_MOCK`: falls back to deterministic analysis on AI failure (`true` by default)
  - `GEMINI_API_KEY`: optional local Gemini credential (leave empty for deterministic fallback)
  - `GEMINI_MODEL`: configured Gemini model name
  - `FRONTEND_ALLOWED_ORIGINS`: comma-separated allowed browser origins
- **Frontend (`frontend\.env`, copied from `frontend\.env.example`):**
  - `VITE_API_BASE_URL`: leave blank locally to use the Vite dev proxy, or set to the deployed backend URL without a trailing slash

Never commit `.env` files or place API keys in frontend source code.

## Running the Application

Start both servers in separate terminals:

**Backend API (`http://127.0.0.1:8000`):**

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

**Frontend UI (`http://127.0.0.1:5173`):**

```powershell
Set-Location frontend
npm run dev
```

Open `http://127.0.0.1:5173` to use the workspace, or visit `http://127.0.0.1:8000/docs` for Swagger API documentation.

## Running Tests

**Backend suite (Pytest):**

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
```

**Frontend unit tests and production build (Vitest + Vite):**

```powershell
Push-Location frontend
npm test
npm run build
Pop-Location
```

**End-to-end and accessibility tests (Playwright + Axe):**

```powershell
$env:NO_PROXY='127.0.0.1,localhost'
$env:no_proxy='127.0.0.1,localhost'
Push-Location frontend
npm run test:e2e
Pop-Location
```

## Deployment Links

- **Live application:** https://brief-ready-intelligence.vercel.app
- **Backend API:** https://briefready-intelligence-api.onrender.com
- **Health check:** https://briefready-intelligence-api.onrender.com/api/v1/health
- **API documentation:** https://briefready-intelligence-api.onrender.com/docs
- **GitHub:** https://github.com/Yanshuptl18/BriefReady_Intelligence

## Known Limitations

- **Browser-local persistence only:** Drafts, reviews, and edits are saved in `localStorage` with no user accounts or database persistence.
- **Deterministic fallback scope:** When running without Gemini, rule-based extraction and conflict checks can miss nuanced phrasing compared with an LLM.
- **Client-side PDF font support:** Standard `jsPDF` Helvetica fonts transliterate common symbols and replace unsupported non-Latin characters or emoji with an omission notice; PDFs are untagged visual documents. Use Markdown, JSON, or copy text for complete UTF-8 output.
- **Free-tier backend cold starts:** Idle Render instances may take several seconds to wake on the first request, and local rate-limit counters reset on container restart.

## Future Roadmap

The following enhancements are planned for future development and are not implemented in the current release:

- **Database-backed persistence:** Move project drafts, requirement reviews, and brief revisions from browser `localStorage` to persistent server storage.
- **Team collaboration and shared project briefs:** Support multi-user accounts, shared workspace links, and collaborative requirement sign-off.
- **Improved semantic verification and conflict detection:** Strengthen cross-sentence inference, nuanced conflict detection, and multilingual request handling.
- **Improved multilingual PDF support and accessible exports:** Embed UTF-8 fonts and tagged PDF structure alongside Markdown and JSON exports.
- **Production monitoring and reliability:** Add persistent rate limiting, structured observability, and always-warm backend hosting.
