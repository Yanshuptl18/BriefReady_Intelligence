# BriefReady Intelligence — Hackathon Submission

**Tagline:** Clarity before commitment. Evidence before assumptions.

**Live application:** _Not deployed yet._ After manual deployment, replace this line with the Vercel URL: `https://YOUR-PROJECT.vercel.app`.

**Source repository:** [github.com/Yanshuptl18/BriefReady_Intelligence](https://github.com/Yanshuptl18/BriefReady_Intelligence)

## Problem

Client requests often arrive as informal messages that mix explicit needs, vague wording, contradictions, and missing decisions. Teams can mistake an assumption for an agreed requirement, leading to scope confusion and avoidable rework.

## Proposed solution

BriefReady Intelligence turns a client message into a structured, reviewable project brief. It extracts candidate requirements, links evidence to source wording, marks uncertain or unsupported items for human review, asks clarification questions, and assembles a traceable deliverables checklist and brief.

## Key features

- Select among web development, mobile applications, and AI/data science domains.
- Review requirements by confirmed, unclear, or missing status, with source evidence and verification explanation.
- Distinguish literal support, insufficient evidence, partial support, and contradiction; uncertain claims remain visible for human review.
- Ask focused clarification questions and connect deliverables to requirement IDs.
- Edit, save, cancel, reset, and copy the generated project brief in the current page.
- Export the brief as a locally generated PDF.
- Clearly label AI, local fallback, and static demonstration modes.

## System architecture

```text
Browser (React + Vite on Vercel)
        │ HTTPS, VITE_API_BASE_URL
        ▼
FastAPI + Pydantic on Render
        ├── Gemini REST adapter (optional, server-side key only)
        ├── Deterministic local extraction and validation fallback
        └── Pre-authored, clearly labeled demo response
```

The browser talks directly to the FastAPI API. FastAPI's configurable CORS allowlist accepts the exact production Vercel origin. The app is stateless; brief edits and checklist state live in page memory.

## Technology stack

- Frontend: React, Vite, Tailwind CSS, jsPDF.
- Backend: Python, FastAPI, Pydantic.
- AI integration: provider-independent text generation interface with a Gemini REST adapter.
- Hosting target: Vercel static frontend and Render Python web service.
- Testing: Vitest, React Testing Library, Playwright, Axe, pytest, and GitHub Actions.

## AI implementation

When enabled and configured, the backend sends a structured extraction request to the configured Gemini model, optionally performs batched semantic evidence verification, then generates scope questions and brief material through a provider-independent adapter. Output is parsed against Pydantic schemas and checked locally. Evidence quotes must match source text; unsupported or uncertain items are not silently upgraded to confirmed requirements.

No API key is included in the frontend or source configuration. The target model configured for deployment is `gemini-3.5-flash-lite`; Gemini calls remain optional.

## Evidence verification

The backend first checks quote presence and permits only safe whitespace/ASCII case normalization. It returns the corresponding original source slice, rather than accepting paraphrase as a literal quote. When semantic interpretation is needed, the verifier receives batched candidates and can downgrade unsupported specificity or mark a requirement partially supported or contradicted. The model's decision is not treated as ground truth: uncertain claims are flagged for human review.

## Reliability and fallback

- AI, deterministic fallback, and demo are separate execution modes and each response reports its mode.
- Gemini request retries are bounded; timeouts, quota/rate limits, network failures, invalid JSON, and malformed responses safely trigger local behavior.
- Without a Gemini key, the default `auto` mode uses local fallback. `fallback` prevents provider calls; `demo` returns static, labeled sample data.
- Deterministic fallback is conservative and may miss context. It is not as semantically accurate as LLM extraction.
- Demo output is not analysis of the submitted request.

## Testing results

Latest completed local Phase 8 checks:

- Frontend unit tests: 18 passed.
- Backend service tests: 79 passed.
- Playwright end-to-end tests: 20 passed, including real local health/CORS/validation/fallback HTTP requests without Gemini credentials, PDF download, accessibility, keyboard focus, mobile widths, and fallback response timing.
- Production Vite build: passed.
- Axe: no critical or serious violations on input/results screens.
- `git diff --check`: passed.

Limitations: 16 HTTP tests using TestClient were not runnable on the local Python 3.14 Windows environment because the test harness stalled initializing its local asyncio socket pair. The same endpoints were exercised through a real Uvicorn HTTP process. GitHub Actions is configured for the complete backend suite on Ubuntu/Python 3.12, but a remote run has not been performed. No live Gemini call or public deployment has been tested.

## Deployment architecture and status

Target deployment is a Render Web Service using `backend` as root and Vercel using `frontend` as root. The app is prepared with `render.yaml`, backend binds to Render's `$PORT`, and the Vite frontend reads `VITE_API_BASE_URL`. Deployment has **not** been performed; public checks remain pending. Free hosting can have quotas and cold starts, and Gemini access is rate-limited. See [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) for exact settings and the post-deploy checklist.

## Known limitations

- Fallback uses conservative deterministic extraction and can miss nuance.
- AI confidence is not calibrated; a human must confirm project scope.
- User edits and checklist progress are temporary and are lost on refresh.
- Demo mode is static and intentionally not request-specific.
- Free-tier services have usage caps and may sleep; no uptime or response-time guarantee is claimed.
- The service currently has no database, authentication, persistent review history, or multi-user workspace.

## Three future improvements

1. Add optional authenticated projects with durable, consent-based brief and checklist persistence.
2. Add an explicit client review-and-approval workflow with version history and traceable scope changes.
3. Add richer evaluation fixtures and calibrated quality monitoring for requirement extraction and evidence decisions, while preserving human review.

## How judges can test

Use the published Vercel URL after deployment. Submit a request with explicit features, a vague timeline, and a missing decision; inspect source quotes and review flags; change filters and checklist items; edit and reset the brief; download the PDF. Test fallback with the backend set to `fallback` or with Gemini credentials absent. Test demo only after setting `ANALYSIS_MODE=demo`, and confirm that the page labels it as pre-authored data. Do not interpret fallback as Gemini analysis.

Before deployment, use the local no-key instructions in [EVALUATION_GUIDE.md](EVALUATION_GUIDE.md). Public production checks must be completed against the actual URLs; this guide does not claim they have passed.
