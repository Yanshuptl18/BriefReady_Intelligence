# Project Status

## Current phase

Phase 8 — integration, reliability, performance, accessibility, and security checks are complete locally. No deployment or Phase 9 work was started.

## Delivered

- Completed the Phase 7 API-backed review flow: the React frontend calls FastAPI, reports AI/fallback/demo modes accurately, supports filters, checklist state, brief editing, clipboard copy, and PDF export.
- Added Playwright end-to-end coverage against both mocked responses and a real local FastAPI process configured in fallback mode with no credentials.
- Added a three-size fallback performance smoke check, real PDF file validation, keyboard focus validation, Axe checks, and viewport overflow checks at 1440, 1280, 768, 390, and 360 px.
- Fixed an accessibility issue found in the Phase 8 scan by darkening low-contrast text colors. Axe reports no critical or serious violations on input and results screens.
- Added a prompt-injection regression test that checks the user message remains untrusted data, and excludes test artifacts from Git.
- Added a GitHub Actions CI workflow for the complete backend suite, frontend unit tests, production build, and Playwright workflow without Gemini credentials.
- Added [BASELINE_REPORT.md](BASELINE_REPORT.md) and [EVALUATION_GUIDE.md](EVALUATION_GUIDE.md).

## Verification results

| Check | Result |
| --- | --- |
| Frontend unit tests | Pass — 18 tests |
| Frontend production build | Pass |
| Backend service tests | Pass — 79 tests |
| Browser E2E | Pass — 15 tests |
| No-key, real HTTP fallback | Pass — exercised through Uvicorn and Chromium |
| Accessibility | Pass — no serious or critical Axe violations; keyboard focus visible |
| Responsive overflow | Pass — 1440, 1280, 768, 390, 360 px |
| Local fallback performance | Pass — 30 chars: 32 ms; 1,075 chars: 14 ms; 17,200 chars: 68 ms in this run |
| Diff whitespace check | Pass — `git diff --check` |
| Backend HTTP unit tests | Not run locally — 16 TestClient cases stall during Python 3.14 Windows asyncio socket-pair setup, before the request handler |
| GitHub Actions | Added, not run remotely in this environment |
| Deployment | Not performed |

The fallback timings are one local smoke run, not a performance guarantee. The full backend test suite remains wired into the Ubuntu CI job; CI results are pending an actual GitHub Actions run.

## Known limitations

- Local deterministic fallback is conservative and may miss context; it is not semantically as accurate as LLM extraction.
- The HTTP unit tests need a compatible runner. The app's actual HTTP endpoint did succeed locally through Uvicorn in fallback mode, independent of TestClient.
- AI mode still requires a valid server-side Gemini configuration. No live Gemini request was made during these checks.
- Brief edits and checklist state are held in browser memory and are not persisted after refresh.
