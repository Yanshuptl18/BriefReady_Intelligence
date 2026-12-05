# BriefReady Intelligence Deployment Guide

This guide prepares the existing monorepo for a manually initiated deployment: React/Vite static frontend on Vercel and FastAPI on Render. Nothing has been deployed or connected to an external account. The deployment is not complete until you push the reviewed changes, create the services, configure the final origins, and run the public checks below.

## Files and settings in this repository

- Render Blueprint: [`render.yaml`](render.yaml), at the repository root.
- Backend root: `backend/`; entry point: `app.main:app`.
- Backend dependencies: `backend/requirements.txt`.
- Backend health route: `/api/v1/health` (the older `/api/health` alias also exists for the current frontend).
- Analyze route: `/api/v1/analyze`.
- Frontend root: `frontend/`; Vite build output: `frontend/dist`.
- Frontend API URL is read from `VITE_API_BASE_URL` during Vite build. Set it to the Render origin only; do not add `/api` to the value.
- Backend's CORS allowlist is `FRONTEND_ALLOWED_ORIGINS`, a comma-separated list of exact origins. CORS credentials are disabled.
- Local versions observed: Python 3.14.0, Node.js 22.14.0, npm 10.9.2. Backend dependencies are declared in `backend/requirements.txt`; frontend dependencies are locked in `frontend/package-lock.json`. Render is pinned to Python 3.12.11 to match the existing Ubuntu CI major/minor line.

There is no `vercel.json` because the Vercel dashboard's Vite preset already supplies the correct build settings. No Docker, database, or extra service is needed.

## Render backend

### Create from the Blueprint

1. Push the reviewed repository to the GitHub repository [`Yanshuptl18/BriefReady_Intelligence`](https://github.com/Yanshuptl18/BriefReady_Intelligence). This guide does not push changes.
2. In Render, choose **New → Blueprint** and connect `Yanshuptl18/BriefReady_Intelligence`.
3. Select the branch you will use for the submission, then apply the Blueprint from the repository root. Render reads `render.yaml`; inspect the proposed service before creating it.
4. The Blueprint sets the following values:

   | Setting | Value |
   | --- | --- |
   | Service | `briefready-intelligence-api` |
   | Runtime | Python |
   | Plan | Free |
   | Root directory | `backend` |
   | Build command | `pip install -r requirements.txt` |
   | Start command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
   | Health check | `/api/v1/health` |
   | Python | `3.12.11` |

   The start command binds to all interfaces and uses Render's injected `PORT`; no local `.env` file is required.

5. After the first deploy, open the service's **Settings** or **Environment** page and copy its public `https://<service>.onrender.com` origin. This is the backend URL.
6. Check the versioned health route:

   ```text
   https://<service>.onrender.com/api/v1/health
   ```

   Expected JSON includes `status: "healthy"`, the application name, and version. Health does not require Gemini credentials.

### Backend environment variables

The Blueprint defines the non-secret application settings from the existing `backend/app/core/config.py`. Configure the following in Render's Environment page; never commit them:

| Variable | Value / purpose |
| --- | --- |
| `ANALYSIS_MODE` | `auto` for Gemini when configured, otherwise automatic local fallback; use `fallback` to prevent provider calls or `demo` for static demonstration output |
| `LLM_ENABLED` | `true` to permit provider calls in `auto`/`ai` mode; set `false` to force fallback |
| `LLM_PROVIDER` | `gemini` |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` (the model name specified for this project) |
| `GEMINI_API_KEY` | Optional secret. Add through Render's secret environment UI only. Leave unset/empty for no-key fallback. |
| `FRONTEND_ALLOWED_ORIGINS` | Exact comma-separated origins. Replace the Blueprint's local origins with the final Vercel origin after Vercel assigns it; see Final connection. |
| `FRONTEND_URL`, `FRONTEND_URL_ALIAS` | Legacy fallback origins used only when `FRONTEND_ALLOWED_ORIGINS` is empty; the Blueprint sets the explicit allowlist instead. |
| `LLM_FALLBACK_TO_MOCK` | `true`; keeps the configured safe provider failure behavior |
| `DEBUG` | `false` |
| `API_PREFIX` | `/api/v1` |
| `LOG_LEVEL` | `INFO` |
| `LLM_TIMEOUT_SECONDS` | `20` |
| `LLM_MAX_RETRIES` | `1` |
| `LLM_MAX_BACKOFF_SECONDS` | `8` |
| `LLM_MAX_INPUT_CHARS` | `12000` |
| `LLM_MAX_OUTPUT_TOKENS` | `3072` |

`PORT` is supplied by Render at runtime and is consumed directly by the Blueprint's start command; do not set a fixed port in the app.

Do not add a `VITE_` variable or Gemini key to Render's frontend build settings. To enable Gemini after fallback deployment, add the key in Render, keep the model ID above, and redeploy. Automated tests use mock providers and never make paid or live Gemini calls. Gemini limits vary by model, project, and account; monitor Google AI Studio usage and leave the backend fallback enabled. The application never represents fallback output as AI output.

Before enabling Gemini, verify that `gemini-3.5-flash-lite` appears for your API key by running `python backend/scripts/list_gemini_models.py` locally with the key in a private environment. No live generation call was used during this preparation. If the key pasted earlier in this chat is the one you planned to use, rotate it before putting a key in production; do not reuse or paste the old value. On Google's free Gemini API tier, submitted content may be used to improve Google products, so do not send confidential client material unless that data handling is acceptable. Review the current [Gemini pricing and data-use terms](https://ai.google.dev/gemini-api/docs/pricing) and the account's rate limits before use.

To run the pre-authored example for evaluation, set `ANALYSIS_MODE=demo` and redeploy; restore `auto` afterward. In demo mode, the API serves demonstration data for each analysis request rather than analyzing submitted text.

## Vercel frontend

1. Push the reviewed changes to GitHub first (manually, after review).
2. In Vercel choose **Add New → Project**, import `Yanshuptl18/BriefReady_Intelligence`, and select the repository.
3. Set **Root Directory** to `frontend` and enable the root-directory setting.
4. Select the Vite preset, or use these values if Vercel does not detect it:

   | Setting | Value |
   | --- | --- |
   | Framework preset | Vite |
   | Install command | `npm install` (or Vercel's detected npm install) |
   | Build command | `npm run build` |
   | Output directory | `dist` |
   | Node.js version | `22.x` (same tested major as local Node 22.14.0 and CI) |

   The repository includes `frontend/package-lock.json`; Vercel may use `npm ci` for a clean install.

5. Under environment variables, add `VITE_API_BASE_URL` for the **Production** environment and set it to the backend origin copied from Render, for example `https://briefready-intelligence-api.onrender.com`. Do not include a trailing slash, `/api`, or any secret. Vite embeds this public URL into the built browser assets, so set it before the production build.
6. Deploy. Copy the production URL Vercel assigns, such as `https://<project>.vercel.app`.

Vercel's standard Vite preset uses `npm run build` and `dist`; setting the project root to `frontend` makes those paths relative to the frontend. [Vercel Vite documentation](https://vercel.com/docs/frameworks/frontend/vite), [Vercel build settings](https://vercel.com/docs/builds/configure-a-build).

## Final connection: allow the Vercel origin

After Vercel assigns the production domain:

1. Open the Render backend service's Environment page.
2. Replace `FRONTEND_ALLOWED_ORIGINS` with the exact production origin, for example `https://briefready-intelligence.vercel.app`. You may retain local development origins as comma-separated entries if you need them. Do not use `*`, add a path, or include a trailing slash.
3. Save the variable and let Render redeploy/restart the backend.
4. Confirm `/api/v1/health` still responds, then open the Vercel page and submit an analysis. The frontend calls `/api/health` and `/api/v1/analyze` against `VITE_API_BASE_URL`.

The service CORS middleware reads the configurable allowlist and does not enable credentialed cross-origin requests. The final public URL is not known yet, so it is intentionally not guessed or written into the Blueprint.

## Free-tier and reliability notes

- Render Free web services spin down after 15 minutes without inbound traffic; the next request can take about a minute to wake. Free instance hours are shared within the workspace (currently 750 per calendar month). Render describes Free instances as suitable for testing and hobby projects, not production; local filesystem changes are ephemeral. Check current limits before creation and do not upgrade or enable a paid plan for this setup. [Render Free services and limits](https://render.com/docs/free), [Render FAQ](https://render.com/docs/faq).
- Vercel Hobby is free for personal, non-commercial use and has usage caps; exceeding caps may make the project wait for the next usage period. Confirm the current plan terms are suitable for your hackathon use before importing. [Vercel Hobby plan](https://vercel.com/docs/plans/hobby), [Vercel fair use](https://vercel.com/docs/limits/fair-use-guidelines).
- Gemini free access and request quotas depend on the model and project and may change. A configured key does not guarantee unlimited calls. If the key is absent, quota is exhausted, or Gemini is unavailable, `auto` falls back locally; deterministic fallback is less semantically capable than an LLM. [Gemini API pricing and tiers](https://ai.google.dev/gemini-api/docs/pricing).
- No uptime, cold-start time, unlimited model calls, or free hosting guarantee is made.

## After you deploy: public smoke checklist

Run each check yourself against the actual public frontend and backend. These checks are **pending**; no public URLs exist in this repository yet.

1. Frontend loads publicly.
2. Backend `/api/v1/health` responds.
3. Frontend successfully connects to backend.
4. Demo analysis works.
5. Fallback analysis works without Gemini credentials.
6. Gemini analysis works when credentials and quota are available (optional; do not enable billing solely for this test).
7. Requirement status classification works.
8. Evidence verification works.
9. Clarification questions appear.
10. Deliverables checklist works.
11. Editable project brief works.
12. PDF export downloads and opens.
13. Error handling is understandable when backend or Gemini is unavailable.
14. Mobile layout works.
15. Browser source/bundle and network responses expose no secrets.
