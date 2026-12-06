"""One bounded provider call for question, checklist, and brief drafts."""

import json

from pydantic import ValidationError

from app.providers.base import TextGenerator
from app.schemas.generation import ScopeGenerationDraft
from app.schemas.requirement import Requirement
from app.services.text_utils import truncate_at_word_boundary

SCOPE_GENERATION_INSTRUCTION = """Generate client-friendly clarification questions, checklist deliverables, and a project brief for a project request. The requirement objects below are the entire trusted fact set: do not introduce any requirement, technology, provider, price, date, numeric target, role, feature, or commitment not present in them. Every question and deliverable must reference existing requirement IDs ONLY in related_requirement_id, related_requirement_ids, project_overview_requirement_ids, and objectives_requirement_ids — never include internal requirement IDs (such as requirement-1 or missing-2) inside question, deliverable, or project_brief text. Ask questions only for missing, unclear, contradicted, partially supported, or human-review requirements, and end each question with a single question mark. Never phrase an uncertain item as confirmed. Only create deliverables for actionable scope items (not user roles, budgets, or timelines), state when client confirmation is needed, and keep completed false. List only confirmed supported requirement IDs in project_overview_requirement_ids and objectives_requirement_ids. Keep unprovided budget and deadline as 'To be confirmed.'. Reuse wording from verified_requirements in short, plain language. Return only the supplied JSON schema."""


def generate_scope_draft(
    generator: TextGenerator,
    requirements: list[Requirement],
    *,
    max_output_tokens: int,
) -> ScopeGenerationDraft:
    # Only the Phase 5 result set is sent again, not the full client message.
    context = [
        {
            "id": item.id,
            "title": truncate_at_word_boundary(item.title, 120),
            "description": truncate_at_word_boundary(item.description, 240),
            "category": item.category.value if item.category else None,
            "status": item.status.value,
            "verification_outcome": item.verification_outcome.value,
            # The quote is bounded prompt context; returned source evidence stays
            # the original full text held by the deterministic analysis path.
            "evidence_quote": truncate_at_word_boundary(item.evidence_quote or "", 240),
            "needs_human_review": item.needs_human_review,
        }
        for item in requirements[:24]
    ]
    raw = generator.generate_json(
        system_instruction=SCOPE_GENERATION_INSTRUCTION,
        user_message=json.dumps({"verified_requirements": context}, ensure_ascii=False),
        response_schema=ScopeGenerationDraft.model_json_schema(),
        max_output_tokens=max_output_tokens,
    )
    try:
        return ScopeGenerationDraft.model_validate_json(raw)
    except ValidationError as exc:
        raise ValueError("scope generation output did not match its schema") from exc
