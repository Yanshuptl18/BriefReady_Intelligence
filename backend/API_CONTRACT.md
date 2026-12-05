# BriefReady Intelligence API Contract

Version: `0.1.0`  
Base path: `/api/v1`  
OpenAPI: `GET /docs` or `GET /openapi.json`

`POST /api/v1/analyze` supports three execution modes. `ai` uses Gemini structured extraction, one batched semantic verification request when needed, and one batched scope-generation request when the provider remains healthy. `fallback` uses deterministic extraction, exact-quote checks, question templates, a traceable checklist, and a locally assembled brief. `demo` returns pre-authored clothing-store example data with no evidence claims against the submitted message. In `auto` configuration, Gemini is used only when enabled with both a key and a verified model ID; provider, network, timeout, quota, and output-validation failures fall back safely. Fallback may miss context and is not as semantically accurate as LLM extraction.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | Application status and configured API version |
| `GET` | `/api/v1/health` | Typed health check |
| `POST` | `/api/v1/analyze` | Extract and verify requirements, generate questions and deliverables, and assemble a project brief |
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

The response retains `success`, `analysis_id`, `domain`, `demo_mode`, `requirements`, `clarification_questions`, `deliverables`, `project_brief`, and `summary`. It also includes `execution_mode` (`ai`, `fallback`, or `demo`), `verification_mode` (`semantic`, `deterministic`, `hybrid`, or `demo`), and optional `mode_warning`. `demo_mode` remains for compatibility and is true only for static pre-authored demo output. `execution_mode` describes extraction; the summary/warning identifies if later scope generation used local templates.

Requirement fields are `id`, `title`, `description`, optional `category`, `status`, nullable `evidence_quote`, `evidence_match_type`, `verification_outcome`, `verification_explanation`, nullable `confidence`, and `needs_human_review`. `evidence_match_type` is `exact`, `normalized`, `unmatched`, or `none`. `confidence` is an uncalibrated model estimate, not an accuracy probability. Categories distinguish functional and non-functional requirements, integrations, constraints, platforms, roles, deadlines, budget, deliverables, dependencies, unclear statements, and missing information. Status values are `confirmed`, `unclear`, `missing`; verification outcomes are `supported`, `partially_supported`, `contradicted`, `insufficient_evidence`. These two dimensions remain independent.

## Evidence verification

The exact matcher first searches for a literal source substring. If that fails, it allows only collapsed whitespace and ASCII case differences; it does not accept paraphrases. The response displays the actual source substring at the returned character offsets and records whether the candidate quote was exact or normalized. Unmatched quotes are removed from `evidence_quote`.

When AI extraction is active and a requirement is not an exact wording match, the provider-independent verifier sends all eligible candidates in one bounded batch. The verifier receives the original message separately from its system instructions, returns a Pydantic-validated decision per requirement, and must provide a source quote. Unknown IDs, missing decisions, invalid enums, malformed JSON, or quotes absent from the original cause deterministic verification and human review. Up to 12 candidates are sent in one semantic batch; remaining candidates receive deterministic checks and are marked for review. No semantic call is made for direct wording matches, missing specifications, fallback mode, or demo mode.

Deterministic gates prevent a supported result without a source quote, downgrade unsupported numeric or high-impact implementation details, and keep vague wording unclear. A semantic `supported` decision becomes `confirmed` only when the preliminary status was confirmed and all deterministic gates pass. Partial, contradicted, insufficient, missing, or ambiguous cases are flagged for review as appropriate. Verification failures do not undo successful extraction; they return the same response shape with `verification_mode=deterministic` or `hybrid` and a warning.

## Phase 6 scope generation

The pipeline reuses Phase 5 verified requirement objects without re-extracting or reclassifying them. In AI mode, one structured JSON request receives the compact verified requirement set (IDs, titles, descriptions, categories, status, verification outcome, source quote, and review flag), rather than resending the full client message. Drafts are Pydantic-validated. References must point to returned requirement IDs; invalid records, contradicted scope, unverifiable quotes, malformed output, and unsupported wording are discarded. Local generation fills gaps. If the call fails or returns invalid JSON, deterministic generation continues without changing `execution_mode`. No key or provider exception details appear in the response.

Clarification question records contain `id`, `question`, `priority`, optional `related_requirement_id`, `reason`, optional `expected_clarification`, and `needs_human_review`. Priorities are `blocking` (a key decision before safe development or a major scope commitment), `important` (material to implementation, cost, or planning), and `minor` (can usually be decided later). Only unresolved, contradicted, partially supported, or review-flagged requirements generate questions. Related questions are deduplicated, and each question references a returned requirement ID.

Deliverables contain `id`, `title`, optional `description`, `completed` (always false at generation), `related_requirement_ids`, optional `priority`, `needs_confirmation`, `needs_human_review`, optional `evidence_quote`, `source_status`, and `verification_outcome`. Confirmed items can be included; uncertain and missing decisions are marked for confirmation. Contradicted items are excluded from agreed deliverables. A missing provider becomes a provider-selection action, never a named vendor.

The project brief retains ten string fields: `project_overview`, `objectives`, `functional_requirements`, `non_functional_requirements`, `technical_considerations`, `deliverables`, `timeline`, `budget`, `assumptions`, and `open_questions`. Requirement IDs and matched source quotes appear in scope sections. Functional requirements also label unclear/missing and explicitly excluded scope; exclusions appear only when the source quote states a negation. Unclear requirements remain marked for review. A missing budget or deadline is `To be confirmed.`; vague timing preserves the client's wording and adds a deadline question. Assumptions identify that none are treated as client-confirmed. The model-generated overview/objectives are used only when references are valid and wording uses terms from the referenced verified requirements; the rest of the brief is assembled from the verified set to preserve uncertainty.

### Complete examples

Example 1 — payment requested, provider undecided (fallback mode):

```json
{
  "request": {
    "original_text": "I need payment integration, but I haven't selected a payment provider.",
    "domain": "web_development"
  },
  "execution_mode": "fallback",
  "verification_mode": "deterministic",
  "clarification_questions": [
    {"id": "question-missing-1", "question": "Which payment provider would you prefer, or would you like us to recommend suitable options?", "priority": "blocking", "related_requirement_id": "missing-1", "reason": "This specification is missing from the request and affects planning or implementation.", "expected_clarification": "A provider choice or permission to recommend options.", "needs_human_review": true},
    {"id": "question-missing-2", "question": "What budget range should we plan around?", "priority": "important", "related_requirement_id": "missing-2", "reason": "This specification is missing from the request and affects planning or implementation.", "expected_clarification": "An approximate project budget range.", "needs_human_review": true},
    {"id": "question-missing-3", "question": "What launch date or target timeframe should we plan for?", "priority": "important", "related_requirement_id": "missing-3", "reason": "This specification is missing from the request and affects planning or implementation.", "expected_clarification": "A target date or planning timeframe.", "needs_human_review": true}
  ],
  "deliverables": [
    {"id": "deliverable-requirement-1", "title": "Payment integration", "related_requirement_ids": ["requirement-1"], "completed": false, "needs_confirmation": false, "source_status": "confirmed", "verification_outcome": "supported", "evidence_quote": "I need payment integration, but I haven't selected a payment provider."},
    {"id": "deliverable-missing-1", "title": "Confirm Payment provider", "related_requirement_ids": ["missing-1"], "completed": false, "needs_confirmation": true, "needs_human_review": true, "source_status": "missing", "verification_outcome": "insufficient_evidence", "evidence_quote": null}
  ],
  "project_brief": {
    "project_overview": "[Confirmed / supported; requirement-2] I need payment integration, but I haven't selected a payment provider. Source: ‘I need payment integration, but I haven't selected a payment provider.’",
    "objectives": "- [Confirmed / supported; requirement-2] I need payment integration, but I haven't selected a payment provider. Source: ‘I need payment integration, but I haven't selected a payment provider.’",
    "functional_requirements": "- [Confirmed / supported; requirement-2] I need payment integration, but I haven't selected a payment provider. Source: ‘I need payment integration, but I haven't selected a payment provider.’\nUnclear or missing scope: payment provider, budget range, and target deadline are missing and need review.",
    "non_functional_requirements": "To be confirmed.",
    "technical_considerations": "Payment integration is supported; the payment provider remains to be confirmed.",
    "deliverables": "Payment integration; provider selection requires confirmation.",
    "timeline": "To be confirmed.",
    "budget": "To be confirmed.",
    "assumptions": "No additional assumptions are treated as client-confirmed.",
    "open_questions": "Which payment provider would you prefer, or would you like us to recommend suitable options?\nWhat budget range should we plan around?\nWhat launch date or target timeframe should we plan for?"
  }
}
```

Example 2 — website with vague timing and stated budget (fallback mode):

```json
{
  "request": {
    "original_text": "I need a website. Customers can browse products. The site should be ready soon. My budget is $10,000.",
    "domain": "web_development"
  },
  "execution_mode": "fallback",
  "verification_mode": "deterministic",
  "clarification_questions": [
    {"id": "question-requirement-4", "question": "What launch date or target timeframe should we plan for?", "priority": "important", "related_requirement_id": "requirement-4", "reason": "The request supports only part of this requirement; its remaining scope is unclear.", "expected_clarification": "A target date or planning timeframe.", "needs_human_review": true}
  ],
  "deliverables": [
    {"id": "deliverable-requirement-1", "title": "A website", "related_requirement_ids": ["requirement-1"], "completed": false, "needs_confirmation": false, "needs_human_review": false, "source_status": "confirmed", "verification_outcome": "supported", "evidence_quote": "I need a website."}
  ],
  "project_brief": {
    "project_overview": "[Confirmed / supported; requirement-3] I need a website. Source: ‘I need a website.’",
    "objectives": "- [Confirmed / supported; requirement-3] I need a website. Source: ‘I need a website.’",
    "functional_requirements": "- [Confirmed / supported; requirement-1] I need a website. Source: ‘I need a website.’\nUnclear or missing scope: ‘ready soon’ remains unclear; target deadline needs confirmation.",
    "non_functional_requirements": "To be confirmed.",
    "technical_considerations": "To be confirmed.",
    "deliverables": "Website included; target deadline requires confirmation.",
    "timeline": "Client wording: ‘The site should be ready soon.’ Target timeline: To be confirmed.",
    "budget": "My budget is $10,000.",
    "assumptions": "No additional assumptions are treated as client-confirmed.",
    "open_questions": "What launch date or target timeframe should we plan for?"
  }
}
```

The examples show the Phase 6 scope fields; requirement classification and evidence fields remain in the same API response as documented above.

## Errors

Invalid request bodies return `422` with `detail.code` equal to `validation_error`, a stable message, and field error locations. Error responses omit submitted input values. Unexpected server errors return a generic `500` response; invalid service response bodies use `invalid_service_response`. Stack traces and exception messages are logged server-side and are not included in HTTP responses.

## Configuration

Settings are loaded from environment variables or `backend/.env`: `APP_NAME`, `APP_VERSION`, `DEBUG`, `API_PREFIX`, `FRONTEND_ALLOWED_ORIGINS`, `LOG_LEVEL`, `ANALYSIS_MODE`, `LLM_ENABLED`, `LLM_PROVIDER`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `LLM_FALLBACK_TO_MOCK`, `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES`, `LLM_MAX_BACKOFF_SECONDS`, `LLM_MAX_INPUT_CHARS`, and `LLM_MAX_OUTPUT_TOKENS`. Follow the [Gemini API key guide](https://ai.google.dev/gemini-api/docs/api-key) to create a key in AI Studio, then run `python backend/scripts/list_gemini_models.py` to list IDs for that key; this metadata request does not generate content. Configure a listed text-generation model ID. There is no hard-coded model default, so the app runs in local fallback mode without a key or model.

On 429, 5xx, network, or timeout failures, the adapter retries at most the configured count. It uses jittered exponential delays and honors `Retry-After` when the requested delay fits within the configured backoff bound; otherwise it immediately falls back instead of retrying early or blocking a judge. Invalid JSON, missing fields, unsupported enum values, and unverifiable quotes cause deterministic handling and review flags. API responses and logs never contain the key; logs never contain full client messages. Tests mock all provider calls and require no API account.

When `FRONTEND_ALLOWED_ORIGINS` is empty, the legacy `FRONTEND_URL` and `FRONTEND_URL_ALIAS` values provide the allowed origins. CORS credentials are disabled.
