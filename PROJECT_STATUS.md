# Project Status

## Current phase

Phase 6 — Clarification questions, traceable deliverables, and structured project briefs are implemented.

## Completed

- Added deterministic question, deliverable, and project brief generation services that consume the Phase 5 verified requirements without rerunning extraction or changing their status/outcome.
- Added one batched provider-independent Gemini scope-generation request for healthy AI runs. It receives the compact verified requirement set, not the full client message again. Pydantic validates the returned JSON; invalid references, unsupported wording, contradicted scope, and unverified quotes are ignored.
- Added client-friendly questions with priority, reason, expected clarification, related requirement ID, and human-review flag. Missing payment-provider questions are blocking when payment integration is confirmed; deadlines and budgets are important planning decisions; smaller ambiguities are minor.
- Added checklist items that are incomplete by default, cite source quotes when available, refer to requirement IDs, and visibly require confirmation for uncertain/missing scope. No provider or feature is invented to fill a gap.
- Added a brief renderer that labels included, unclear/missing, and explicitly excluded scope; includes source quotes and requirement IDs; keeps vague timeline wording separate from a real deadline; and uses `To be confirmed.` for missing budget/timeline.
- Preserved execution and verification modes. AI scope-generation errors use local templates and a safe warning; fallback uses local generation only; demo stays pre-authored and visibly labeled.
- Kept all frontend files and private proposal/PDF/LaTeX/bibliography files unchanged. The Phase 6 response fields are additive and the existing ten project-brief keys remain intact.
- Updated README and API contract with generation rules, traceability, fallback behavior, and two complete original-request/scope-output examples.

## Verification

- Full collection: 96 backend tests.
- 78 tests passed with `test_analysis_api.py` and `test_health.py` excluded because their `TestClient` requests cannot initialize the local Windows asyncio socket pair in this restricted environment.
- Two additional non-HTTP demo tests from `test_analysis_api.py` passed. Total executed: 80 passed, 0 failed. Sixteen HTTP endpoint tests were not executable here.
- Investigated the Windows issue. The stall occurs before the FastAPI request handler runs: `TestClient` starts an AnyIO portal, and Python 3.14's Windows event loop blocks in `socket._fallback_socketpair()` while accepting the local socket pair. The in-memory `httpx.ASGITransport` alternative also stalled during asyncio startup when tried with the Windows selector policy. This is an environment restriction, not application route code. Existing HTTP tests were preserved and not weakened or skipped in source.
- New scope-generation tests cover missing/unclear/conflicting questions, priorities, duplicate suppression, valid requirement references, checklist traceability and completion defaults, unsupported vendor/GPS exclusion, brief grounding, AI success, invalid output, quota fallback, execution-mode preservation, and Pydantic response validation.
- All providers are mocked in automated tests. No live Gemini request was made. `git diff --check` is run at final review.

## Known limitations

- The deterministic templates are conservative and may omit context; they are not semantically as accurate as LLM extraction.
- Gemini's natural-language draft is used only for questions and selected overview/objective wording after reference and vocabulary checks. Checklist contents and uncertainty sections are rendered locally from verified requirements.
- If Gemini is unavailable or semantic verification already failed, Phase 6 scope generation remains local and does not make an additional request. The API keeps the extraction execution mode and identifies local scope generation in its summary/warning.
- The frontend remains on its bundled demo workflow and does not display or consume the new backend data.
- TestClient HTTP tests need to be rerun in a normal Windows environment or CI runner that allows the event loop's local socket pair; the tests remain present.

## Recommended Phase 7

Connect the frontend to the analysis API, display execution/verification modes and source references, and add a review/edit workflow for uncertain requirements, questions, and deliverables. Preserve the demo/no-key path. Do not start this phase until approved.
