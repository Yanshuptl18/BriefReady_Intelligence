"""Assemble a traceable brief from the verified requirement set."""

import re

from app.schemas.brief import ProjectBrief, TO_BE_CONFIRMED
from app.schemas.deliverable import Deliverable
from app.schemas.question import ClarificationQuestion
from app.schemas.requirement import (
    Requirement,
    RequirementCategory,
    RequirementStatus,
    VerificationOutcome,
)

_FUNCTIONAL = {
    RequirementCategory.PROJECT_OBJECTIVE,
    RequirementCategory.FUNCTIONAL,
    RequirementCategory.DELIVERABLE,
    RequirementCategory.USER_ROLE,
}
_NON_FUNCTIONAL = {RequirementCategory.NON_FUNCTIONAL}
_TECHNICAL = {
    RequirementCategory.INTEGRATION,
    RequirementCategory.CONSTRAINT,
    RequirementCategory.PLATFORM,
    RequirementCategory.DEPENDENCY_ASSUMPTION,
}


def build_project_brief(
    original_text: str,
    requirements: list[Requirement],
    deliverables: list[Deliverable],
    questions: list[ClarificationQuestion],
) -> ProjectBrief:
    included = [r for r in requirements if _is_supported(r)]
    uncertain = [
        r for r in requirements
        if r.status is RequirementStatus.MISSING
        or r.status is RequirementStatus.UNCLEAR
        or r.verification_outcome in {
            VerificationOutcome.PARTIALLY_SUPPORTED,
            VerificationOutcome.INSUFFICIENT_EVIDENCE,
        }
    ]
    excluded = [r for r in requirements if _is_explicitly_excluded(r)]

    overview_source = next(
        (r for r in included if r.category is RequirementCategory.PROJECT_OBJECTIVE),
        next((r for r in included if r.category in _FUNCTIONAL), None),
    )
    overview = _requirement_line(overview_source) if overview_source else TO_BE_CONFIRMED

    objectives = _lines(_unique([r for r in included if r.category is RequirementCategory.PROJECT_OBJECTIVE]))
    if not objectives:
        objectives = _lines([r for r in included if r.category in _FUNCTIONAL][:6])

    functional_rows = [
        r for r in included
        if r.category in _FUNCTIONAL and not _is_planning_only(r)
    ]
    functional = _lines(_unique(functional_rows))
    functional += _section("Unclear or missing scope", _unique(uncertain))
    functional += _section("Explicitly excluded by the request", _unique(excluded))

    non_functional = _lines(_unique([r for r in included if r.category in _NON_FUNCTIONAL]))
    non_functional += _section("Unclear non-functional scope", _unique([r for r in uncertain if r.category in _NON_FUNCTIONAL]))

    technical = _lines(_unique([r for r in included if r.category in _TECHNICAL]))
    technical += _section(
        "Technical choices to confirm",
        [r for r in uncertain if r.category in _TECHNICAL or _is_technical_missing(r)],
    )

    deliverable_text = "\n".join(
        f"- [{'To be confirmed' if item.needs_confirmation else 'Included'}] {item.title}"
        + (f" (requirements: {', '.join(item.related_requirement_ids)})" if item.related_requirement_ids else "")
        for item in deliverables
    ) or TO_BE_CONFIRMED

    timeline = _planned_value(requirements, RequirementCategory.TIMELINE, original_text)
    budget = _planned_value(requirements, RequirementCategory.BUDGET, original_text)
    open_questions = "\n".join(
        f"- [{question.priority.value}] {question.question}"
        + (f" (requirement: {question.related_requirement_id})" if question.related_requirement_id else "")
        for question in questions
    ) or "No additional questions were generated from the verified requirements."

    return ProjectBrief(
        project_overview=overview,
        objectives=objectives,
        functional_requirements=functional or TO_BE_CONFIRMED,
        non_functional_requirements=non_functional or TO_BE_CONFIRMED,
        technical_considerations=technical or TO_BE_CONFIRMED,
        deliverables=deliverable_text,
        timeline=timeline,
        budget=budget,
        assumptions="No additional assumptions are treated as client-confirmed.",
        open_questions=open_questions,
    )


def _is_supported(requirement: Requirement) -> bool:
    return (
        requirement.status is RequirementStatus.CONFIRMED
        and requirement.verification_outcome is VerificationOutcome.SUPPORTED
    )


def _is_explicitly_excluded(requirement: Requirement) -> bool:
    if requirement.verification_outcome is not VerificationOutcome.CONTRADICTED:
        return False
    quote = (requirement.evidence_quote or "").casefold()
    return bool(re.search(r"\b(no|not|never|mustn't|shouldn't|do not|doesn't|without|exclude)\b", quote))


def _is_technical_missing(requirement: Requirement) -> bool:
    if requirement.category is not RequirementCategory.MISSING_INFORMATION:
        return False
    label = f"{requirement.title} {requirement.description}".casefold()
    return any(term in label for term in ("provider", "payment", "integration", "platform", "database", "hosting", "api"))


def _requirement_line(requirement: Requirement | None) -> str:
    if requirement is None:
        return ""
    return _format_requirement(requirement)


def _lines(requirements: list[Requirement]) -> str:
    return "\n".join(f"- {_format_requirement(item)}" for item in requirements)


def _section(title: str, requirements: list[Requirement]) -> str:
    if not requirements:
        return ""
    return f"\n{title}:\n" + "\n".join(f"- {_format_requirement(item)}" for item in requirements)


def _format_requirement(requirement: Requirement) -> str:
    state = (
        "Confirmed / supported"
        if _is_supported(requirement)
        else f"{requirement.status.value.replace('_', ' ').title()} / {requirement.verification_outcome.value.replace('_', ' ')}"
    )
    line = f"[{state}; {requirement.id}] {requirement.description}"
    if requirement.needs_human_review:
        line += " [human review needed]"
    if requirement.evidence_quote:
        line += f" Source: “{requirement.evidence_quote}”"
    return line


def _planned_value(
    requirements: list[Requirement], category: RequirementCategory, source: str
) -> str:
    matching = [r for r in requirements if r.category is category]
    confirmed = next((r for r in matching if _is_supported(r)), None)
    if confirmed and confirmed.evidence_quote and confirmed.evidence_quote in source:
        return confirmed.evidence_quote
    unclear = next((r for r in matching if r.status is RequirementStatus.UNCLEAR and r.evidence_quote), None)
    if unclear:
        return f"Client wording: “{unclear.evidence_quote}” Target {category.value}: {TO_BE_CONFIRMED}"
    return TO_BE_CONFIRMED


def _unique(requirements: list[Requirement]) -> list[Requirement]:
    output = []
    seen = set()
    for item in requirements:
        quote = " ".join((item.evidence_quote or "").casefold().split())
        key = quote or f"{item.category}:{' '.join(item.title.casefold().split())}"
        if key not in seen:
            seen.add(key)
            output.append(item)
    return output


def _is_planning_only(requirement: Requirement) -> bool:
    text = f"{requirement.title} {requirement.description}".casefold()
    return requirement.status is not RequirementStatus.CONFIRMED and any(
        term in text for term in ("ready soon", "ready quickly", "deadline", "target date", "timeframe")
    )
