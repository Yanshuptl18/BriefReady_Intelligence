# Project Status

## Current phase

Phase 4 — Optional Gemini requirement extraction with provider-independent execution, deterministic local fallback, and a labeled demo mode.

## Completed

- Added provider-independent `TextGenerator` protocol, Gemini REST adapter, and deterministic mock text generator.
- Added structured extraction schemas for objectives, requirement candidates, roles, integrations, constraints, platforms, timeline, budget, deliverables, dependencies, ambiguity, and missing information.
- Added prompt injection defenses: the system task and client text are sent in separate fields, and client text is JSON encoded as untrusted data.
- Added exact source-quote validation and strict Pydantic validation. Invalid JSON, missing fields, unsupported enum values, and inexact evidence quotes fall back locally.
- Added `ai`, `fallback`, `demo`, and `auto` configuration. Auto uses Gemini only with an enabled provider, an API key, and a configured model ID; otherwise it uses local fallback.
- Added bounded retries for rate limits, transient HTTP errors, timeouts, and network failures, with jittered exponential backoff and bounded Retry-After handling.
- Added response `execution_mode` and optional `mode_warning`; retained existing response fields and `demo_mode` compatibility.
- Added model discovery script that lists only available text-generation model IDs and does not generate content.
- Added backend documentation and no-key setup instructions. No new package was needed; HTTPX was already installed.
- No frontend or private proposal source files were changed.

## Verification

- `python -m pytest backend/tests -q`: 46 passed, 2 dependency deprecation warnings.
- Tests simulate structured provider success, 429, 500/503, network failures, timeout, invalid JSON/output, missing fields, unsupported enums, exact-quote validation, automatic fallback, execution-mode reporting, demo output, and secret redaction.
- Automated tests run in forced local fallback mode and make no provider calls. The supplied credential successfully listed its available models; `gemini-3.5-flash-lite` was selected and one small structured generation succeeded after the Gemini-facing schema was simplified. The initial schema attempt safely fell back. The model remains environment-configured rather than hard-coded.
- `git diff --check` passed; Git printed only configured LF-to-CRLF notices.

## Known limitations

- Local fallback is rule-based and can miss context; it does not have LLM-level semantic accuracy.
- This phase does not generate final clarification questions or fill final project brief fields. Independent evidence verification belongs to Phase 5.
- The existing frontend remains on its bundled demo flow and does not yet consume the backend analysis response.
- Gemini availability, quotas, and available model IDs depend on the individual key and may change.

## Next recommended phase

Phase 5 — Build independent evidence verification, evidence scoring, and final clarification question generation. Preserve the mode labels and local fallback boundary.
