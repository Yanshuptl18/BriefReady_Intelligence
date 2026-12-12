# BriefReady Intelligence

**Clarity before commitment. Evidence before assumptions.**

BriefReady Intelligence turns informal client project messages into structured, evidence-linked project briefs before development begins. Rather than guessing missing details or smoothing over contradictions, it links extracted requirements to exact source spans, separates confirmed scope from unclear wording and missing decisions, generates prioritized clarification questions, tracks review decisions, and exports shareable briefs in PDF, Markdown, JSON, and plain text.

- **Repository:** [github.com/Yanshuptl18/BriefReady_Intelligence](https://github.com/Yanshuptl18/BriefReady_Intelligence)
- **Production Frontend (Vercel):** [brief-ready-intelligence.vercel.app](https://brief-ready-intelligence.vercel.app) *(live public frontend; local Steps 1–4 updates await manual push and redeployment)*
- **Production Backend API (Render):** [briefready-intelligence-api.onrender.com](https://briefready-intelligence-api.onrender.com) *(live public backend; local Steps 1–4 updates await manual push and redeployment)*
- **Backend Health Check:** [briefready-intelligence-api.onrender.com/api/v1/health](https://briefready-intelligence-api.onrender.com/api/v1/health)
- **Interactive API Docs (Swagger):** [briefready-intelligence-api.onrender.com/docs](https://briefready-intelligence-api.onrender.com/docs)
- **Prior Reports (Preserved):** [Round 1 Proposal PDF](BriefReady_Round1_Proposal_202311088.pdf) · [Round 2 Project Report PDF](BriefReady_Round2_Report_202311088.pdf)

---

## 1. Project Overview

Informal client chats and emails frequently combine core goals with vague adjectives ("modern", "fast", "soon"), unspoken technical constraints, and contradictions. BriefReady Intelligence provides a focused pre-build scoping workspace across three supported domains:

- **Web Development** (`web_development`)
- **Mobile Applications** (`mobile_applications`)
- **AI/Data Science** (`ai_data_science`)

The platform operates without external Jira/Slack/email integrations or user accounts, using an intentionally lightweight React + Vite frontend and FastAPI + Pydantic backend with Gemini AI support, deterministic local fallback, and an offline demonstration preview.

---

## 2. Problem Statement

Freelancers, independent consultants, and small engineering teams often receive early requests missing essential implementation details—such as authentication methods, payment providers, target platforms, datasets, evaluation metrics, deadlines, budgets, or acceptance criteria. Industry research cited in the project's planning reports (PMI's *Pulse of the Profession*, August 2014, surveying 2,066 practitioners) found that inaccurate requirements management was the primary cause of failing to meet original project goals in 47% of unsuccessful projects.

Generic AI summarizers worsen this risk when they quietly invent plausible vendors, architectures, timelines, or confirmations that the client never gave. BriefReady addresses this scoping gap by treating client wording as untrusted, immutable evidence that must be verified before entering a project brief.

---

## 3. Our Solution

BriefReady separates **what the client explicitly stated**, **whether the source wording supports the extracted meaning**, and **what a human reviewer has decided**:

1. **Ground every claim in exact source spans:** Candidate requirements are matched against the client's original text via exact or safely whitespace/ASCII-case-normalized substring offsets (`SourceSpan`). Unmatched quotes cannot confirm scope.
2. **Keep requirement status and verification outcome separate:** Feature presence (`Confirmed`, `Unclear`, `Missing`) is tracked independently from evidence verification (`Supported`, `Partially supported`, `Contradicted`, `Insufficient evidence`).
3. **Elevate missing decisions instead of guessing:** Unspecified technical details and undecided budgets/timelines become explicit `"To be confirmed."` fields and prioritized clarification questions.
4. **Keep human review in control:** Reviewers inspect source highlights side by side, accept/flag/reject/edit individual items without mutating original evidence, and export the reviewed brief.

---

## 4. Key Features

- **Three Domain Profiles:** Tailored extraction and completeness rules for **Web Development**, **Mobile Applications**, and **AI/Data Science**.
- **Structured Requirement Extraction:** Extracts objectives, functional requirements, non-functional requirements (10 typed quality attributes), integrations, constraints, platforms, user roles, timelines (using conservative date/timeframe patterns that ignore ordinary phrases like `"by users"`), budgets, deliverables, dependencies/assumptions, unclear scope, and missing specifications while enforcing schema bounds (`<= 40` requirements, `<= 10` timeline/budget items, `<= 20` per other category) before `ExtractionResult` construction.
- **Two-Dimensional Status & Verification Labels:**
  - **Requirement statuses:** `Confirmed`, `Unclear`, `Missing`
  - **Verification outcomes:** `Supported`, `Partially supported`, `Contradicted`, `Insufficient evidence`
- **`SourceSpan` Evidence Tracking & Multi-Span Highlighting:** Backend returns ordered character-offset spans (`start`, `end`, `quote`, `match_type`); clicking **Show in source** highlights one or multiple non-contiguous phrases directly inside the read-only client request panel.
- **Clause, Condition & Negation Preservation:** Splits independent compound clauses while keeping restrictive conditions (`only if`, `unless`, `except`, `provided that`, `as long as`, `excluding`) and double-negation wording intact and flagged for review.
- **Pairwise & Role-Based Contradiction Detection:** Identifies within-sentence and cross-requirement conflicts—including general access/offline-sync/payment/platform/budget/deadline rules, inclusion vs. exclusion, paired vs. unpaired data assumptions, privacy/monitoring tensions, and **role-action-resource permission conflicts** (e.g., `"Only administrators can export reports"` vs. `"Regular users must be able to export their own reports"`, and denied vs. granted same-role actions) while flagging scoped exceptions (`"all reports"` vs. `"assigned to them"`) and conditionals conservatively as reviewable `Partially supported` items rather than hard contradictions.
- **Domain-Specific Missing Detail Checks:** Keeps confirmed features (`Confirmed`) while separately surfacing missing implementation details anchored to the request (e.g., payment provider, authentication method, hosting, mobile OS/notifications/offline sync/permissions, AI data source/target definition/evaluation metrics/monitoring/privacy).
- **Clarification Questions & Deliverables Checklist:** Generates complete-phrase, deduplicated, priority-ranked questions (`Blocking`, `Important`, `Minor`) without blind word truncation or leaked internal IDs (`requirement-*`, `missing-*`, `conflict-*`), keeps distinct conflicts separate while consolidating duplicate conflict/semantic questions, wraps long questions cleanly in the UI, and provides an interactive deliverables progress checklist.
- **Interactive Requirement Review & Filters:** Supports **Accept**, **Needs clarification**, **Reject**, **Edit wording**, and **Reset review** per card with WCAG AA contrast styling, displays an **Active reviewed wording** vs. **Original extracted wording** comparison block when edited, and provides keyword search plus accessible `id`/`name`/`htmlFor`-labeled category and review-state `<select>` filters (tested up to 40 requirements).
- **11-Section Editable Project Brief & Scoped Merge:** Compiles and synchronizes `Project overview`, `Objectives`, `Functional requirements`, `Non-functional requirements`, `User roles and responsibilities` (mapping confirmed roles accurately), `Technical considerations`, `Deliverables`, `Timeline`, `Budget`, `Assumptions`, and `Open questions`. Scoped sync (`mergeBriefFields`) prunes rejected requirement questions while preserving manual edits (`manualEditedFields`, such as `timeline` and `budget`).
- **Retry, HTTP `503` & Fallback Transparency:** Clearly labels `AI analysis`, `Local fallback`, and `Demonstration data` modes, explains partial or full fallback stages (`partial_fallback`, batch-isolated `HYBRID` verification), returns explicit recoverable HTTP `503` (`analysis_unavailable`) if local fallback cannot complete rather than substituting unrelated Demo content, offers inline **Retry analysis** / **Retry AI analysis**, blocks duplicate submissions while loading, and preserves existing results if a retry fails.
- **Browser `localStorage` Draft Persistence & Preview Isolation:** Persists real working drafts locally in browser `localStorage` (`briefready.workspaceDraft.v1`, `DRAFT_SCHEMA_VERSION = 1`—including AI, fallback, and partial-fallback results, requirement edits/reviews, completed checklist IDs, and manual brief edits), recovers safely from corrupted/incompatible JSON and storage errors, provides confirmation-guarded **Clear saved draft**, and isolates explicit **Preview demo** (`isPreviewSession`) in memory so existing saved drafts are never overwritten and can be restored via **Back to saved draft**.
- **Multi-Format Exports:** Client-side **PDF export** (multi-page A4 via `jsPDF` using standard built-in Helvetica fonts with review summary and Unicode omission notice), **Markdown export** (`.md`), **JSON export** (`.json`), and **Copy brief** (Clipboard API with manual-copy textarea fallback).

---

## 5. How the Application Works

1. **Input validation & rate limiting:** `POST /api/v1/analyze` validates non-whitespace `original_text` (1–20,000 chars) and `domain`, protected by a SQLite-backed fixed-window rate limiter.
2. **Mode routing:** `analysis_service.py` checks `ANALYSIS_MODE` (`auto`, `ai`, `fallback`, `demo`) and credential availability. In `auto` mode, configured Gemini extraction runs if the message fits within `LLM_MAX_INPUT_CHARS` (default `12,000`); otherwise or upon provider/schema failure, deterministic `local_fallback_extract` runs cleanly.
3. **Evidence & conflict checks:** Quotes are validated against the original text (`evidence_matcher.py`), unresolved budgets are guarded against premature confirmation, and `contradiction_service.py` + `requirement_conflict_service.py` reconcile conflicting requirements.
4. **Verification pass:** `evidence_verification_service.py` assigns `SourceSpan` coordinates and runs either deterministic equality/condition/negation checks or chunked Gemini semantic verification (`MAX_SEMANTIC_BATCH = 12` / `36,000` char payload cap per batch, isolating failed/malformed batches to deterministic `HYBRID` fallback while keeping healthy batches verified) with optional `supporting_quotes` source verification.
5. **Scope synthesis & unified reconciliation:** `scope_output_service.py` generates deterministic clarification questions, deliverables, and brief sections and optionally merges Gemini scope drafts via semantic-friendly concept-group grounding paired with high-risk vendor/price/date/tech/metric guards (`scope_grounding_service.py`) and item-level partial fallback (`partial_fallback`). Both AI and deterministic outputs then run through unified, idempotent `refine_scope_outputs` (`domain_scope_service.py`) for ID removal, careful deduplication, priority alignment, missing-gap coverage, and `open_questions` synchronization.
6. **Client workspace:** React (`useAnalysis.js`, `AnalysisWorkspace.jsx`, `ProjectBrief.jsx`) renders the workspace, persists real working drafts in `localStorage` (while keeping static Preview demo isolated), applies scoped reviewer updates via `requirementReview.js` (`mergeBriefFields`), and exports PDF/Markdown/JSON/text directly in the browser.

---

## 6. Requirement Verification and Evidence Reliability

BriefReady separates extraction from verification so that a matching quote alone never guarantees confirmed scope:

| Concept | Values | Purpose |
|---|---|---|
| **Requirement Status** | `confirmed`, `unclear`, `missing` | Tracks whether scope is explicit, vague/conflicting, or absent from the request. |
| **Verification Outcome** | `supported`, `partially_supported`, `contradicted`, `insufficient_evidence` | Tracks whether exact source spans verify the extracted meaning. |
| **Evidence Match Type** | `exact`, `normalized`, `unmatched`, `none` | Distinguishes literal substrings from safe whitespace/ASCII-case normalization or rejected quotes. |

Reliability safeguards include:
- Exact and normalized `SourceSpan` offset tracking (`match_evidence_spans`) with zero paraphrase matching.
- Condition and negation guards (`_dropped_condition_or_negation`, `_DOUBLE_NEGATION`) that downgrade extracted requirements when conditions (`only if`, `unless`, `except`, `provided that`, `if possible`), exclusions, or negations are omitted or layered.
- `_unsupported_specificity` checks blocking semantic verifiers from promoting unmentioned numbers, technologies, or vendors onto a broad quote.
- `reconcile_requirement_conflicts` combining regex-axis contradictions, intra-sentence contrast clauses, and pairwise checks (`pairwise_conflict_service.py`: access/offline-sync/platform/payment/budget/deadline conflicts, explicit inclusion vs. exclusion, and role-action-resource permission conflict vs. scoped-exception detection).

---

## 7. Intelligent Scope Analysis

Rather than dumping generic project checklists on every prompt, completeness checks in `extraction_service.py`, `analysis_service.py` (`_is_relevant_missing_specification`), and `domain_scope_service.py` trigger only when anchored by terms in the client's message (aside from universal `Budget range` and `Target deadline` checks):

- **Web Development:** Flags missing `Payment provider`, `Authentication method`, `Hosting and deployment environment`, and `Third-party integration details` when those capabilities are requested without concrete choices.
- **Mobile Applications:** Checks `Target mobile platform (Android or iOS)`, plus `Notification triggers and delivery service`, `Offline sync and conflict strategy`, `Device permissions and fallback behavior`, and `Backend API specification` when referenced.
- **AI/Data Science:** Checks `Data source`, `Data ownership and access permissions`, `Prediction target definition`, `Model evaluation criteria`, `Model deployment and monitoring plan`, and `Data privacy and compliance controls`.

For both AI-generated and deterministic scope outputs, `scope_grounding_service.py`, `scope_output_service.py`, and `domain_scope_service.py` (`refine_scope_outputs`) work together to allow grounded scoping paraphrasing while strictly rejecting invented vendors, prices, dates, technologies, or performance SLAs, applying item-level partial fallback if needed, stripping internal IDs (`requirement-*`, `missing-*`, `conflict-*`), deduplicating questions without losing distinct details, ranking priorities (`Blocking` > `Important` > `Minor`), ensuring missing-gap coverage, and keeping `Open questions` in `ProjectBrief` synchronized.

---

## 8. User Workflow

```text
1. Paste Request & Choose Domain (Web / Mobile / AI-Data Science) or Preview Demo
        │
        ▼
2. Analyze Request ──► Mode Banner (AI analysis / Local fallback / Demo) + Fallback Stage Notice
        │
        ▼
3. Inspect Requirements Side by Side
   ├── Search by keyword + Filter by Status, Category, and Review State
   ├── Click "Show in source" for single or multi-span highlighting in read-only source
   └── Act per item: Accept · Needs clarification · Reject · Edit wording · Reset review
        │
        ▼
4. Resolve Scope Context
   ├── Filter "Questions to ask" (All / Blocking / Important / Minor) with rationales
   └── Check off "Deliverables checklist" items & track completion progress
        │
        ▼
5. Edit, Persist & Export 11-Section Project Brief
   ├── Auto-saved in browser localStorage (with confirmation-guarded "Clear saved draft")
   ├── Edit brief manually or apply requirement reviews into brief
   └── Copy brief · Export Markdown (.md) · Export JSON (.json) · Download PDF (.pdf)
```

---

## 9. Technology Stack

| Layer | Technologies | Role |
|---|---|---|
| **Frontend** | React, Vite, Tailwind CSS v4, JavaScript | Single-page review workspace, filters, local draft persistence, client-side exports |
| **Client PDF** | `jspdf` | Multi-page A4 brief generation with built-in fonts |
| **Backend** | Python (3.12+ in Render / CI), FastAPI, Pydantic v2, `uvicorn`, `python-dotenv`, `httpx` | Request validation, CORS, SQLite fixed-window rate limiter, extraction/verification/scope pipeline |
| **AI Provider** | Custom `TextGenerator` protocol (`gemini_provider.py` over HTTPS REST + `mock_provider.py`) | Structured JSON calls for extraction, semantic verification, and optional scope synthesis with bounded retries |
| **Testing & QA** | `pytest`, Vitest, React Testing Library, `@testing-library/user-event`, `jsdom`, Playwright, `@axe-core/playwright` | Unit, API contract, offline benchmark, browser workflow, 5-viewport layout, and accessibility verification |
| **Hosting** | Vercel (static frontend), Render (Python Web Service) | Free-tier public deployment configured via `VITE_API_BASE_URL` and `render.yaml` |

---

## 10. System Architecture

```mermaid
flowchart TD
    U["Browser (React + Vite + Tailwind CSS)"]
    LS["Browser localStorage (briefready.workspaceDraft.v1)"]
    EXP["Client Exports (Copy Text · jsPDF · Markdown · JSON)"]
    DEMO["Static Demo Preview (demoData.js)"]

    API["FastAPI Backend (/api/v1/analyze, /api/v1/health)"]
    RL["SQLite Fixed-Window Rate Limiter (rate_limits.sqlite3)"]
    EXT["Extraction (Gemini JSON or local_fallback_extract)"]
    VER["Verification & Conflicts (evidence_matcher, requirement_conflict_service, semantic batch)"]
    SCP["Scope Pipeline (questions, deliverables, brief, domain_scope_service)"]
    GEM["Gemini REST API (Optional, Backend Env Key Only)"]

    U <-->|Auto-save & reload restore| LS
    U -->|Client-side export| EXP
    U -->|Offline Preview demo| DEMO
    U -->|HTTPS + Exact-origin CORS| API

    API --> RL
    RL --> EXT
    EXT <-->|Optional structured call| GEM
    EXT --> VER
    VER <-->|Bounded batch <= 12 items| GEM
    VER --> SCP
    SCP <-->|Optional validated scope draft| GEM
    SCP -->|AnalysisResponse JSON| U
```

No permanent application database, Redis cache, vector database, user authentication system, or external webhook integration is used.

---

## 11. Installation and Local Setup

**Prerequisites:** Node.js (20.19+ or 22.12+), Python 3.10+ (3.12 recommended), and Windows PowerShell (or equivalent shell).

From the repository root (`E:\project\National_Hackthon`):

### 1. Install Backend and Frontend Dependencies

```powershell
python -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Push-Location frontend
npm ci
Pop-Location
```

### 2. Configure Optional Environment Files

```powershell
Copy-Item .env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
```

The application starts and runs in deterministic `fallback` / `demo` modes without setting a `GEMINI_API_KEY`. Never commit `.env` files or place provider keys in `frontend/.env`.

### 3. Start Local Servers

Terminal 1 (FastAPI backend on `http://127.0.0.1:8000`):

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Terminal 2 (Vite dev server on `http://127.0.0.1:5173`):

```powershell
Set-Location frontend
npm run dev
```

Open `http://127.0.0.1:5173` in your browser, or view backend OpenAPI docs at `http://127.0.0.1:8000/docs`.

---

## 12. Environment Configuration

Variables supported by [config.py](backend/app/core/config.py), [.env.example](.env.example), and [render.yaml](render.yaml):

| Variable | Default / Example | Purpose |
|---|---|---|
| `ANALYSIS_MODE` | `auto` | `auto`, `ai`, `fallback`, or `demo`. `auto` uses Gemini when configured, else deterministic fallback. |
| `LLM_ENABLED` | `true` | Enables or disables external LLM provider calls in `auto`/`ai` modes. |
| `LLM_PROVIDER` | `gemini` | Active LLM adapter (`gemini` or `none`). |
| `GEMINI_API_KEY` | *(empty)* | Backend-only Gemini API secret. Never exposed in frontend or logs. |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Gemini model ID; inspect available models via `backend/scripts/list_gemini_models.py`. |
| `LLM_FALLBACK_TO_MOCK` | `true` | Falls back safely to deterministic local analysis on provider errors/invalid output. |
| `LLM_TIMEOUT_SECONDS` | `20` | Request timeout per Gemini call. |
| `LLM_MAX_RETRIES` / `LLM_MAX_BACKOFF_SECONDS` | `1` / `8` | Bounded retry attempts and max backoff respecting `Retry-After`. |
| `LLM_MAX_INPUT_CHARS` / `LLM_MAX_OUTPUT_TOKENS` | `12000` / `3072` | Input character limit for AI routing and output token limit. |
| `ANALYSIS_RATE_LIMIT_REQUESTS` / `ANALYSIS_RATE_LIMIT_WINDOW_SECONDS` | `30` / `60` | Fixed-window request cap per client IP key. |
| `ANALYSIS_RATE_LIMIT_DB` | `rate_limits.sqlite3` | SQLite file path for rate-limit counters. |
| `FRONTEND_ALLOWED_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated exact CORS origins (credentials disabled). |
| `VITE_API_BASE_URL` | *(empty locally; Render origin in Vercel)* | Frontend API base URL configured at Vite build time (no trailing slash). |

---

## 13. API Overview

- `GET /api/v1/health` — Returns `{"status": "healthy", "application": "BriefReady Intelligence", "version": "0.1.0"}` without requiring Gemini credentials.
- `GET /api/health` — Health alias polled by the frontend status indicator.
- `POST /api/v1/analyze` — Extracts, verifies, and compiles scope from an `AnalysisRequest`:

```json
{
  "original_text": "I need a website for my small online clothing business. Customers should browse products and place orders.",
  "domain": "web_development"
}
```

**Request & Response Contracts:**
- `original_text`: 1 to 20,000 characters, must contain non-whitespace text; extra fields are rejected (`extra="forbid"`).
- `domain`: `web_development`, `mobile_applications`, or `ai_data_science`.
- `AnalysisResponse`: returns `success`, `analysis_id`, `domain`, `demo_mode`, `execution_mode` (`ai` | `fallback` | `demo`), `mode_warning`, `verification_mode` (`semantic` | `deterministic` | `hybrid` | `demo`), `requirements` (each with `status`, `verification_outcome`, `evidence_quote`, `evidence_spans` containing `SourceSpan` offsets, `evidence_match_type`, `needs_human_review`), `clarification_questions`, `deliverables`, `project_brief` (11 sections), and `summary`.
- Validation errors, rate limits, fallback errors, and unexpected exceptions are sanitized (`422`, `429` with `Retry-After`, `500`, and `503` `analysis_unavailable` when local fallback cannot complete) without echoing private client input, exposing credentials, or substituting unrelated Demo data.

---

## 14. Testing and Quality Assurance

### Locally Verified Automated Suites (Offline / Mocked Gemini)

All automated suites below were executed locally against fallback mode and mocked provider responses (no live Gemini API calls were consumed):

| Check | Command | Latest Local Result |
|---|---|---|
| **Backend tests** | `.\backend\.venv\Scripts\python.exe -m pytest backend/tests/ -q` | **302 passed**, 0 failed *(2 pre-existing OpenTelemetry/Starlette deprecation warnings)* |
| **Frontend unit/component tests** | `npm test` (inside `frontend/`) | **46 passed** across `9` test files (`22.02s`) |
| **Production bundle build** | `npm run build` (inside `frontend/`) | **Passed** (`239` modules transformed cleanly in `513ms`) |
| **End-to-end, responsive & Axe** | `npm run test:e2e` (inside `frontend/`, local FastAPI + Vite) | **27 passed** (`46.2s`, `0` failed; covers 5 viewports `1440px`, `1280px`, `768px`, `390px`, `360px`, multi-page PDF, `.md`/`.json` exports, `localStorage` persistence & Preview isolation, select accessibility, scoped brief merge, 40-requirement filtering, performance budgets, CORS allowlist, and **0 critical/serious Axe violations**) |
| **Whitespace & diff hygiene** | `git diff --check` | **Passed** (exit code `0`) |

> **Important distinction:** These **375** local test passes (`302` backend + `46` Vitest + `27` Playwright/Axe) verify code behavior, API contracts, deterministic rules, UI state persistence, and mocked failure recovery locally. They do **not** validate live Gemini semantic accuracy after local Round 3 edits (`Steps 1–4`) or live production traffic by themselves.
>
> **Windows local E2E proxy note:** If `HTTP_PROXY` is set in PowerShell, set `$env:NO_PROXY='127.0.0.1,localhost'; $env:no_proxy='127.0.0.1,localhost'` before running `npm run test:e2e`.

### Deterministic Offline Benchmark Baseline (`benchmark/`)

An offline deterministic benchmark script (`benchmark/scripts/run_phase2_evaluation.py --splits development validation held_out`, with external Gemini calls disabled) processed **4,992 records** cleanly (`0` processing failures). Reported held-out baseline metrics remain unchanged from earlier deterministic measurements:

- **PROMISE+ binary classification (Functional vs. other, mapped task):** held-out macro F1 **0.534** (with 100% of checked non-empty quotes matching exact input substrings).
- **UStAI user story NFR presence:** held-out positive recall **0.152** (macro F1 **0.522**).
- **UStAI held-out cross-story conflict proxy pairs:** positive recall **0.000** (macro F1 **0.498**).

**Benchmark caveat:** These figures measure existing deterministic fallback heuristics on formal/LLM-generated academic datasets rather than natural client messages, and **do not constitute evidence of improved model accuracy** from Round 3 structural and workflow enhancements.

### Live Production Status vs. GitHub & Local Source Status

- **Live production HTTP checks (non-mutating):** `https://brief-ready-intelligence.vercel.app` (`200`), `https://briefready-intelligence-api.onrender.com/api/v1/health` (`200`, `{"status":"healthy","application":"BriefReady Intelligence","version":"0.1.0"}`), `/api/health` (`200`), `/docs` (`200`), and `OPTIONS /api/v1/analyze` CORS preflight for `https://brief-ready-intelligence.vercel.app` (`200`, explicit exact-origin header) are reachable and healthy. The public `/api/v1/health` endpoint does not expose a Git commit SHA, and no live Gemini `/api/v1/analyze` calls were executed during this audit.
- **GitHub `origin/main`:** Points to `9f56914` (`Remove final report PDF from repository`).
- **Local repository:** `HEAD` is at `eb78573` (`Fix deterministic extraction fallback reliability` — Round 3 Step 1), plus verified uncommitted local changes covering Round 3 Steps 2–4 (draft persistence & Preview isolation, question quality & deduplication, and role-based permission/action contradiction detection).

> **Deployment status note:** Local Round 3 Steps 1–4 improvements (`eb78573` plus uncommitted local changes) are verified locally and **await manual commit, push, and Render/Vercel redeployment**. They are **not** claimed as already live in production.

---

## 15. Deployment

The project uses split free-tier hosting:

- **Frontend (Vercel):** Static Vite build from `frontend/` (`npm run build` -> `dist/`) configured with build-time `VITE_API_BASE_URL=https://briefready-intelligence-api.onrender.com`.
- **Backend (Render):** Python Web Service defined in [render.yaml](render.yaml) (`rootDir: backend`, `pip install -r requirements.txt`, `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health check `/api/v1/health`).
- **Security & Secrets:** `GEMINI_API_KEY` is stored exclusively in Render server environment settings (never in Git or `VITE_*` variables), and `FRONTEND_ALLOWED_ORIGINS` restricts CORS to explicit Vercel/localhost origins without wildcards or cookies.

---

## 16. Known Limitations

- **Pending Deployment & Live Gemini Re-Evaluation:** Local Round 3 changes (`eb78573` and Steps 2–4 working-tree edits) have not yet been pushed to GitHub (`origin/main` is at `9f56914`) or redeployed to Vercel/Render, and live Gemini accuracy has not been re-tested after those edits (local suites use mocked providers or deterministic fallback).
- **Render Free-Tier Cold Starts & Ephemeral Disk:** Idle Render services sleep after 15 minutes, introducing cold-start latency on the first request; `rate_limits.sqlite3` is local to each container instance and resets across restarts or scaling.
- **Browser-Local Persistence Only:** Drafts (`briefready.workspaceDraft.v1`) live only in browser `localStorage`; there is no cloud database, cross-device sync, user authentication, or shared workspace history.
- **Gemini Quota & Token Boundaries:** AI mode depends on external Gemini free-tier quotas and model availability, with input capped at `LLM_MAX_INPUT_CHARS = 12,000` (and semantic verification chunks capped at `12` items / `36,000` prompt characters per batch; larger batches fall back cleanly to deterministic checks).
- **Fallback Semantic & Substring Limits:** Deterministic fallback is rule-based, misses implied context compared to an LLM, matches only the first occurrence via `str.find()` when identical phrases repeat, and yields `0.152` NFR positive recall / `0.000` conflict-pair recall on existing held-out benchmarks.
- **PDF Font & Accessibility Constraints:** `jsPDF` uses standard built-in Helvetica fonts and does not generate tagged PDFs for screen readers; non-Latin characters and emoji are replaced with `[Unicode text omitted from PDF; copy from the editable brief]` (use Copy brief, Markdown, or JSON exports when full Unicode is needed).
- **Read-Only Clarification Panel & Free-Form Brief Protection:** Reviewers cannot record client replies inside `ClarificationQuestions` to auto-resolve `"To be confirmed."` fields, and `manualEditedFields` intentionally preserves user prose inside manually edited brief fields (`timeline`, `budget`, etc.) rather than rewriting custom text automatically.
- **Heuristic Conflict Coverage Boundaries:** Deterministic role-action conflict detection targets common role/action/resource phrasing and scoped modifiers (`only if`, `unless`, `all` vs. `assigned to them`), so indirect or multi-sentence pronoun-based permission conflicts still require LLM or human review.
- **Benchmark Dataset Scope:** Held-out academic datasets (PROMISE+ formal requirements and UStAI synthetic user stories) do not replicate informal multi-turn client chats, and no multi-annotator human evaluation study has been conducted.

---

## 17. Future Roadmap

- **Deploy Latest Round 3 Build & Controlled Live Smoke Check:** Push verified changes to `main`, trigger Render/Vercel deploys, and verify live `/api/v1/health` and controlled Gemini execution.
- **Interactive Q&A Resolution Loop:** Allow capturing client answers directly inside clarification cards so resolved decisions automatically update `"To be confirmed."` brief sections and exports.
- **Unicode & Tagged PDF Export:** Bundle a lightweight Unicode font subset (or add optional server-side tagged PDF generation) so non-Latin requests export losslessly.
- **Multi-Annotator Real-Brief Evaluation:** Benchmark Gemini mode vs. deterministic fallback across annotated real informal client briefs.
- **Optional Multi-User Cloud Workspaces (Post-Hackathon):** Optional authentication, versioned brief history, shared client approval links, and task-tracker export integrations (Jira, Linear, Trello, Notion).

---

## 18. Project Structure

```text
BriefReady_Intelligence/
├── .github/workflows/ci.yml              # Backend pytest & frontend Vite/Playwright CI workflow
├── .env.example                          # Backend & local development environment template
├── README.md                             # Project documentation (this file)
├── render.yaml                           # Render free-tier Web Service Blueprint config
├── main_refined.tex                      # LaTeX source for Round 2 report PDF
├── BriefReady_Round1_Proposal_202311088.pdf
├── BriefReady_Round2_Report_202311088.pdf
├── backend/
│   ├── requirements.txt
│   ├── scripts/list_gemini_models.py     # Utility to inspect available Gemini models
│   ├── app/
│   │   ├── main.py                       # FastAPI app, CORS, root/health/analysis routers
│   │   ├── api/routes/                   # analysis.py (rate-limited POST /analyze), health.py
│   │   ├── core/config.py                # Typed dataclass settings
│   │   ├── providers/                    # base.py, gemini_provider.py, mock_provider.py
│   │   ├── schemas/                      # request, requirement (SourceSpan), evidence, question, deliverable, brief, response, etc.
│   │   └── services/                     # analysis_service, extraction_service, evidence_matcher,
│   │                                     # evidence_verification_service, contradiction_service,
│   │                                     # pairwise_conflict_service, requirement_conflict_service,
│   │                                     # question_generation_service, deliverable_generation_service,
│   │                                     # domain_scope_service, project_brief_service,
│   │                                     # scope_generation_service, scope_grounding_service,
│   │                                     # scope_output_service, rate_limit_service, etc.
│   └── tests/                            # pytest suites (API, verification, scope, Stage 1-4 & Steps 1, 3, 4 regressions)
└── frontend/
    ├── .env.example                      # Frontend VITE_API_BASE_URL placeholder
    ├── package.json
    ├── playwright.config.js
    ├── e2e/                              # workflow, stage3Workflow, step5Workflow, productionReadiness, performance specs
    └── src/
        ├── App.jsx
        ├── hooks/useAnalysis.js          # Request state, retry recovery, localStorage draft & Preview isolation
        ├── data/demoData.js              # Offline static demonstration dataset
        ├── services/                     # api.js, analysisService.js (response contract validation)
        ├── utils/                        # draftStorage.js, requirementReview.js (mergeBriefFields),
        │                                 # formatBrief.js, exportBriefPdf.js, draftPersistence.test.jsx,
        │                                 # stage3Features.test.jsx, step5WorkflowConsistency.test.jsx
        └── components/
            ├── brief/ProjectBrief.jsx    # 11-section brief viewer/editor + Copy/MD/JSON/PDF actions
            ├── checklist/DeliverablesChecklist.jsx
            ├── questions/ClarificationQuestions.jsx  # ClarificationQuestions + wrapping test
            ├── requirements/             # RequirementFilters, RequirementList, RequirementCard
            └── sections/                 # HeroSection, RequestInput, AnalysisWorkspace
```

---

## 19. Contribution and Project Information

- **Participant:** Yanshu Patel
- **Participation Type:** Individual (`Team Size: 1`)
- **Team Name / ID:** `202311088`
- **Role & Contribution:** Independently designed, architected, implemented, tested, benchmarked, and deployed BriefReady Intelligence—including the React/Vite/Tailwind frontend, FastAPI/Pydantic backend, Gemini provider abstraction, deterministic fallback & conflict-reconciliation pipeline, source-span verification, interactive review/persistence workflow, multi-format exports, automated test suites, and technical reports.
