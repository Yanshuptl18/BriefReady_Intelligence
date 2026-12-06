"""Build client-facing brief content without exposing internal review metadata."""

import re

from app.schemas.brief import ProjectBrief, TO_BE_CONFIRMED
from app.schemas.deliverable import Deliverable
from app.schemas.question import ClarificationQuestion, QuestionPriority
from app.schemas.requirement import (
    Requirement,
    RequirementCategory,
    RequirementStatus,
    VerificationOutcome,
)
from app.services.question_generation_service import sanitize_user_question_text
from app.services.text_utils import truncate_at_word_boundary


def build_project_brief(
    original_text: str,
    requirements: list[Requirement],
    deliverables: list[Deliverable],
    questions: list[ClarificationQuestion],
) -> ProjectBrief:
    supported = [item for item in requirements if _is_supported(item)]
    open_items = [item for item in requirements if not _is_supported(item)]
    objectives = _unique_items([item for item in supported if item.category is RequirementCategory.PROJECT_OBJECTIVE])
    functional = _unique_items([
        item for item in supported
        if item.category in {RequirementCategory.FUNCTIONAL, RequirementCategory.DELIVERABLE}
        and not _is_planning_only(item)
    ])
    non_functional = _unique_items([item for item in supported if item.category is RequirementCategory.NON_FUNCTIONAL])
    roles = _unique_items([item for item in supported if item.category is RequirementCategory.USER_ROLE])
    technical = _unique_items([
        item for item in supported
        if item.category in {
            RequirementCategory.INTEGRATION, RequirementCategory.CONSTRAINT,
            RequirementCategory.PLATFORM, RequirementCategory.DEPENDENCY_ASSUMPTION,
        }
    ])

    overview_item = next(iter(objectives), next(iter(functional), None))
    overview = _clean(overview_item.description) if overview_item else TO_BE_CONFIRMED
    if overview_item and overview_item.category is RequirementCategory.PROJECT_OBJECTIVE:
        functional = [item for item in functional if _normalize(item.description) != _normalize(overview_item.description)]
    objective_text = _numbered(objectives, "OBJ") or TO_BE_CONFIRMED
    functional_text = _numbered(functional, "FR") or TO_BE_CONFIRMED
    unclear_functional = _unique_items([
        item for item in open_items
        if item.category in {RequirementCategory.FUNCTIONAL, RequirementCategory.DELIVERABLE, RequirementCategory.UNCLEAR}
        and item.verification_outcome is not VerificationOutcome.CONTRADICTED
        and not _is_planning_only(item)
    ])
    if unclear_functional:
        unclear_block = "Unclear or missing scope (To be confirmed)\n" + "\n".join(
            f"- {_clean(item.title)}: To be confirmed." for item in unclear_functional
        )
        functional_text = "\n\n".join(
            part for part in (functional_text if functional_text != TO_BE_CONFIRMED else "", unclear_block) if part
        )
    excluded = _excluded_scope(requirements)
    if excluded:
        functional_text = "\n\n".join(
            part for part in (functional_text if functional_text != TO_BE_CONFIRMED else "", "Explicit exclusions\n" + "\n".join(f"- {line}" for line in excluded)) if part
        )
    conflicts = _conflict_items(requirements, excluded)
    if conflicts:
        functional_text = "\n\n".join(
            part for part in (functional_text if functional_text != TO_BE_CONFIRMED else "", "Conflicts to resolve\n" + "\n".join(f"- {line}" for line in conflicts)) if part
        )

    non_functional_text = _numbered(non_functional, "NFR") or TO_BE_CONFIRMED
    unclear_nfr = _unique_items([
        item for item in open_items
        if item.category is RequirementCategory.NON_FUNCTIONAL
        and item.verification_outcome is not VerificationOutcome.CONTRADICTED
    ])
    if unclear_nfr:
        nfr_block = "Unclear quality expectations (To be confirmed)\n" + "\n".join(
            f"- {_clean(item.title)}: To be confirmed." for item in unclear_nfr
        )
        non_functional_text = "\n\n".join(
            part for part in (non_functional_text if non_functional_text != TO_BE_CONFIRMED else "", nfr_block) if part
        )

    role_names = _dedupe(
        [entry for item in roles if (entry := _role_entry(item))]
        + _roles_from_source(original_text)
    )
    role_text = "\n".join(f"- {name}" for name in role_names) or TO_BE_CONFIRMED

    technical_lines = [_clean(item.description) for item in technical]
    for item in open_items:
        if item.category in {
            RequirementCategory.INTEGRATION, RequirementCategory.CONSTRAINT,
            RequirementCategory.PLATFORM, RequirementCategory.MISSING_INFORMATION,
            RequirementCategory.DEPENDENCY_ASSUMPTION,
        } and _is_technical(item):
            technical_lines.append(f"{_clean(item.title)}: To be confirmed.")
    blocking_risks = [
        f"Blocking decision: {_clean(item.question)}"
        for item in questions
        if item.priority is QuestionPriority.BLOCKING
    ]
    technical_lines.extend(blocking_risks)
    technical_text = "\n".join(_dedupe(technical_lines)) or TO_BE_CONFIRMED

    deliverable_text = "\n".join(
        f"- {_clean(item.title)}" for item in _dedupe_deliverables(deliverables)
    ) or TO_BE_CONFIRMED
    timeline = _planned_value(requirements, RequirementCategory.TIMELINE, original_text)
    budget = _planned_value(requirements, RequirementCategory.BUDGET, original_text)
    question_groups = []
    for priority in (QuestionPriority.BLOCKING, QuestionPriority.IMPORTANT, QuestionPriority.MINOR):
        lines = _dedupe([_clean(item.question) for item in questions if item.priority is priority])
        if lines:
            question_groups.append(f"{priority.value.title()}\n" + "\n".join(f"- {line}" for line in lines))

    return ProjectBrief(
        project_overview=overview,
        objectives=objective_text,
        functional_requirements=functional_text,
        non_functional_requirements=non_functional_text,
        user_roles_responsibilities=role_text,
        technical_considerations=technical_text,
        deliverables=deliverable_text,
        timeline=timeline,
        budget=budget,
        assumptions="No client-approved assumptions were identified.",
        open_questions="\n\n".join(question_groups) or "No unresolved questions were generated.",
    )


def _is_supported(item: Requirement) -> bool:
    return item.status is RequirementStatus.CONFIRMED and item.verification_outcome is VerificationOutcome.SUPPORTED


def _is_technical(item: Requirement) -> bool:
    if item.category is RequirementCategory.DEPENDENCY_ASSUMPTION:
        return True
    text = f"{item.title} {item.description}".casefold()
    return any(term in text for term in ("payment", "provider", "integration", "platform", "database", "hosting", "api", "depend"))


def _excluded_scope(requirements: list[Requirement]) -> list[str]:
    output = []
    for item in requirements:
        quote = item.evidence_quote or ""
        if item.verification_outcome is not VerificationOutcome.CONTRADICTED or not re.search(
            r"\b(?:no|not|never|without|exclude|excluded|mustn't|shouldn't|do not|doesn't)\b", quote, re.I
        ):
            continue
        label = _clean(item.title)
        label = re.sub(r"^(?:explicit exclusion|conflict):\s*", "", label, flags=re.I)
        output.append(f"{label} is excluded from the requested scope.")
    return _dedupe(output)


def _conflict_items(requirements: list[Requirement], excluded: list[str]) -> list[str]:
    excluded_norm = {_normalize(line) for line in excluded}
    output = []
    for item in requirements:
        if item.verification_outcome is not VerificationOutcome.CONTRADICTED:
            continue
        label = _clean(item.title)
        clean_label = re.sub(r"^(?:explicit exclusion|conflict):\s*", "", label, flags=re.I)
        if any(_normalize(clean_label) in ex for ex in excluded_norm):
            continue
        detail = _clean(item.description)
        output.append(f"{clean_label}: {detail}")
    return _dedupe(output)


def _is_planning_only(item: Requirement) -> bool:
    text = f"{item.title} {item.description}".casefold()
    return item.category in {RequirementCategory.TIMELINE, RequirementCategory.BUDGET} or any(
        term in text for term in ("ready soon", "ready quickly", "deadline", "target date", "timeframe")
    )


def _clean(value: str) -> str:
    value = sanitize_user_question_text(value)
    value = re.sub(r"\s+", " ", value).strip()
    value = re.sub(r"^(?:hi|hello|hey)[,!\s]+", "", value, flags=re.I)
    value = re.sub(r"^(?:i need|we need|i want|we want)\s+", "", value, flags=re.I)
    return truncate_at_word_boundary(value, 600, ellipsis=True)


def _numbered(items: list[Requirement], prefix: str) -> str:
    return "\n".join(f"{prefix}-{index:02d} — {_clean(item.description)}" for index, item in enumerate(items, 1))


def _bullets(items: list[Requirement]) -> str:
    return "\n".join(f"- {_clean(item.description)}" for item in items)


def _role_entry(item: Requirement) -> str | None:
    title_role = re.sub(r"^(?:user\s+role|role):\s*", "", item.title or "", flags=re.I)
    title_role = _clean(title_role).strip(" .:-")
    desc = _clean(item.description or "").strip(" .:-")
    known = _role_name(f"{title_role} {desc}")
    label = title_role or known or desc
    if not label:
        return None
    if label.islower():
        label = label[:1].upper() + label[1:]
    if desc and _normalize(desc) != _normalize(label) and len(desc.split()) >= 2:
        desc_text = desc[:1].upper() + desc[1:] if desc[:1].islower() else desc
        if _normalize(label) in _normalize(desc_text) and len(label.split()) <= 3:
            return desc_text
        return f"{label}: {desc_text}"
    return label


def _role_name(value: str) -> str | None:
    match = re.search(
        r"\b(customers?|users?|administrators?|admins?|staff|sellers?|buyers?|managers?|guests?|visitors?|approved\s+members?|members?|patients?|doctors?|clients?)\b",
        value,
        re.I,
    )
    return match.group(0).title() if match else None


def _roles_from_source(source: str) -> list[str]:
    role = r"(?:customers?|users?|administrators?|admins?|staff|sellers?|buyers?|managers?|guests?|visitors?|approved\s+members?)"
    action = r"(?:(?:can|may|must|should|will)\s+(?:be able to\s+)?(?:manage|browse|place|view|see|create|approve|sell|buy|list|register|purchase|order|upload|download|search|filter|access|edit|update|delete|submit|track|book|schedule|pay|checkout)|manage|browse|place|view|see|create|approve|sell|buy|list|are responsible for)"
    pattern = re.compile(rf"\b({role})\b.{{0,30}}\b{action}\b", re.I)
    output = []
    for sentence in re.split(r"(?<=[.!?])\s+|[\r\n]+", source):
        for match in pattern.finditer(sentence):
            output.append(match.group(1).title())
    return output


def _unique_items(items: list[Requirement]) -> list[Requirement]:
    output = []
    seen = set()
    for item in items:
        key = _normalize(item.description)
        if key and key not in seen:
            seen.add(key)
            output.append(item)
    return output


def _dedupe_deliverables(items: list[Deliverable]) -> list[Deliverable]:
    output, seen = [], set()
    for item in items:
        key = _normalize(item.title)
        if key and key not in seen:
            seen.add(key)
            output.append(item)
    return output


def _dedupe(lines: list[str]) -> list[str]:
    output, seen = [], set()
    for line in lines:
        key = _normalize(line)
        if key and key not in seen:
            seen.add(key)
            output.append(line)
    return output


def _normalize(value: str) -> str:
    return " ".join(re.sub(r"[^\w]+", " ", value.casefold()).split())


def _planned_value(requirements: list[Requirement], category: RequirementCategory, source: str) -> str:
    for item in requirements:
        if item.category is category and _is_supported(item) and item.evidence_quote:
            match = re.search(re.escape(item.evidence_quote), source, re.I)
            if match:
                return _clean(match.group(0))
    return TO_BE_CONFIRMED
