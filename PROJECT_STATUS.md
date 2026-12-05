# Project Status

## Current phase

Phase 1 — Repository audit and project foundation.

## Completed

- Audited the workspace and reviewed the Round 1 proposal PDF and LaTeX source.
- Confirmed that the workspace previously contained only the proposal files, with no application code or Git repository metadata.
- Added a React + Vite + Tailwind frontend shell with a responsive placeholder home page and a frontend health-check service.
- Added a modular FastAPI backend with local CORS settings and `GET /api/health`.
- Added environment placeholders, secret exclusions, setup documentation, and health endpoint checks.
- Kept AI extraction inactive; the frontend states that analysis is not yet connected.
- Installed the frontend and backend dependencies; `npm run build` passed, both backend tests passed, `/api/health` returned the expected JSON, and the browser displayed “Backend connected.”

## Pending

- Connect a real provider through the planned provider-independent adapter.
- Add requirement, evidence-validation, question-planning, checklist, and brief workflows in later phases.
- Implement editing, clipboard copy, and PDF export in later phases.

## Known issues

- The request input is intentionally disabled until analysis is implemented.
- Installing npm packages requires access to the npm registry.
- This workspace is not currently a Git repository.
- The backend test run reports upstream deprecation warnings from the installed FastAPI/Starlette/httpx combination; both health tests pass.

## Architectural decisions

- Use the proposal's React, Vite, Tailwind CSS, Python, FastAPI, and Pydantic stack.
- Keep a single modular backend, with separate route, settings, schema, and service locations.
- Do not add a database or AI simulation in Phase 1.
- Use a Vite `/api` proxy for local frontend-to-backend health communication and configure FastAPI CORS for local development.
- Keep unresolved facts explicit and preserve human review in later workflows.

## Run commands

- Backend: `.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000` from the repository root.
- Frontend: `npm run dev` from `frontend/`.
- Frontend build: `npm run build` from `frontend/`.
- Backend checks: `.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q` from the repository root.

## Next recommended phase

Phase 2 — Define and validate the request/response schemas and build the provider-independent extraction interface, while keeping unsupported claims out of confirmed requirements. Do not configure a live provider until credentials and provider choice are ready.
