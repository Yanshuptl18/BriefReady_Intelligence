# BriefReady Intelligence API Contract

Version: `0.1.0`  
Base path: `/api/v1`  
OpenAPI: `GET /docs` or `GET /openapi.json`

This phase defines a stable FastAPI and Pydantic v2 contract and a deterministic demo service. `POST /api/v1/analyze` returns pre-authored clothing-store sample data. The result is not derived from the submitted text, and no LLM or external service is called. Requirement status, evidence, and verification labels in that sample are illustrative rather than runtime-verified.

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

The response has `success`, `analysis_id`, `domain`, `demo_mode`, `requirements`, `clarification_questions`, `deliverables`, `project_brief`, and `summary`. `demo_mode` is `true`, and `summary` identifies the static sample. The domain echoes the requested domain, but the sample content remains about a clothing store in every case.

Requirement fields are `id`, `title`, `description`, `status`, `evidence_quote`, `verification_outcome`, and optional `verification_explanation`. Status values are `confirmed`, `unclear`, `missing`; verification outcomes are `supported`, `partially_supported`, `contradicted`, `insufficient_evidence`. They are separate concepts and separate enums.

Clarification questions contain `id`, `question`, `priority`, and optional `related_requirement_id`. Priority is `blocking`, `important`, or `minor`. Deliverables contain `id`, `title`, optional `description`, and `completed`. The project brief contains ten string fields: `project_overview`, `objectives`, `functional_requirements`, `non_functional_requirements`, `technical_considerations`, `deliverables`, `timeline`, `budget`, `assumptions`, and `open_questions`. Unresolved brief values use `To be confirmed.`

## Errors

Invalid request bodies return `422` with `detail.code` equal to `validation_error`, a stable message, and field error locations. Error responses omit submitted input values. Unexpected server errors return a generic `500` response; invalid service response bodies use `invalid_service_response`. Stack traces and exception messages are logged server-side and are not included in HTTP responses.

## Configuration

Settings are loaded from environment variables or `.env`: `APP_NAME`, `APP_VERSION`, `DEBUG`, `API_PREFIX`, `FRONTEND_ALLOWED_ORIGINS`, and `LOG_LEVEL`. When `FRONTEND_ALLOWED_ORIGINS` is empty, the legacy `FRONTEND_URL` and `FRONTEND_URL_ALIAS` values provide the allowed origins. CORS credentials are disabled.
