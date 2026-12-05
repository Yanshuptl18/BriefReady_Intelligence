# BriefReady Intelligence API Contract

Version: `0.1.0`  
Base path: `/api/v1`  
OpenAPI: `GET /docs` or `GET /openapi.json`

`POST /api/v1/analyze` supports three execution modes. `ai` uses Gemini structured JSON output, `fallback` uses local deterministic extraction, and `demo` returns pre-authored clothing-store sample data. In `auto` configuration, Gemini is used only when enabled with both a key and a verified model ID; all provider, network, timeout, quota, and output-validation failures fall back locally. Fallback may miss context and is not as semantically accurate as LLM extraction. No mode performs independent semantic verification; that is Phase 5 work.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | Application status and configured API version |
| `GET` | `/api/v1/health` | Typed health check |
| `POST` | `/api/v1/analyze` | Validate a request and return the deterministic demo contract |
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

The response retains `success`, `analysis_id`, `domain`, `demo_mode`, `requirements`, `clarification_questions`, `deliverables`, `project_brief`, and `summary`. It adds `execution_mode` (`ai`, `fallback`, or `demo`) and optional `mode_warning`. `demo_mode` remains for compatibility and is true only for static pre-authored demo output. `ai` and fallback responses contain preliminary request-specific candidates. To preserve the existing response shape, the ten `project_brief` fields remain `To be confirmed.` and clarification questions remain empty in Phase 4.

Requirement fields are `id`, `title`, `description`, optional `category`, `status`, `evidence_quote`, `verification_outcome`, and optional `verification_explanation`. Categories distinguish functional and non-functional requirements, integrations, constraints, platforms, roles, deadlines, budget, deliverables, dependencies, unclear statements, and missing information. Status values are `confirmed`, `unclear`, `missing`; verification outcomes are `supported`, `partially_supported`, `contradicted`, `insufficient_evidence`. For AI and fallback output, verification is always `insufficient_evidence`; it has not been independently checked.

Clarification questions contain `id`, `question`, `priority`, and optional `related_requirement_id`. Priority is `blocking`, `important`, or `minor`. Deliverables contain `id`, `title`, optional `description`, and `completed`. The project brief contains ten string fields: `project_overview`, `objectives`, `functional_requirements`, `non_functional_requirements`, `technical_considerations`, `deliverables`, `timeline`, `budget`, `assumptions`, and `open_questions`. Unresolved brief values use `To be confirmed.`

## Errors

Invalid request bodies return `422` with `detail.code` equal to `validation_error`, a stable message, and field error locations. Error responses omit submitted input values. Unexpected server errors return a generic `500` response; invalid service response bodies use `invalid_service_response`. Stack traces and exception messages are logged server-side and are not included in HTTP responses.

## Configuration

Settings are loaded from environment variables or `backend/.env`: `APP_NAME`, `APP_VERSION`, `DEBUG`, `API_PREFIX`, `FRONTEND_ALLOWED_ORIGINS`, `LOG_LEVEL`, `ANALYSIS_MODE`, `LLM_ENABLED`, `LLM_PROVIDER`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `LLM_FALLBACK_TO_MOCK`, `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES`, `LLM_MAX_BACKOFF_SECONDS`, `LLM_MAX_INPUT_CHARS`, and `LLM_MAX_OUTPUT_TOKENS`. Follow the [Gemini API key guide](https://ai.google.dev/gemini-api/docs/api-key) to create a key in AI Studio, then run `python backend/scripts/list_gemini_models.py` to list IDs for that key; this metadata request does not generate content. Configure a listed text-generation model ID. There is no hard-coded model default, so the app runs in local fallback mode without a key or model.

On 429, 5xx, network, or timeout failures, the adapter retries at most the configured count. It uses jittered exponential delays and honors `Retry-After` when the requested delay fits within the configured backoff bound; otherwise it immediately falls back instead of retrying early or blocking a judge. Invalid JSON, missing fields, unsupported enum values, and source quotes that are not exact substrings also activate fallback. API responses and logs never contain the key; logs never contain full client messages. Tests mock all provider calls and require no API account.

When `FRONTEND_ALLOWED_ORIGINS` is empty, the legacy `FRONTEND_URL` and `FRONTEND_URL_ALIAS` values provide the allowed origins. CORS credentials are disabled.
