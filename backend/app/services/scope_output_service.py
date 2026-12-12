"""Coordinate deterministic scope generation with an optional grounded AI draft."""

import re
from dataclasses import dataclass, field

from app.providers.base import ProviderFailure, TextGenerator
from app.schemas.brief import ProjectBrief
from app.schemas.deliverable import Deliverable
from app.schemas.question import ClarificationQuestion
from app.schemas.requirement import Requirement, RequirementStatus, VerificationOutcome
from app.services.deliverable_generation_service import generate_deliverables
from app.services.project_brief_service import build_project_brief
from app.services.question_generation_service import generate_questions, sanitize_user_question_text
from app.services.scope_generation_service import generate_scope_draft
from app.services.scope_grounding_service import (
    find_unsupported_high_risk_claim,
    shares_topic_with_requirement,
    text_is_grounded,
)


@dataclass
class ScopeOutputs:
    questions: list[ClarificationQuestion]
    deliverables: list[Deliverable]
    project_brief: ProjectBrief
    ai_draft_used: bool = False
    fallback_category: str | None = None
    partial_fallback: bool = False
    fallback_details: list[str] = field(default_factory=list)


def generate_scope_outputs(
    *,
    original_text: str,
    requirements: list[Requirement],
    generator: TextGenerator | None = None,
    max_output_tokens: int = 1_536,
    allow_ai: bool = True,
) -> ScopeOutputs:
    questions = generate_questions(original_text, requirements)
    deliverables = generate_deliverables(requirements)
    brief = build_project_brief(original_text, requirements, deliverables, questions)
    result = ScopeOutputs(questions, deliverables, brief)
    if generator is None or not allow_ai:
        return result

    try:
        draft = generate_scope_draft(
            generator, requirements, max_output_tokens=max_output_tokens
        )
        _validate_draft_references(draft, requirements)
        _validate_draft_quotes(draft, requirements)
        next_questions, accepted_q, q_fallbacks = _apply_question_drafts(
            questions, draft.questions, requirements, original_text=original_text
        )
        next_deliverables, accepted_d, d_fallbacks = _apply_deliverable_drafts(
            deliverables, draft.deliverables, requirements, original_text=original_text
        )
        next_brief, accepted_b, b_fallbacks = _apply_brief_draft(
            brief, draft.project_brief, requirements, original_text=original_text
        )
        partial_reasons = [*q_fallbacks, *d_fallbacks, *b_fallbacks]
        any_accepted = bool(accepted_q or accepted_d or accepted_b)
        if partial_reasons and not any_accepted:
            raise ValueError("all generated scope items failed grounding validation")
        if any_accepted:
            result.questions = next_questions
            result.deliverables = next_deliverables
            result.project_brief = next_brief
            result.ai_draft_used = True
        if partial_reasons:
            result.partial_fallback = True
            result.fallback_category = "partial_scope_fallback"
            result.fallback_details = partial_reasons
    except ProviderFailure as exc:
        result.fallback_category = exc.category
    except ValueError:
        result.fallback_category = "invalid_model_output"
    except Exception:
        # Do not serialize provider exception text: adapters can include request details.
        result.fallback_category = "scope_generation_unavailable"
    return result


def _apply_question_drafts(local, drafts, requirements, *, original_text: str = ""):
    by_id = {item.id: item for item in requirements}
    candidates = {}
    fallbacks: list[str] = []
    for draft in drafts:
        requirement = by_id.get(draft.related_requirement_id)
        if requirement is None or not _is_open(requirement):
            raise ValueError("scope question references an invalid requirement")
        question = sanitize_user_question_text(" ".join(draft.question.split()))
        if not question.endswith("?") and question.count("?") == 0:
            question = f"{question.rstrip('.!')}?"
        if (
            question.count("?") != 1
            or find_unsupported_high_risk_claim(question, [requirement], original_text=original_text) is not None
            or not shares_topic_with_requirement(question, requirement)
        ):
            fallbacks.append(f"question:{requirement.id}")
            continue
        candidates.setdefault(requirement.id, question)
    output = []
    seen = set()
    accepted = 0
    for question in local:
        draft_text = candidates.get(question.related_requirement_id)
        text = draft_text if draft_text is not None else question.question
        if draft_text is not None and draft_text != question.question:
            accepted += 1
        key = " ".join(text.casefold().split())
        if key in seen:
            continue
        seen.add(key)
        output.append(question.model_copy(update={"question": text}))
    return output, accepted, fallbacks


def _apply_deliverable_drafts(local, drafts, requirements, *, original_text: str = ""):
    by_id = {item.id: item for item in requirements}
    eligible_by_ref = {item.related_requirement_ids[0]: item for item in local if len(item.related_requirement_ids) == 1}
    replacements = {}
    grouped = {}
    fallbacks: list[str] = []
    for draft in drafts:
        refs = draft.related_requirement_ids
        selected = [by_id[ref] for ref in refs]
        if any(not _deliverable_allowed(item) for item in selected):
            raise ValueError("scope deliverable references an unsupported requirement")
        clean_title = sanitize_user_question_text(draft.title)
        clean_description = sanitize_user_question_text(draft.description) if draft.description else None
        if (
            not clean_title
            or not text_is_grounded(clean_title, selected, original_text=original_text)
            or (
                clean_description
                and not text_is_grounded(clean_description, selected, original_text=original_text)
            )
        ):
            fallbacks.append(f"deliverable:{'+'.join(refs)}")
            continue
        if any(ref not in eligible_by_ref for ref in refs):
            continue
        cleaned_draft = draft.model_copy(update={"title": clean_title, "description": clean_description})
        if len(refs) == 1 and refs[0] in eligible_by_ref:
            replacements[refs[0]] = cleaned_draft
        else:
            grouped[tuple(refs)] = cleaned_draft

    output = []
    seen = set()
    consumed = set()
    accepted = 0
    for item in local:
        ref = item.related_requirement_ids[0] if len(item.related_requirement_ids) == 1 else None
        if ref in consumed:
            continue
        multi = next((refs for refs in grouped if ref == refs[0]), None)
        if multi:
            source_items = [eligible_by_ref[item_ref] for item_ref in multi]
            draft = grouped[multi]
            key = " ".join(draft.title.casefold().split())
            if key not in seen:
                seen.add(key)
                accepted += 1
                statuses = {entry.source_status for entry in source_items}
                outcomes = {entry.verification_outcome for entry in source_items}
                output.append(item.model_copy(update={
                    "id": "deliverable-" + "-".join(multi),
                    "title": draft.title,
                    "description": draft.description or "; ".join(entry.description or entry.title for entry in source_items),
                    "completed": False,
                    "related_requirement_ids": list(multi),
                    "needs_confirmation": any(entry.needs_confirmation for entry in source_items),
                    "needs_human_review": any(entry.needs_human_review for entry in source_items),
                    "evidence_quote": draft.evidence_quote,
                    "source_status": next(iter(statuses)) if len(statuses) == 1 else RequirementStatus.UNCLEAR,
                    "verification_outcome": next(iter(outcomes)) if len(outcomes) == 1 else VerificationOutcome.PARTIALLY_SUPPORTED,
                }))
            consumed.update(multi)
            continue
        draft = replacements.get(ref)
        title = draft.title if draft else item.title
        key = " ".join(title.casefold().split())
        if key in seen:
            continue
        seen.add(key)
        if draft:
            accepted += 1
            item = item.model_copy(update={"title": title, "description": draft.description or item.description})
        # Progress is user-controlled; generated output can never mark work complete.
        output.append(item.model_copy(update={"completed": False}))
    return output, accepted, fallbacks


def _apply_brief_draft(local, draft, requirements, *, original_text: str = ""):
    by_id = {item.id: item for item in requirements}
    updates = {}
    fallbacks: list[str] = []
    for field in ("project_overview", "objectives"):
        text = sanitize_user_question_text(getattr(draft, field).strip())
        refs = (
            draft.project_overview_requirement_ids
            if field == "project_overview"
            else draft.objectives_requirement_ids
        )
        selected = [by_id[ref] for ref in refs]
        if not text:
            continue
        if not selected:
            continue
        supported_selected = [item for item in selected if _is_supported(item)]
        if len(supported_selected) != len(selected):
            continue
        trusted_pool = [item for item in requirements if _is_supported(item)] or selected
        if not text_is_grounded(text, selected, trusted_pool=trusted_pool, original_text=original_text):
            fallbacks.append(f"brief:{field}")
            continue
        updates[field] = text
    # Timeline/budget must remain To be confirmed unless a directly verified fact exists.
    return local.model_copy(update=updates), len(updates), fallbacks


def _validate_draft_quotes(draft, requirements):
    """Reject drafts with fabricated deliverable evidence_quote integrity violations."""
    by_id = {item.id: item for item in requirements}
    for deliverable in draft.deliverables:
        if not deliverable.evidence_quote:
            continue
        selected = [by_id[ref] for ref in deliverable.related_requirement_ids]
        if not any(
            _normalize_phrase(deliverable.evidence_quote) == _normalize_phrase(item.evidence_quote or "")
            for item in selected
        ):
            raise ValueError("scope deliverable quote is not supported by its requirements")


def _validate_draft_references(draft, requirements):
    """Reject malformed or ungrounded references so the local result is used."""
    by_id = {item.id: item for item in requirements}
    for question in draft.questions:
        requirement = by_id.get(question.related_requirement_id)
        if requirement is None or not _is_open(requirement):
            raise ValueError("scope question references an invalid requirement")
    for deliverable in draft.deliverables:
        refs = deliverable.related_requirement_ids
        if len(refs) != len(set(refs)) or any(ref not in by_id for ref in refs):
            raise ValueError("scope deliverable references an invalid requirement")
    for refs in (draft.project_brief.project_overview_requirement_ids, draft.project_brief.objectives_requirement_ids):
        if len(refs) != len(set(refs)) or any(ref not in by_id for ref in refs):
            raise ValueError("scope brief references an invalid requirement")


def _is_supported(requirement: Requirement) -> bool:
    return (
        requirement.status is RequirementStatus.CONFIRMED
        and requirement.verification_outcome is VerificationOutcome.SUPPORTED
    )


def _is_open(requirement: Requirement) -> bool:
    return not _is_supported(requirement) or requirement.needs_human_review


def _deliverable_allowed(requirement: Requirement) -> bool:
    return requirement.verification_outcome is not VerificationOutcome.CONTRADICTED


def _normalize_phrase(value: str) -> str:
    return " ".join(re.sub(r"[^\w]+", " ", value.casefold()).split())
