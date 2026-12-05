# Project Status

## Current phase

Phase 9 — production deployment preparation and hackathon submission documentation are complete locally. The app has **not** been deployed. No external accounts were changed, and no commit or push was made.

## Deployment preparation

- Added `render.yaml` for a free Render Python Web Service with `backend` root, `app.main:app`, `$PORT` binding on `0.0.0.0`, `/api/v1/health` health check, Python 3.12.11, and the project's existing environment variables.
- Kept Gemini server-only and optional. The Blueprint contains the requested model ID but no key; without a key the backend can start and `auto` uses local fallback.
- Confirmed `FRONTEND_ALLOWED_ORIGINS` is configurable, credentialed CORS is disabled, and production must add the final exact Vercel origin before frontend requests will work.
- Confirmed the frontend reads `VITE_API_BASE_URL` and calls the legacy health alias plus `/api/v1/analyze`.
- Updated environment examples with placeholders and no real credentials.
- Did not add `vercel.json`; Vercel's Vite project settings are sufficient for this static frontend.
- Added [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) and [SUBMISSION_GUIDE.md](SUBMISSION_GUIDE.md), and updated README.

## Verification

| Check | Result |
| --- | --- |
| Local backend service tests | Pass — 79 service tests plus 2 direct demo tests; 16 HTTP TestClient tests remain unavailable on this Windows runner |
| Frontend unit tests | Pass — 18 |
| Frontend lockfile install | Pass — clean `npm ci` completed with 0 reported vulnerabilities in an isolated copy; in-place reinstall initially hit a Windows lock on stale native dependency files |
| Production build | Pass — Vite production build from the repository's `frontend` directory |
| Playwright | Pass — 20 tests |
| Versioned health, CORS, invalid/oversized input, and no-key fallback | Pass — tested over real local Uvicorn HTTP; exact allowed origin succeeds, other origin receives no CORS allow header |
| Production bundle checks | Pass — no API-key patterns or localhost backend URL found |
| Render Blueprint | Pass — parsed as YAML; not applied to an account |
| GitHub Actions | Workflow is configured but remote results are pending; changes were not pushed |
| Deployment/public URLs | Not performed; public validation is pending |

Phase 8 local testing limitations remain in [BASELINE_REPORT.md](BASELINE_REPORT.md). The Windows Python 3.14 TestClient socket-pair issue is not considered an application HTTP failure; the production-readiness browser suite exercises a real HTTP server.

## Security review

- `.env`, `.env.*`, and private documents with `.pdf`/`.tex`/`.bib` extensions are ignored; tracked-file review found only placeholder environment examples and no tracked secrets or private proposal artifacts.
- The Phase 9 tracked changes contain no API-key pattern. `render.yaml` has no Gemini key; add one only to Render's backend secret environment if desired.
- Frontend environment exposes only the public backend origin. The key is never a `VITE_` variable.
- Health responses are available without credentials. CORS is an exact configurable allowlist with credentials disabled.
- Completion logs include analysis ID, provider/model labels, mode, duration, and outcome, not source text or credentials. Provider error strings are sanitized before surfacing.
- No local PDF or LaTeX files were removed.
- A Windows-held native binary prevented removing the previous generated dependency directory after the in-place `npm ci` attempt. A fresh install was completed in isolation, its dependencies were restored to `frontend/node_modules`, and frontend tests/build/E2E passed there; the stale `frontend/node_modules.phase9-held/` directory is ignored by Git and is not part of deployment.

## Remaining manual steps

1. Review and push the local changes yourself; no commit or push has been made.
2. Create the Render Blueprint service from `render.yaml`, then note its URL.
3. Import the repository to Vercel with root `frontend`, set Production `VITE_API_BASE_URL` to the Render origin, and deploy.
4. Add the exact Vercel origin to Render `FRONTEND_ALLOWED_ORIGINS` and redeploy.
5. Follow every item in the public smoke checklist in [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md). Until then, no public production check is marked passed.

Suggested commit message: `prepare production deployment and hackathon submission`.
