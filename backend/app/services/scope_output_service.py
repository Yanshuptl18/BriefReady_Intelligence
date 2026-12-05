"""Coordinate deterministic scope generation with an optional grounded AI draft."""

import re
from dataclasses import dataclass

from app.providers.base import ProviderFailure, TextGenerator
from app.schemas.brief import ProjectBrief
from app.schemas.deliverable import Deliverable
from app.schemas.question import ClarificationQuestion
from app.schemas.requirement import Requirement, RequirementStatus, VerificationOutcome
from app.services.deliverable_generation_service import generate_deliverables
from app.services.project_brief_service import build_project_brief
from app.services.question_generation_service import generate_questions
from app.services.scope_generation_service import generate_scope_draft

_WORD = re.compile(r"[a-z0-9]+(?:['-][a-z0-9]+)?", re.I)
_COMMON_WORDS = {
    "the", "and", "for", "with", "from", "that", "this", "what", "which", "would",
    "could", "should", "will", "can", "are", "was", "were", "into", "your", "our",
    "client", "project", "requirement", "confirmed", "unclear", "missing", "supported",
    "source", "scope", "based", "include", "included", "provide", "create", "build",
    "develop", "implement", "deliver", "delivered", "to", "be", "of", "in", "on", "a",
    "an", "is", "it", "as", "or", "by", "at", "not", "no", "needs", "needed",
}


@dataclass
class ScopeOutputs:
    questions: list[ClarificationQuestion]
    deliverables: list[Deliverable]
    project_brief: ProjectBrief
    ai_draft_used: bool = False
    fallback_category: str | None = None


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
        result.questions = _apply_question_drafts(questions, draft.questions, requirements)
        result.deliverables = _apply_deliverable_drafts(deliverables, draft.deliverables, requirements)
        result.project_brief = _apply_brief_draft(brief, draft.project_brief, requirements)
        result.ai_draft_used = (
            result.questions != questions
            or result.deliverables != deliverables
            or result.project_brief != brief
        )
    except ProviderFailure as exc:
        result.fallback_category = exc.category
    except ValueError:
        result.fallback_category = "invalid_model_output"
    except Exception:
        # Do not serialize provider exception text: adapters can include request details.
        result.fallback_category = "scope_generation_unavailable"
    return result


def _apply_question_drafts(local, drafts, requirements):
    by_id = {item.id: item for item in requirements}
    candidates = {}
    for draft in drafts:
        requirement = by_id.get(draft.related_requirement_id)
        if requirement is None or not _is_open(requirement):
            raise ValueError("scope question references an invalid requirement")
        question = " ".join(draft.question.split())
        if question.count("?") != 1 or not _shares_topic(question, requirement):
            raise ValueError("scope question is not grounded in its requirement")
        candidates.setdefault(requirement.id, question)
    output = []
    seen = set()
    for question in local:
        text = candidates.get(question.related_requirement_id, question.question)
        key = " ".join(text.casefold().split())
        if key in seen:
            continue
        seen.add(key)
        output.append(question.model_copy(update={"question": text}))
    return output


def _apply_deliverable_drafts(local, drafts, requirements):
    by_id = {item.id: item for item in requirements}
    eligible_by_ref = {item.related_requirement_ids[0]: item for item in local if len(item.related_requirement_ids) == 1}
    replacements = {}
    grouped = {}
    for draft in drafts:
        refs = draft.related_requirement_ids
        selected = [by_id[ref] for ref in refs]
        if any(ref not in eligible_by_ref for ref in refs):
            raise ValueError("scope deliverable does not map to checklist requirements")
        if any(not _deliverable_allowed(item) for item in selected):
            raise ValueError("scope deliverable references an unsupported requirement")
        if draft.evidence_quote and not any(draft.evidence_quote == item.evidence_quote for item in selected):
            raise ValueError("scope deliverable quote is not supported by its requirements")
        if not _text_uses_only_requirement_terms(draft.title, selected):
            raise ValueError("scope deliverable title is not grounded in its requirements")
        if draft.description and not _text_uses_only_requirement_terms(draft.description, selected):
            raise ValueError("scope deliverable description is not grounded in its requirements")
        if len(refs) == 1 and refs[0] in eligible_by_ref:
            replacements[refs[0]] = draft
        else:
            grouped[tuple(refs)] = draft

    output = []
    seen = set()
    consumed = set()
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
            item = item.model_copy(update={"title": title, "description": draft.description or item.description})
        # Progress is user-controlled; generated output can never mark work complete.
        output.append(item.model_copy(update={"completed": False}))
    return output


def _apply_brief_draft(local, draft, requirements):
    by_id = {item.id: item for item in requirements}
    updates = {}
    for field in ("project_overview", "objectives"):
        text = getattr(draft, field).strip()
        refs = (
            draft.project_overview_requirement_ids
            if field == "project_overview"
            else draft.objectives_requirement_ids
        )
        selected = [by_id[ref] for ref in refs]
        if not text:
            continue
        if text != getattr(local, field) and not selected:
            raise ValueError("scope brief text has no supporting requirement references")
        if not selected:
            continue
        if not all(_is_supported(item) for item in selected):
            raise ValueError("scope brief references an unsupported requirement")
        if not _text_uses_only_requirement_terms(text, selected):
            raise ValueError("scope brief text is not grounded in its requirements")
        updates[field] = text
    # Timeline/budget must remain To be confirmed unless a directly verified fact exists.
    return local.model_copy(update=updates)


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


def _shares_topic(text: str, requirement: Requirement) -> bool:
    question_words = {word.casefold() for word in _WORD.findall(text) if len(word) > 3}
    requirement_words = {
        word.casefold()
        for word in _WORD.findall(" ".join((requirement.title, requirement.description, requirement.evidence_quote or "")))
        if len(word) > 3 and word.casefold() not in _COMMON_WORDS
    }
    return bool(question_words & requirement_words) or any(
        marker in text.casefold() and marker in " ".join((requirement.title, requirement.description)).casefold()
        for marker in ("deadline", "budget", "provider", "date", "platform")
    )


def _text_uses_only_requirement_terms(text: str, requirements: list[Requirement]) -> bool:
    words = {word.casefold() for word in _WORD.findall(text) if len(word) >= 3}
    allowed = {
        word.casefold()
        for item in requirements
        for word in _WORD.findall(" ".join((item.title, item.description, item.evidence_quote or "")))
    }
    unsupported = {word for word in words if word not in allowed and word not in _COMMON_WORDS}
    return not unsupported
