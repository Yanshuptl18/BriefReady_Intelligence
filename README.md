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

## Model Evaluation & Comparison

We evaluated the deterministic rule-based baseline and four working free-tier Gemini models on the **exact same 30-case held-out `test` subset** (seed `20261228`, zero data leakage: 4 cases each across 6 software categories + 6 balanced NLI proxy pairs). All Gemini runs used strict AI mode (`LLM_FALLBACK_TO_MOCK=false`, `temperature=0`, `30/30` completed with `0` errors).

| Model | Extraction F1 (P / R) | Status Acc (Macro F1) | F/NFR Acc | SW Verif Acc | NLI Proxy Acc | Conflict F1 (FPR) | Quote Grounding | Clarif Cov (Blocking) | Mean / P95 Latency |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Rule-Based Fallback** *(local)* | **75.95%** (65.93% / 89.55%) | 83.33% (0.7870) | 84.00% | 83.33% | 33.33% | 88.89% (**0.00%**) | **100.00%** | 58.82% (85.71%) | **25.7 ms / 55.8 ms** |
| **gemini-3.5-flash-lite** *(default)* | 60.83% (44.00% / **98.51%**) | 87.88% (0.8275) | **96.77%** | 87.88% | **83.33%** | 88.89% (**0.00%**) | **100.00%** | 76.47% (85.71%) | **13.6 s** / 25.2 s |
| **gemini-flash-lite-latest** | 62.26% (45.52% / **98.51%**) | 92.42% (0.8836) | 90.32% | **92.42%** | **83.33%** | 88.89% (**0.00%**) | **100.00%** | 73.53% (85.71%) | 17.9 s / **24.3 s** |
| **gemini-3.1-flash-lite** | 55.46% (38.60% / **98.51%**) | **93.94% (0.9138)** | 90.32% | **92.42%** | **83.33%** | **90.91%** (6.25%) | 99.41% | **79.41% (100.00%)** | 18.7 s / 54.4 s |
| **gemini-3.1-flash-lite-preview** | 55.46% (38.60% / **98.51%**) | **93.94% (0.9138)** | 90.32% | **92.42%** | **83.33%** | **90.91%** (6.25%) | 99.41% | **79.41% (100.00%)** | 38.1 s / 103.3 s |

### Key Takeaways

- **Recommended production default (`gemini-3.5-flash-lite`):** Best balance of speed (13.6 s mean / 25.2 s P95), F/NFR accuracy (**96.77%**), NLI verification (**83.33%** vs. 33.33% rule-based), zero conflict false positives, **100.00%** exact quote grounding, and **0** hallucinated currencies/dates.
- **Highest status & conflict reasoning (`gemini-3.1-flash-lite`):** Leads on status accuracy (**93.94%**), conflict F1 (**90.91%**), and blocking clarification coverage (**100.00%**), with slower tail latency (54.4 s P95) and 1 extra conflict false positive (`6.25%` FPR). `gemini-3.1-flash-lite-preview` produced identical accuracy metrics at roughly 2× slower latency.
- **Why Gemini extraction F1 appears lower than rule-based:** All four Gemini models found **98.51%** of reference requirements (66/67 vs. 89.55% rule-based) and split multi-clause sentences into finer atomic requirements, which lowers strict 1-to-1 precision against coarser reference annotations.
- **Full 1,000-case rule-based baseline:** Across all 1,000 cases (`599` dev / `200` val / `201` test; 325 public-source, 65 transformed, 610 constructed; 0 duplicates, zero cross-split leakage), the deterministic fallback scored **78.00%** extraction F1, **85.39%** status accuracy (**0.8092** macro F1), **78.57%** strict conflict F1 (**0.00%** FPR), **87.82%** missing-info coverage, **100.00%** exact quote grounding (2,908/2,908), and **66.26 ms** P95 local latency.
- **Other free-tier models tested and excluded:** `gemini-4-hydrogen` timed out on full 3-stage pipeline calls (`http_503_analysis_unavailable`, 187–245 s); `gemini-3.5-flash`, `gemini-3.6-flash`, `gemini-3.7-flash`, `gemini-3.8-flash`, `gemini-3-flash-preview`, and `gemini-flash-latest` hit timeouts or errors; `gemini-4-neon` and `gemini-4-carbon` returned HTTP `429` quota errors; `gemini-2.5-flash`, `gemini-2.5-flash-lite`, `gemini-2.5-pro`, and `gemini-4-argon` returned HTTP `404` (unavailable to new users).
- **Evaluation caveats:** Live Gemini runs used a 30-case held-out subset rather than all 1,000 cases to stay within free-tier quotas, and benchmark labels currently include 0 locally signed-off human reviews.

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
