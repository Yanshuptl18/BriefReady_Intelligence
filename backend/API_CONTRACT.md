# BriefReady Intelligence API Contract

Version: `0.1.0`  
Base path: `/api/v1`  
OpenAPI: `GET /docs` or `GET /openapi.json`

`POST /api/v1/analyze` supports three extraction modes. `ai` uses Gemini structured extraction and, when evidence-bearing candidates need interpretation, one batched semantic verification call. `fallback` uses deterministic extraction and exact-quote checks. `demo` returns pre-authored clothing-store example data with no evidence claims against the submitted message. In `auto` configuration, Gemini is used only when enabled with both a key and a verified model ID; provider, network, timeout, quota, and output-validation failures fall back safely. Fallback may miss context and is not as semantically accurate as LLM extraction.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | Application status and configured API version |
| `GET` | `/api/v1/health` | Typed health check |
| `POST` | `/api/v1/analyze` | Extract candidate requirements, verify evidence, and report execution modes |
| `GET` | `/api/health` | Legacy health route retained for the Phase 2 frontend; omitted from OpenAPI |

### Health response

`GET /api/v1/health` returns `200`:

```json
{
  "status": "healthy",
  "application": "BriefReady Intelligence",
  "version": "0.1.0"
}
```

### Analysis request

`POST /api/v1/analyze` accepts:

```json
{
  "original_text": "I need a website for my clothing business.",
  "domain": "web_development"
}
```

`original_text` is preserved as received, must contain a non-whitespace character, and is limited to 20,000 characters. `domain` must be one of `web_development`, `mobile_applications`, or `ai_data_science`. Unknown fields are rejected.

### Analysis response

The response retains `success`, `analysis_id`, `domain`, `demo_mode`, `requirements`, `clarification_questions`, `deliverables`, `project_brief`, and `summary`. It also includes `execution_mode` (`ai`, `fallback`, or `demo`), `verification_mode` (`semantic`, `deterministic`, `hybrid`, or `demo`), and optional `mode_warning`. `demo_mode` remains for compatibility and is true only for static pre-authored demo output. The project brief stays `To be confirmed.` and clarification questions stay empty; final brief and question generation are outside Phase 5.

Requirement fields are `id`, `title`, `description`, optional `category`, `status`, nullable `evidence_quote`, `evidence_match_type`, `verification_outcome`, `verification_explanation`, nullable `confidence`, and `needs_human_review`. `evidence_match_type` is `exact`, `normalized`, `unmatched`, or `none`. `confidence` is an uncalibrated model estimate, not an accuracy probability. Categories distinguish functional and non-functional requirements, integrations, constraints, platforms, roles, deadlines, budget, deliverables, dependencies, unclear statements, and missing information. Status values are `confirmed`, `unclear`, `missing`; verification outcomes are `supported`, `partially_supported`, `contradicted`, `insufficient_evidence`. These two dimensions remain independent.

## Evidence verification

The exact matcher first searches for a literal source substring. If that fails, it allows only collapsed whitespace and ASCII case differences; it does not accept paraphrases. The response displays the actual source substring at the returned character offsets and records whether the candidate quote was exact or normalized. Unmatched quotes are removed from `evidence_quote`.

When AI extraction is active and a requirement is not an exact wording match, the provider-independent verifier sends all eligible candidates in one bounded batch. The verifier receives the original message separately from its system instructions, returns a Pydantic-validated decision per requirement, and must provide a source quote. Unknown IDs, missing decisions, invalid enums, malformed JSON, or quotes absent from the original cause deterministic verification and human review. Up to 12 candidates are sent in one semantic batch; remaining candidates receive deterministic checks and are marked for review. No semantic call is made for direct wording matches, missing specifications, fallback mode, or demo mode.

Deterministic gates prevent a supported result without a source quote, downgrade unsupported numeric or high-impact implementation details, and keep vague wording unclear. A semantic `supported` decision becomes `confirmed` only when the preliminary status was confirmed and all deterministic gates pass. Partial, contradicted, insufficient, missing, or ambiguous cases are flagged for review as appropriate. Verification failures do not undo successful extraction; they return the same response shape with `verification_mode=deterministic` or `hybrid` and a warning.

### Worked examples

1. Source: `I need payment integration, but I haven't selected a payment provider.` Payment integration is `confirmed` and can be `supported` with the first clause as evidence. Payment provider is a separate `missing` specification with `insufficient_evidence`, a null evidence quote, and human review required.
2. Source: `The website should be fast.` A candidate that says `Every page must load within 1 second` cannot be `supported`: the quote is present, but it does not state the one-second target. The deterministic specificity gate downgrades a model's supported decision to `partially_supported`; status is `unclear` and human review is required.

Clarification questions contain `id`, `question`, `priority`, and optional `related_requirement_id`. Priority is `blocking`, `important`, or `minor`. Deliverables contain `id`, `title`, optional `description`, and `completed`. The project brief contains ten string fields: `project_overview`, `objectives`, `functional_requirements`, `non_functional_requirements`, `technical_considerations`, `deliverables`, `timeline`, `budget`, `assumptions`, and `open_questions`. Unresolved brief values use `To be confirmed.`

## Errors

Invalid request bodies return `422` with `detail.code` equal to `validation_error`, a stable message, and field error locations. Error responses omit submitted input values. Unexpected server errors return a generic `500` response; invalid service response bodies use `invalid_service_response`. Stack traces and exception messages are logged server-side and are not included in HTTP responses.

## Configuration

Settings are loaded from environment variables or `backend/.env`: `APP_NAME`, `APP_VERSION`, `DEBUG`, `API_PREFIX`, `FRONTEND_ALLOWED_ORIGINS`, `LOG_LEVEL`, `ANALYSIS_MODE`, `LLM_ENABLED`, `LLM_PROVIDER`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `LLM_FALLBACK_TO_MOCK`, `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES`, `LLM_MAX_BACKOFF_SECONDS`, `LLM_MAX_INPUT_CHARS`, and `LLM_MAX_OUTPUT_TOKENS`. Follow the [Gemini API key guide](https://ai.google.dev/gemini-api/docs/api-key) to create a key in AI Studio, then run `python backend/scripts/list_gemini_models.py` to list IDs for that key; this metadata request does not generate content. Configure a listed text-generation model ID. There is no hard-coded model default, so the app runs in local fallback mode without a key or model.

On 429, 5xx, network, or timeout failures, the adapter retries at most the configured count. It uses jittered exponential delays and honors `Retry-After` when the requested delay fits within the configured backoff bound; otherwise it immediately falls back instead of retrying early or blocking a judge. Invalid JSON, missing fields, unsupported enum values, and unverifiable quotes cause deterministic handling and review flags. API responses and logs never contain the key; logs never contain full client messages. Tests mock all provider calls and require no API account.

When `FRONTEND_ALLOWED_ORIGINS` is empty, the legacy `FRONTEND_URL` and `FRONTEND_URL_ALIAS` values provide the allowed origins. CORS credentials are disabled.
