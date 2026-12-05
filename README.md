# BriefReady Intelligence

**Clarity before commitment. Evidence before assumptions.**

BriefReady Intelligence turns an informal project request into a structured, evidence-backed brief. It extracts candidate requirements, shows which client words support them, flags uncertainty, suggests questions, and gives the team a checklist and editable project brief to review.

Repository: [github.com/Yanshuptl18/BriefReady_Intelligence](https://github.com/Yanshuptl18/BriefReady_Intelligence)
Production frontend: [brief-ready-intelligence.vercel.app](https://brief-ready-intelligence.vercel.app) · Production backend health: [briefready-intelligence-api.onrender.com/api/v1/health](https://briefready-intelligence-api.onrender.com/api/v1/health)

## Problem and solution

Client requests often combine clear needs with vague language, contradictions, and unanswered decisions. Teams can mistake an assumption for agreed scope. BriefReady organizes what the client said, what remains uncertain, and what needs confirmation before work begins.

The generated brief is a review aid. A person should confirm uncertain requirements and scope with the client.

## Key features

- Supports web development, mobile applications, and AI/data science request domains.
- Classifies requirements as confirmed, unclear, or missing and separates status from evidence verification outcome.
- Shows source quotes, verification explanations, and human-review flags.
- Generates clarification questions tied to requirements and a traceable deliverables checklist.
- Builds a ten-section project brief with confirmed, unclear, missing, and explicitly excluded scope where supported by the request.
- Lets users filter requirements, update checklist progress, edit/reset/copy the brief, and export it as a PDF.
- Labels AI, deterministic fallback, and static demonstration output separately.

## Technology stack

- **Frontend:** React, Vite, Tailwind CSS, jsPDF
- **Backend:** Python, FastAPI, Pydantic
- **AI:** provider-independent text generation adapter with a Gemini REST provider
- **Testing:** pytest, Vitest, React Testing Library, Playwright, Axe
- **CI:** GitHub Actions
- **Deployment target:** Vercel static frontend and Render Python Web Service

## Architecture

```text
Browser: React + Vite
  ├── Reads VITE_API_BASE_URL at build time
  ├── Review UI and local brief/checklist state
  └── Client-side PDF export
          │ HTTPS, exact-origin CORS allowlist
          ▼
FastAPI + Pydantic
  ├── Provider-independent analysis workflow
  ├── Optional Gemini structured generation
  ├── Deterministic extraction and evidence validation
  └── Explicit pre-authored demo response
```

The application is stateless. Brief edits and checklist progress are held in browser memory and are not saved after refresh.

## AI, fallback, and demo modes

| Mode | Behavior |
| --- | --- |
| `ai` | Uses configured Gemini structured extraction, batched semantic verification when needed, and scope generation while the provider remains healthy. |
| `fallback` | Uses local deterministic extraction, source-quote matching, validation, clarification templates, checklist, and brief generation. No provider call is made. |
| `demo` | Returns pre-authored example data. It is visibly labeled and is not based on the submitted request. |
| `auto` | Uses Gemini when enabled and configured; otherwise it uses local fallback. Provider failures also fall back safely. |

Provider retries are bounded, use backoff/jitter, and respect `Retry-After` within a configured limit. The adapter handles rate limits, server errors, timeouts, network failures, malformed JSON, and invalid output. API keys stay on the backend and are not included in browser configuration or responses.

The requested deployment model is `gemini-3.5-flash-lite`. Check that it is available for your API key with `backend/scripts/list_gemini_models.py` before enabling AI. Do not assume unlimited Gemini quota. Free-tier data handling may make it unsuitable for confidential client requests; review Google's current [pricing and data-use terms](https://ai.google.dev/gemini-api/docs/pricing).

Deterministic fallback is conservative and may miss context. It is not as semantically accurate as LLM extraction. Demo output is not analysis of user input.

## Evidence verification

The backend accepts literal source quotes or safe whitespace/ASCII case normalization; it does not treat a paraphrase as an exact quote. When normalized wording matches, the response returns the corresponding original source substring. A quote absent from the request is removed and cannot support a confirmed requirement.

When semantic interpretation is needed in AI mode, eligible candidates are sent together in a bounded verification request. Pydantic validation and deterministic gates reject unknown IDs, invalid decisions, unsupported specificity, and ungrounded quotes. Partial, contradicted, missing, and ambiguous items remain distinct and are flagged for human review. Confidence values are uncalibrated estimates, not accuracy probabilities.

## API

- `GET /api/v1/health` — health status; requires no Gemini key.
- `POST /api/v1/analyze` — extracts and verifies scope.
- `GET /api/health` — legacy health alias used by the current frontend.

Example request:

```json
{
  "original_text": "I need a website for my bakery. Customers should see opening hours.",
  "domain": "web_development"
}
```

`original_text` must contain non-whitespace text and be no longer than 20,000 characters. `domain` must be `web_development`, `mobile_applications`, or `ai_data_science`. Responses include execution and verification modes, requirements, questions, deliverables, a project brief, and safe warnings where applicable. The backend returns sanitized validation errors without echoing client text.

## Install and run locally

Prerequisites: Node.js 20.19+ or 22.12+, Python 3.10+, and PowerShell on Windows.

From the repository root:

```powershell
python -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Set-Location frontend
npm ci
Set-Location ..
```

Start the backend in one terminal:

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Start the frontend in another terminal:

```powershell
Set-Location frontend
npm run dev
```

Open the Vite URL shown in the terminal (normally `http://127.0.0.1:5173`). FastAPI's interactive documentation is at `http://127.0.0.1:8000/docs`.

## Environment configuration

Copy the root `.env.example` to `backend/.env` for backend settings. Environment files are ignored by Git. The application can start and analyze requests without a Gemini key.

| Variable | Purpose |
| --- | --- |
| `ANALYSIS_MODE` | `auto`, `ai`, `fallback`, or `demo` |
| `LLM_ENABLED` | Enables provider use in AI/auto modes |
| `LLM_PROVIDER` | Provider adapter; currently `gemini` |
| `GEMINI_API_KEY` | Optional secret; backend environment only |
| `GEMINI_MODEL` | Model ID; deployment target is `gemini-3.5-flash-lite` |
| `LLM_TIMEOUT_SECONDS` | Provider request timeout (default `20`) |
| `LLM_MAX_RETRIES` | Bounded retry count (default `1`) |
| `LLM_MAX_BACKOFF_SECONDS` | Maximum retry delay (default `8`) |
| `LLM_MAX_INPUT_CHARS` | Provider input cap (default `12000`) |
| `LLM_MAX_OUTPUT_TOKENS` | Provider output cap (default `3072`) |
| `APP_NAME`, `APP_VERSION`, `DEBUG`, `API_PREFIX`, `LOG_LEVEL` | Application metadata and runtime settings |
| `FRONTEND_ALLOWED_ORIGINS` | Comma-separated exact CORS origins; credentials are disabled |
| `FRONTEND_URL`, `FRONTEND_URL_ALIAS` | Fallback CORS origins when the explicit allowlist is unset |
| `BACKEND_URL` | Vite development proxy target, read from the repository root |
| `VITE_API_BASE_URL` | Optional frontend API origin, set in `frontend/.env` or the Vercel build environment; no trailing slash or `/api` |

Use `ANALYSIS_MODE=fallback` and `LLM_ENABLED=false` to guarantee no external model call. Use `ANALYSIS_MODE=demo` to display the labeled static sample. `frontend/.env.example` contains only the frontend variable placeholder. Never put provider keys in a `VITE_*` variable.

The analysis API also supports `ANALYSIS_RATE_LIMIT_REQUESTS`, `ANALYSIS_RATE_LIMIT_WINDOW_SECONDS`, and `ANALYSIS_RATE_LIMIT_DB` (defaults: 30 requests per 60 seconds per client, stored in `rate_limits.sqlite3`). The SQLite store is shared by worker processes on one Render instance without Redis. Its state is local to that instance and resets when its ephemeral disk is replaced; multiple instances require a shared or edge-level limiter for a global quota.

## Testing

Backend tests (from the repository root):

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q
```

Frontend unit tests and build (from `frontend`):

```powershell
npm test
npm run build
```

Browser tests (install Chromium once):

```powershell
npx playwright install chromium
npm run test:e2e
```

The E2E suite starts an isolated local FastAPI service with Gemini credentials blank and fallback forced. It checks UI modes, error handling, brief editing and PDF output, no-key API flow, health, CORS, invalid/oversized input, keyboard focus, accessibility, five viewport widths, and fallback timing. GitHub Actions runs the backend suite on Ubuntu and the frontend tests/build/browser suite.

Latest local verification: all 174 backend tests passed, all 22 frontend unit tests passed, all 24 Playwright tests passed, and the Vite production build passed. The backend suite includes HTTP contract, rate-limit, health, and sanitized-error tests. Playwright exercised health, CORS, validation, no-key analysis, the clothing-store workflow, contradiction handling, brief editing, and PDF export against local test services. Tests use fallback mode or mocked responses; no live Gemini or production request was made. Remote CI was not run as part of this local change.

## Deployment (brief)

The production services are hosted on Vercel and Render at the links above. To publish code changes, push the reviewed branch to the GitHub repository and let the existing Vercel and Render projects build from their configured branch. Confirm the Vercel production build uses `VITE_API_BASE_URL=https://briefready-intelligence-api.onrender.com`, and that Render's `FRONTEND_ALLOWED_ORIGINS` includes `https://brief-ready-intelligence.vercel.app` plus any required preview origin. Keep Gemini credentials only in Render's backend environment. Check `/api/v1/health` after the backend redeploy. Free services may sleep or have quotas; Render documents a 15-minute idle spin-down and Vercel Hobby is for personal, non-commercial use ([Render limits](https://render.com/docs/free), [Vercel Hobby](https://vercel.com/docs/plans/hobby)).

## Known limitations

- Fallback is less semantically capable than LLM analysis and should be reviewed.
- Model confidence is not calibrated; generated requirements are candidates, not client approval.
- Demo mode is static and unrelated to submitted text.
- Brief edits and checklist progress are temporary browser state.
- Gemini free quotas and hosting free tiers have limits; uptime and cold-start timing are not guaranteed.
- Generated PDFs use standard built-in fonts. Unsupported scripts and emoji are replaced with a visible notice directing the reader to the editable brief; copy the original text from the app when full Unicode is required.
- Generated PDFs are not tagged for screen readers; the PDF export has less accessibility support than the interactive web interface.
- No authentication, database, saved projects, review history, or multi-user workspace is implemented.
- The production URLs are documented above, but a live Gemini request was not performed during local verification.
