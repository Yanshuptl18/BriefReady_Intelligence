"""End-to-end scope refinement: ID sanitization, context-rich gaps, deduplication, and traceability."""

from __future__ import annotations

import re

from app.schemas.brief import ProjectBrief, TO_BE_CONFIRMED
from app.schemas.deliverable import Deliverable
from app.schemas.question import ClarificationQuestion, QuestionPriority
from app.schemas.requirement import Requirement, RequirementCategory, RequirementStatus, VerificationOutcome
from app.services.scope_output_service import ScopeOutputs

_INTERNAL_ID_PATTERN = re.compile(
    r"\s*(?:\(\s*)?\b(?:requirement|missing|conflict|deliverable|role|demo-req|demo-q)-\d+(?:-\d+)?\b(?:\s*\))?",
    re.I,
)

_SPECIFIC_GAP_TEMPLATES: list[tuple[re.Pattern[str], str, QuestionPriority, str, str]] = [
    (
        re.compile(r"\bauthentication\s+method\b", re.I),
        "Which authentication method should users use (for example email/password, OAuth/SSO, magic link, or multi-factor login)?",
        QuestionPriority.BLOCKING,
        "Account and login flows cannot be designed securely until the authentication mechanism is chosen.",
        "Selected login method and password or session policy.",
    ),
    (
        re.compile(r"\bhosting\s+and\s+deployment\b", re.I),
        "Where should the web application be hosted and deployed (managed cloud, AWS/Azure/GCP, Vercel/Render, or existing infrastructure)?",
        QuestionPriority.IMPORTANT,
        "Hosting constraints affect architecture, runtime configuration, and operational costs.",
        "Target hosting environment or deployment constraints.",
    ),
    (
        re.compile(r"\bthird[- ]party\s+integration\b", re.I),
        "Which exact third-party services or external APIs must be integrated, and is API documentation or sandbox access available?",
        QuestionPriority.BLOCKING,
        "External service choices and API contracts govern integration effort and timeline.",
        "Named third-party systems and API access details.",
    ),
    (
        re.compile(r"\bnotification\s+triggers?\b", re.I),
        "Which events should trigger notifications, and which delivery channels or services (such as APNs/FCM push, email, or SMS) are required?",
        QuestionPriority.IMPORTANT,
        "Notification triggers and delivery services determine mobile permissions and backend scheduling.",
        "Trigger list and approved notification provider.",
    ),
    (
        re.compile(r"\boffline\s+sync\b", re.I),
        "Which screens or actions must work offline, and how should conflicting edits be resolved once connectivity returns?",
        QuestionPriority.IMPORTANT,
        "Offline data synchronization and conflict resolution shape local storage and API architecture.",
        "Offline scope and conflict resolution rule.",
    ),
    (
        re.compile(r"\bdevice\s+permissions?\b", re.I),
        "When a user denies device permissions (such as camera, location, or microphone), what fallback behavior should the app provide?",
        QuestionPriority.IMPORTANT,
        "App store approval and mobile usability require explicit permission prompts and denial fallbacks.",
        "Permission rationale and fallback behavior.",
    ),
    (
        re.compile(r"\bbackend\s+api\b", re.I),
        "Is there an existing backend API and data schema, or should new API endpoints be scoped as part of this project?",
        QuestionPriority.BLOCKING,
        "Mobile development effort depends directly on whether backend APIs already exist.",
        "Existing API specification or confirmation to build backend endpoints.",
    ),
    (
        re.compile(r"\bdata\s+ownership\b", re.I),
        "Who owns the source dataset, and are access permissions, credentials, and usage rights cleared for model training?",
        QuestionPriority.IMPORTANT,
        "Training pipelines cannot proceed until dataset access and legal usage rights are confirmed.",
        "Dataset owner and confirmed data access permissions.",
    ),
    (
        re.compile(r"\bprediction\s+target\b", re.I),
        "What exact prediction target variable, output classes, or forecast horizon should the model produce?",
        QuestionPriority.BLOCKING,
        "Model formulation, labeling, and evaluation depend on an unambiguous prediction target.",
        "Defined target variable, labels, or prediction output schema.",
    ),
    (
        re.compile(r"\bmodel\s+deployment\s+and\s+monitoring\b", re.I),
        "Should inference run in real time or batch mode, and what latency, drift monitoring, or retraining cadence is expected?",
        QuestionPriority.IMPORTANT,
        "Serving latency and monitoring expectations govern ML pipeline infrastructure.",
        "Inference mode, latency budget, and monitoring/retraining schedule.",
    ),
    (
        re.compile(r"\bdata\s+privacy\b", re.I),
        "What data anonymization, retention limits, and regulatory compliance controls (such as GDPR or HIPAA) apply to sensitive records?",
        QuestionPriority.BLOCKING,
        "Sensitive user or patient data requires verified privacy and compliance boundaries before handling.",
        "Required anonymization, retention, and compliance rules.",
    ),
]

_PRIORITY_RANK = {
    QuestionPriority.BLOCKING: 3,
    QuestionPriority.IMPORTANT: 2,
    QuestionPriority.MINOR: 1,
}


def sanitize_user_text(value: str) -> str:
    """Remove internal requirement or question IDs from user-facing strings while keeping readable spacing."""
    cleaned = _INTERNAL_ID_PATTERN.sub("", value)
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    cleaned = re.sub(r"\s+([?,.;:])", r"\1", cleaned)
    return cleaned.strip()


def refine_scope_outputs(requirements: list[Requirement], scope: ScopeOutputs) -> ScopeOutputs:
    """Apply deterministic hygiene, ID scrubbing, deduplication, and gap-to-brief traceability."""
    if scope.ai_draft_used:
        cleaned_questions = [
            q.model_copy(update={
                "question": sanitize_user_text(q.question),
                "reason": sanitize_user_text(q.reason),
            })
            for q in scope.questions
        ]
        return ScopeOutputs(
            questions=cleaned_questions,
            deliverables=scope.deliverables,
            project_brief=scope.project_brief,
            ai_draft_used=scope.ai_draft_used,
            fallback_category=scope.fallback_category,
        )

    req_by_id = {item.id: item for item in requirements}
    questions = _refine_questions(requirements, req_by_id, scope.questions)
    deliverables = _refine_deliverables(req_by_id, scope.deliverables)
    brief = _reconcile_open_questions_in_brief(scope.project_brief, questions)
    return ScopeOutputs(
        questions=questions,
        deliverables=deliverables,
        project_brief=brief,
        ai_draft_used=scope.ai_draft_used,
        fallback_category=scope.fallback_category,
    )


def _refine_questions(
    requirements: list[Requirement],
    req_by_id: dict[str, Requirement],
    questions: list[ClarificationQuestion],
) -> list[ClarificationQuestion]:
    refined: list[ClarificationQuestion] = []
    covered_req_ids: set[str] = set()

    for q in questions:
        rel = req_by_id.get(q.related_requirement_id)
        updated = _upgrade_question_from_requirement(q, rel)
        covered_req_ids.add(updated.related_requirement_id)
        refined.append(updated)

    # Ensure every missing-information gap has a contextual question when within budget.
    for req in requirements:
        if req.id in covered_req_ids:
            continue
        if req.category is RequirementCategory.MISSING_INFORMATION or req.status is RequirementStatus.MISSING:
            synthetic = ClarificationQuestion(
                id=f"q-gap-{len(refined) + 1}",
                question=f"Can you clarify {req.title.replace('Missing information:', '').strip()}?",
                priority=QuestionPriority.IMPORTANT,
                related_requirement_id=req.id,
                reason="This project specification was identified as missing from the request.",
                expected_clarification=f"Confirmed specification for {req.title.replace('Missing information:', '').strip()}.",
                needs_human_review=True,
            )
            refined.append(_upgrade_question_from_requirement(synthetic, req))
            covered_req_ids.add(req.id)

    # Deduplicate near-identical questions, preferring higher priority and specific text.
    deduped: list[ClarificationQuestion] = []
    by_topic: dict[str, int] = {}
    for item in refined:
        key = _question_topic_key(item.question, req_by_id.get(item.related_requirement_id))
        if key in by_topic:
            existing_idx = by_topic[key]
            existing = deduped[existing_idx]
            if _PRIORITY_RANK[item.priority] > _PRIORITY_RANK[existing.priority] or (
                _PRIORITY_RANK[item.priority] == _PRIORITY_RANK[existing.priority]
                and len(item.question) > len(existing.question)
            ):
                deduped[existing_idx] = item
            continue
        by_topic[key] = len(deduped)
        deduped.append(item)

    deduped.sort(key=lambda item: -_PRIORITY_RANK[item.priority])
    return [
        item.model_copy(update={"id": f"question-{idx}"})
        for idx, item in enumerate(deduped, start=1)
    ]


def _upgrade_question_from_requirement(
    question: ClarificationQuestion,
    requirement: Requirement | None,
) -> ClarificationQuestion:
    q_text = sanitize_user_text(question.question)
    reason = sanitize_user_text(question.reason)
    priority = question.priority
    expected = question.expected_clarification

    if requirement is not None:
        haystack = f"{requirement.title} {requirement.description} {q_text}"
        generic_question = "details for" in q_text.casefold() or "clarify missing information" in q_text.casefold() or "provide specifics" in q_text.casefold()
        for pattern, rich_q, rich_priority, rich_reason, rich_expected in _SPECIFIC_GAP_TEMPLATES:
            if pattern.search(haystack):
                if generic_question or requirement.category is RequirementCategory.MISSING_INFORMATION:
                    q_text = rich_q
                    priority = rich_priority
                    reason = rich_reason
                    expected = rich_expected
                break

    if requirement and requirement.verification_outcome is VerificationOutcome.CONTRADICTED:
        priority = QuestionPriority.BLOCKING

    return question.model_copy(
        update={
            "question": q_text,
            "reason": reason,
            "priority": priority,
            "expected_clarification": sanitize_user_text(expected),
        }
    )


def _refine_deliverables(
    req_by_id: dict[str, Requirement],
    deliverables: list[Deliverable],
) -> list[Deliverable]:
    refined: list[Deliverable] = []
    for item in deliverables:
        valid_ids = [rid for rid in item.related_requirement_ids if rid in req_by_id]
        if not valid_ids:
            continue
        refined.append(
            item.model_copy(
                update={
                    "title": sanitize_user_text(item.title),
                    "description": sanitize_user_text(item.description) if item.description else None,
                    "related_requirement_ids": valid_ids,
                }
            )
        )
    return refined


def _reconcile_open_questions_in_brief(
    brief: ProjectBrief,
    questions: list[ClarificationQuestion],
) -> ProjectBrief:
    if not questions:
        return brief
    lines = [
        f"- [{q.priority.value.capitalize()}] {q.question}"
        for q in questions
    ]
    return brief.model_copy(update={"open_questions": "\n".join(lines)}) if lines else brief


def _question_topic_key(question_text: str, requirement: Requirement | None) -> str:
    text = f"{question_text} {requirement.title if requirement else ''}".casefold()
    for token in (
        "payment provider",
        "authentication method",
        "budget range",
        "target deadline",
        "launch date",
        "mobile platform",
        "notification",
        "offline sync",
        "device permission",
        "backend api",
        "data source",
        "data ownership",
        "prediction target",
        "evaluation",
        "monitoring",
        "privacy",
        "hosting",
        "third-party",
    ):
        if token in text:
            return token
    words = re.findall(r"[a-z]{4,}", question_text.casefold())
    return " ".join(sorted(set(words[:5])))
