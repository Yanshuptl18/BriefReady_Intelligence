# Phase 8 Baseline Report

Baseline captured before Phase 8 checks and fixes, on the local Windows development environment.

## Environment

- Windows, Python 3.14.0
- FastAPI 0.165.1, Starlette 1.10.0, HTTPX 0.29.0
- Frontend package versions are pinned through `frontend/package-lock.json`
- Gemini credentials were not used for the baseline or final automated tests.

## Baseline results

- Frontend unit suite: 18 passed across 3 test files.
- Vite production build: passed; PDF code was lazy loaded and there were no bundle warnings.
- Backend collection: 96 tests collected. Seventy-eight tests passed when the HTTP `test_analysis_api.py` and `test_health.py` modules were excluded; two additional non-HTTP demo checks passed separately. Total executed: 80 passed, 0 failed. Sixteen HTTP tests could not be executed locally.
- The local HTTP test stall occurred during TestClient/AnyIO event-loop startup while Python 3.14 on Windows initialized its local socket pair, before application request handling. The `httpx.ASGITransport` test alternative also stalled during local asyncio startup.

## Phase 8 final checks

- Frontend unit suite: 18 passed.
- Production build: passed.
- Backend service suite, including the Phase 8 prompt-injection regression: 79 passed.
- Playwright: 15 passed. Tests include mode labels, API-backed screens, filters/checklist reset, brief editing/copy/PDF, safe network failure, actual local fallback HTTP, accessibility, keyboard focus, and five viewport widths.
- Actual fallback HTTP integration: passed with `ANALYSIS_MODE=fallback`, `LLM_ENABLED=false`, and blank Gemini settings. No account or key needed.
- Axe: no critical or serious violations on input and results screens.
- Local fallback response times measured through HTTP: 30 characters in 32 ms, 1,075 characters in 14 ms, and 17,200 characters in 68 ms. These are a single smoke run in this environment, not an SLA or comparative benchmark.
- `git diff --check`: passed.
- CI workflow: added for full backend, frontend, build, and browser runs on Ubuntu; not executed remotely here.

## Issues found and handled

1. Playwright's desktop Chromium launch did not work within the default loopback sandbox; the browser suite was executed with local loopback access.
2. Vitest initially discovered the Playwright spec files. Vitest now excludes `e2e/**`.
3. The constrained Windows runner exhausted Node memory when browser/unit workers ran concurrently. Playwright now uses one worker, which also makes the integration results deterministic.
4. Axe found low-contrast text in the input and review screens. Text colors were darkened, and the same two-screen audit now passes.
5. A browser test retained an earlier mocked response when it intended to use a clean response. The test fixture is now reset for the second analysis.

## Not verified here

- The 16 local TestClient HTTP cases remain unexecuted due to the Windows/Python test-harness stall. The same endpoint is covered through a real Uvicorn HTTP process by Playwright. The complete backend suite is included in CI, but no remote CI result is available yet.
- No live Gemini request, deployment, or production hosting test was performed.
