# Project Status

## Current phase

Phase 5 — Evidence matching, batched semantic verification, final requirement classification, and human-review flags are complete.

## Completed

- Added a dedicated evidence matcher. It checks literal source substrings first, then only safe whitespace normalization and ASCII case differences. It returns source offsets and match type; paraphrases do not count as quotes.
- Added a provider-independent semantic verification service using the Phase 4 `TextGenerator` interface. It batches at most 12 evidence-bearing candidates into one call and validates every result with Pydantic, including IDs, enums, confidence bounds, and source quotes.
- Added deterministic gates before accepting semantic output. Missing or invalid quotes cannot be supported; unsupported numbers, implementation details, and vague wording are downgraded and flagged for review.
- Kept requirement `status` independent from `verification_outcome`. Supported confirmed features can coexist with missing specifications, such as a confirmed payment integration and an unselected payment provider.
- Added `evidence_match_type`, uncalibrated `confidence`, `needs_human_review`, and response-level `verification_mode` (`semantic`, `deterministic`, `hybrid`, `demo`). Existing response fields remain intact.
- Semantic verification failures use deterministic checks, preserve successful AI extraction, and return a review warning. Fallback mode uses local extraction and quote checks; demo output no longer claims evidence against the submitted message.
- Filtered missing specifications against source-relevant topic anchors so domain checklists do not create optional features such as authentication or GPS.
- Updated API contract and README with architecture, verification behavior, modes, examples, and limitations. No frontend or private proposal files were changed.
- Confirmed `backend/.env` exists, has a configured Gemini key, and remains excluded by `.gitignore`; the key value was not printed or added to tracked code.

## Verification

- `python -m pytest backend/tests -q --ignore=backend/tests/test_analysis_api.py --ignore=backend/tests/test_health.py`: 61 passed. This includes all 18 evidence verification tests.
- The full suite was attempted, but FastAPI `TestClient` requests stalled while Python 3.14 initialized the Windows asyncio socket pair in this restricted environment. A direct local fallback-analysis smoke check completed successfully.
- Coverage includes literal/normalized/case-insensitive matching, fabricated and paraphrased quotes, all four semantic outcomes, unsupported details, conflicting source, invalid model JSON/enums/IDs, quota/network/timeout fallback, missing-vs-confirmed classification, vague deadlines, domain false-positive guards, demo/fallback/AI modes, and secret redaction.
- All automated tests are forced offline and use mocked providers. No live Gemini verification call was made in Phase 5; this avoids additional free-tier usage.
- `git diff --check` passed; Git printed configured LF-to-CRLF notices only.

## Known limitations

- The model's confidence value is an uncalibrated estimate, not an accuracy probability.
- Deterministic verification is intentionally conservative. Non-identical wording, large batches beyond 12 candidates, provider failures, or ambiguous language may require human review.
- The current frontend remains on its bundled demo workflow and does not consume the backend's verification or review fields.
- Final clarification generation, final project brief generation, persistence, PDF export, and deployment are not part of this phase.

## Next recommended phase

Phase 6 — Connect the frontend to the verified API while preserving demo/no-key operation, display execution and verification modes, and support review of uncertain requirements. Add clarification questions and final brief generation only after the user approves the Phase 6 scope.
