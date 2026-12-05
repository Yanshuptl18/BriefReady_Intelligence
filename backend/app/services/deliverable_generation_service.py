"""Build a small, traceable checklist from verified requirements."""

import re

from app.schemas.deliverable import Deliverable
from app.schemas.question import QuestionPriority
from app.schemas.requirement import (
    Requirement,
    RequirementCategory,
    RequirementStatus,
    VerificationOutcome,
)

_FEATURE_CATEGORIES = {
    RequirementCategory.PROJECT_OBJECTIVE,
    RequirementCategory.FUNCTIONAL,
    RequirementCategory.NON_FUNCTIONAL,
    RequirementCategory.INTEGRATION,
    RequirementCategory.CONSTRAINT,
    RequirementCategory.PLATFORM,
    RequirementCategory.DELIVERABLE,
    RequirementCategory.MISSING_INFORMATION,
}


def generate_deliverables(requirements: list[Requirement]) -> list[Deliverable]:
    output: list[Deliverable] = []
    seen: set[str] = set()
    for item in requirements:
        if item.category not in _FEATURE_CATEGORIES:
            continue
        if item.verification_outcome is VerificationOutcome.CONTRADICTED:
            continue
        if _planning_only(item) or item.category is RequirementCategory.UNCLEAR:
            continue
        if item.status is RequirementStatus.MISSING and not _missing_spec_is_relevant(item, requirements):
            continue
        if item.status is RequirementStatus.CONFIRMED and item.verification_outcome is not VerificationOutcome.SUPPORTED:
            continue

        key = _dedupe_key(item)
        if key in seen:
            continue
        seen.add(key)
        needs_confirmation = (
            item.status is not RequirementStatus.CONFIRMED
            or item.verification_outcome is not VerificationOutcome.SUPPORTED
            or item.needs_human_review
        )
        title = _checklist_title(item)
        output.append(
            Deliverable(
                id=f"deliverable-{item.id}",
                title=title,
                description=item.description,
                completed=False,
                related_requirement_ids=[item.id],
                priority=_priority(item),
                needs_confirmation=needs_confirmation,
                needs_human_review=item.needs_human_review or needs_confirmation,
                evidence_quote=item.evidence_quote,
                source_status=item.status,
                verification_outcome=item.verification_outcome,
            )
        )
        if len(output) >= 24:
            break
    return output


def _missing_spec_is_relevant(item: Requirement, requirements: list[Requirement]) -> bool:
    text = f"{item.title} {item.description}".casefold()
    if any(word in text for word in ("budget", "deadline", "target date", "timeline")):
        return False
    anchor = next((word for word in ("payment", "checkout", "billing", "database", "platform", "data source") if word in text), None)
    if anchor is None:
        return False
    return any(
        other.status is RequirementStatus.CONFIRMED
        and other.verification_outcome is VerificationOutcome.SUPPORTED
        and anchor in f"{other.title} {other.description}".casefold()
        for other in requirements
    )


def _checklist_title(item: Requirement) -> str:
    title = re.sub(r"^Missing information:\s*", "", item.title, flags=re.I).strip()
    if item.status is RequirementStatus.MISSING:
        return f"Confirm {title}"
    if re.match(r"^(i need|we need|the |customers? |users? |it should|the project should)\b", title, re.I):
        clause = re.split(r"\b(?:but|however|because|although)\b|[.;]", item.description, maxsplit=1, flags=re.I)[0]
        clause = re.sub(
            r"^(?:i need|we need|the project needs|the project should|the website should|the site should|customers should be able to|customers can|users should be able to|it should)\s+",
            "",
            clause,
            flags=re.I,
        ).strip(" .,!?")
        if clause:
            title = clause[:1].upper() + clause[1:]
    return title or "Project requirement"


def _priority(item: Requirement) -> QuestionPriority:
    if item.status is RequirementStatus.MISSING and item.category is RequirementCategory.INTEGRATION:
        return QuestionPriority.BLOCKING
    if item.status is RequirementStatus.MISSING:
        return QuestionPriority.IMPORTANT
    if item.status is RequirementStatus.UNCLEAR or item.needs_human_review:
        return QuestionPriority.MINOR
    return QuestionPriority.IMPORTANT


def _dedupe_key(item: Requirement) -> str:
    if item.evidence_quote:
        return " ".join(item.evidence_quote.casefold().split())
    return " ".join(item.title.casefold().split())


def _planning_only(item: Requirement) -> bool:
    text = f"{item.title} {item.description}".casefold()
    return item.status is not RequirementStatus.CONFIRMED and any(
        term in text for term in ("ready soon", "ready quickly", "deadline", "target date", "timeframe", "budget range")
    )
