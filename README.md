# BriefReady Intelligence

**Clarity before commitment. Evidence before assumptions.**

BriefReady Intelligence turns informal client project messages into structured, evidence-linked project briefs before development begins. Designed for freelancers, consultants, and small engineering teams, it extracts requirements grounded in exact source text, highlights contradictions and missing specifications, generates prioritized clarification questions, and exports an editable project brief.

- **Live Application:** [brief-ready-intelligence.vercel.app](https://brief-ready-intelligence.vercel.app)
- **Backend API:** [briefready-intelligence-api.onrender.com](https://briefready-intelligence-api.onrender.com)
- **Health Check:** [briefready-intelligence-api.onrender.com/api/v1/health](https://briefready-intelligence-api.onrender.com/api/v1/health)
- **API Documentation:** [briefready-intelligence-api.onrender.com/docs](https://briefready-intelligence-api.onrender.com/docs)
- **GitHub Repository:** [github.com/Yanshuptl18/BriefReady_Intelligence](https://github.com/Yanshuptl18/BriefReady_Intelligence)
- **Project Reports:** [Round 1 Proposal](BriefReady_Round1_Proposal_202311088.pdf) · [Round 2 Report](BriefReady_Round2_Report_202311088.pdf)

---

## Problem Statement

Early project requests often arrive through informal messages or chat threads where core goals are mixed with vague expectations ("modern", "fast", "soon") and missing technical constraints. Critical decisions—such as budget, timelines, payment providers, authentication methods, target platforms, or evaluation criteria—frequently go unspecified or conflict across sentences. Starting development without resolving these gaps leads to hidden assumptions, scope disputes, and avoidable rework.

---

## Our Solution

BriefReady Intelligence acts as a structured pre-build scoping workspace that keeps the client's original wording central throughout review:

- Converts informal project requests into categorized requirements and separates what is **Confirmed**, **Unclear**, or **Missing**.
- Verifies extracted requirements directly against exact source text spans instead of inventing unstated details.
- Detects conflicting constraints, incompatible conditions, and role-based permission clashes.
- Generates prioritized clarification questions tied to unresolved items and missing domain specifications.
- Compiles a human-editable 11-section project brief ready to copy or export.

---

## Key Features

- **Multi-Domain Scoping:** Supports **Web Development**, **Mobile Applications**, and **AI/Data Science** projects.
- **Structured Requirement Extraction:** Extracts objectives, functional features, non-functional quality attributes, integrations, constraints, platforms, user roles, timelines, budgets, deliverables, and assumptions within strict schema bounds.
- **Evidence-Based Verification:** Tracks requirement status (`Confirmed`, `Unclear`, `Missing`) separately from verification outcome (`Supported`, `Partially supported`, `Contradicted`, `Insufficient evidence`).
- **Source Text Highlighting:** Maps requirements to character-offset spans so reviewers can jump to single or multiple non-contiguous quotes in the read-only client message.
- **Contradiction & Role-Permission Detection:** Flags direct contradictions, incompatible conditions, and role-action-resource permission conflicts (covering administrators, regular users, owners, leads, authors, managers, employees, customers, guests, and moderators), while treating scoped exceptions conservatively for human review.
- **Domain-Specific Missing Detail Checks:** Surfaces missing specifications anchored to requested features (such as payment providers, authentication methods, mobile target platforms, or AI datasets and evaluation metrics).
- **Prioritized Clarification Questions:** Produces deduplicated, context-aware questions (`Blocking`, `Important`, `Minor`) without cutting off phrasing or repeating already-confirmed details.
- **Deliverables Checklist & Review Workflow:** Supports Accept, Needs clarification, Reject, Edit wording, and Reset review per requirement alongside an interactive deliverables progress checklist, keyword search, and category/review filters.
- **11-Section Editable Project Brief:** Synchronizes reviewed requirement updates while protecting manually edited fields (such as custom timeline or budget notes).
- **Browser-Local Draft Persistence:** Saves active working drafts in browser `localStorage` and keeps the offline Preview Demo isolated so saved user work is never overwritten.
- **Multi-Format Exports:** Exports briefs as A4 **PDF**, **Markdown** (`.md`), **JSON** (`.json`), or copied plain text.
- **AI Analysis & Deterministic Fallback:** Uses Google Gemini when configured and falls back safely to deterministic local rules—or returns a clear recoverable error rather than fabricating demo output—when an external model is unavailable or input exceeds AI size bounds.

---

## How It Works

1. **Paste the request:** Enter the client's informal message, select a domain (`Web Development`, `Mobile Applications`, or `AI/Data Science`), or inspect the offline **Preview demo**.
2. **Analyze the scope:** Submit the request to receive structured requirements, evidence spans, and a clear execution-mode label (`AI analysis`, `Local fallback`, or `Demonstration data`).
3. **Review evidence side by side:** Filter or search requirements, click **Show in source** to highlight supporting quotes, and accept, clarify, reject, or edit requirement wording without altering the original source text.
4. **Resolve open decisions:** Work through prioritized clarification questions and track deliverables completion.
5. **Edit and export the brief:** Adjust any of the 11 project brief sections and export as PDF, Markdown, JSON, or clipboard text.

```mermaid
flowchart LR
    A["1. Paste Request & Domain"] --> B["2. Analyze Scope"]
    B --> C["3. Review Requirements & Source Highlights"]
    C --> D["4. Check Questions & Deliverables"]
    D --> E["5. Edit & Export Project Brief"]
```

---

## Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | React, Vite, Tailwind CSS v4, JavaScript | Interactive review workspace, filters, brief editor, local persistence |
| Client Export | `jspdf` | Client-side multi-page A4 PDF generation alongside Markdown, JSON, and clipboard exports |
| Backend | Python, FastAPI, Pydantic v2, Uvicorn, `httpx` | Request validation, CORS enforcement, SQLite rate limiting, analysis pipeline |
| AI & Fallback | Gemini REST integration, deterministic Python engine | Structured extraction, semantic verification, and rule-based offline fallback |
| Testing & QA | `pytest`, Vitest, React Testing Library, Playwright, `@axe-core/playwright` | Backend unit/API tests, frontend unit tests, browser E2E, and accessibility audits |
| Hosting | Vercel, Render | Static frontend hosting and Python Web Service hosting |

---

## System Architecture

```mermaid
flowchart TD
    UI["React + Vite Frontend"] -->|HTTPS + CORS| API["FastAPI Backend (/api/v1/analyze)"]
    UI <-->|Auto-save & reload| LS["Browser localStorage"]
    UI -->|Client-side download| EXP["PDF / Markdown / JSON / Copy"]
    API --> MODE{"Gemini Configured & Within Size Limit?"}
    MODE -->|Yes| AI["Gemini Provider (Extraction, Verification, Scope)"]
    MODE -->|No / Fallback| FB["Deterministic Rule Engine"]
    AI --> PIPE["Evidence Matching, Conflict & Scope Analysis"]
    FB --> PIPE
    PIPE -->|Structured AnalysisResponse| UI
```

1. **Frontend:** The React application validates input length (`1–20,000` characters), persists active working drafts in browser `localStorage`, and communicates with the backend over HTTPS.
2. **Backend API:** FastAPI enforces strict CORS origins, request validation (`extra="forbid"`), and SQLite-backed fixed-window IP rate limiting (`GET /api/v1/health`, `GET /api/health`, `POST /api/v1/analyze`).
3. **Analysis Pipeline:** When Gemini credentials and input bounds (`<= 12,000` characters by default) allow, the provider abstraction calls Gemini for structured JSON extraction, chunked verification, and grounded scope drafting. Otherwise, deterministic Python rules extract candidates, verify exact/normalized `SourceSpan` offsets, reconcile contradictions and role-permission clashes, and compile questions, deliverables, and brief sections.
4. **Browser Workspace:** Reviewers adjust requirements and brief text locally and generate exports directly in the browser.

---

## Installation and Local Setup

**Prerequisites:** Python `3.10+` (3.12 recommended), Node.js `20.19+` or `22.12+`, and Windows PowerShell.

### 1. Set Up the Backend

```powershell
python -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Copy-Item .env.example backend\.env
```

### 2. Set Up the Frontend

```powershell
Push-Location frontend
npm ci
Pop-Location
Copy-Item frontend\.env.example frontend\.env
```

### 3. Configure Environment Variables

The application runs in deterministic fallback and demo modes out of the box with no API keys required. If you want to enable optional Gemini AI calls locally, set `GEMINI_API_KEY` and `GEMINI_MODEL` inside `backend\.env` only (never place API keys in `frontend\.env` or source files). Key environment settings in [.env.example](.env.example):

- `ANALYSIS_MODE` (`auto`, `ai`, `fallback`, or `demo`)
- `LLM_ENABLED` / `LLM_FALLBACK_TO_MOCK` (`true` by default)
- `LLM_MAX_INPUT_CHARS` (`12000` default) and `LLM_TIMEOUT_SECONDS` (`20` default)
- `FRONTEND_ALLOWED_ORIGINS` (comma-separated allowed origins, defaulting to `http://localhost:5173,http://127.0.0.1:5173`)
- `VITE_API_BASE_URL` in `frontend\.env` (leave empty locally or set to your deployed backend URL without a trailing slash)

### 4. Start Local Servers

**Terminal 1 — FastAPI backend (`http://127.0.0.1:8000`):**

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

**Terminal 2 — Vite frontend (`http://127.0.0.1:5173`):**

```powershell
Set-Location frontend
npm run dev
```

Open `http://127.0.0.1:5173` in a browser, or inspect Swagger API documentation at `http://127.0.0.1:8000/docs`.

---

## Testing

All automated validation suites below were run locally against deterministic fallback logic and mocked provider responses (no live Gemini API calls were executed during these test runs):

| Suite | Command | Local Result |
|---|---|---|
| Backend tests | `.\backend\.venv\Scripts\python.exe -m pytest backend/tests/ -q` | **309 passed** (`0` failed) |
| Frontend unit & component tests | `npm test` (inside `frontend/`) | **47 passed** across `9` test files |
| Frontend production build | `npm run build` (inside `frontend/`) | **Passed** (`239` modules built) |
| End-to-end browser tests | `npm run test:e2e` (inside `frontend/`) | **28 passed** (`0` failed across desktop and mobile viewports) |
| Accessibility audit (`axe-core`) | Built UI checks via `@axe-core/playwright` | **0 violations** across 5 tested UI states (Input, Demo Results, Long `12,000`-char Results, Filtered Empty, Mobile `390px`) |

> **Windows E2E proxy note:** If `HTTP_PROXY` is active in PowerShell, set `$env:NO_PROXY='127.0.0.1,localhost'; $env:no_proxy='127.0.0.1,localhost'` before running `npm run test:e2e`.

---

## Limitations and Future Improvements

### Current Limitations

- **Browser-Local Storage Only:** Working drafts are saved in browser `localStorage`, with no user accounts, authentication, or server-side cloud database.
- **External AI Availability:** AI mode depends on external Gemini API quotas, network availability, and configured input limits; live Gemini requests were not run during local offline validation.
- **No Production Self-Hosted Model:** Any local Qwen model experiments are excluded from version control and are not used in production deployment.
- **Deterministic Fallback Boundaries:** Rule-based extraction and conflict checks cannot interpret every indirect or multi-sentence nuance compared with an LLM.
- **PDF Export Constraints:** Client-side PDF generation uses standard `jsPDF` Helvetica fonts (replacing unsupported non-Latin/emoji characters with an omission notice) and does not produce tagged PDFs; use Markdown, JSON, or Copy brief for full Unicode text.
- **Free-Tier Hosting Behavior:** Deployed Render free-tier instances may experience cold starts after idle periods, and container-local SQLite rate-limit counters reset on restart.

### Future Improvements

- Allow reviewers to record client answers directly inside clarification cards to automatically resolve `"To be confirmed."` brief sections.
- Bundle a lightweight Unicode font subset or add optional server-side tagged PDF export.
- Evaluate live AI and fallback outputs against annotated real-world client briefs.
- Add optional multi-user workspaces and task-tracker integrations (such as Jira, Linear, or Notion).

---

## Project Structure

```text
BriefReady_Intelligence/
├── .github/workflows/ci.yml              # GitHub Actions CI for backend and frontend tests
├── .env.example                          # Backend environment configuration template
├── README.md                             # Project documentation
├── render.yaml                           # Render Web Service deployment configuration
├── BriefReady_Round1_Proposal_202311088.pdf
├── BriefReady_Round2_Report_202311088.pdf
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py                       # FastAPI app, CORS, and error handlers
│   │   ├── api/routes/                   # /health and /analyze endpoints
│   │   ├── core/config.py                # Environment-backed settings
│   │   ├── providers/                    # Gemini and mock provider adapters
│   │   ├── schemas/                      # Pydantic request, requirement, question, and brief schemas
│   │   └── services/                     # Extraction, verification, conflict, and scope services
│   └── tests/                            # Pytest verification and API regression suites
├── benchmark/                            # Offline deterministic evaluation scripts and baseline outputs
└── frontend/
    ├── .env.example
    ├── package.json
    ├── playwright.config.js
    ├── e2e/                              # Playwright end-to-end and accessibility tests
    └── src/
        ├── App.jsx
        ├── hooks/                        # Analysis state, retry handling, and draft persistence
        ├── services/                     # Backend API client and response validation
        ├── utils/                        # Draft storage, brief sync, and PDF/Markdown/JSON exporters
        └── components/                   # Input, requirement cards, questions, checklist, and brief UI
```

---

## Author

- **Participant:** Yanshu Patel (`Team ID: 202311088`, Individual Entry)
- **Contribution:** Designed, built, tested, and deployed BriefReady Intelligence across the React/Vite/Tailwind frontend, FastAPI/Pydantic backend, Gemini provider abstraction, deterministic verification and conflict pipeline, client-side exports, automated test suites, and hackathon reports.
