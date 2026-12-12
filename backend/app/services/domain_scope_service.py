"""Consistent scope reconciliation across AI-generated and deterministic outputs."""

from __future__ import annotations

import re

from app.schemas.brief import ProjectBrief
from app.schemas.deliverable import Deliverable
from app.schemas.question import ClarificationQuestion, QuestionPriority
from app.schemas.requirement import Requirement, RequirementCategory, RequirementStatus, VerificationOutcome
from app.services.scope_output_service import ScopeOutputs

_INTERNAL_ID_PATTERN = re.compile(
    r"\s*(?:\[\s*|\(\s*)?(?:(?:under|for|per|ref:?|id:?)\s+)?\b(?:"
    r"(?:requirement|deliverable|question|demo-req|demo-q|req)-\d+(?:-\d+)?|"
    r"conflict-[a-z0-9_]+-\d+|"
    r"missing-(?:budget-range|\d+)|"
    r"role-\d+"
    r")\b(?:\s*\]|\s*\))?",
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

_BLOCKING_TOPIC_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bpayment\s+(?:provider|gateway|processor)\b", re.I),
    re.compile(r"\bauthentication\s+method\b", re.I),
    re.compile(r"\btarget\s+mobile\s+platform\b|\bandroid\s+or\s+ios\b", re.I),
    re.compile(r"\bdata\s+source\b", re.I),
    re.compile(r"\bprediction\s+target\b", re.I),
    re.compile(r"\bdata\s+privacy\b", re.I),
    re.compile(r"\bthird[- ]party\s+integration\b", re.I),
    re.compile(r"\bbackend\s+api\b", re.I),
)

_IMPORTANT_TOPIC_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bbudget(?:\s+range)?\b", re.I),
    re.compile(r"\b(?:target\s+deadline|launch\s+date|timeframe)\b", re.I),
    re.compile(r"\b(?:model\s+evaluation|evaluation\s+criteria|metric)\b", re.I),
    re.compile(r"\bhosting\s+and\s+deployment\b", re.I),
    re.compile(r"\bnotification\s+triggers?\b", re.I),
    re.compile(r"\boffline\s+sync\b", re.I),
    re.compile(r"\bdevice\s+permissions?\b", re.I),
    re.compile(r"\bdata\s+ownership\b", re.I),
    re.compile(r"\bmodel\s+deployment\s+and\s+monitoring\b", re.I),
)

_CANONICAL_TOPIC_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("payment provider", re.compile(r"\bpayment\s+(?:provider|gateway|processor|method)\b", re.I)),
    ("authentication method", re.compile(r"\b(?:authentication|login|sign[- ]in)\s+method\b|\bwhich\s+authentication\b", re.I)),
    ("budget range", re.compile(r"\bbudget(?:\s+range)?\b", re.I)),
    ("target deadline", re.compile(r"\b(?:target\s+deadline|launch\s+date|target\s+timeframe|completion\s+date)\b", re.I)),
    ("mobile platform", re.compile(r"\b(?:target\s+mobile\s+platform|android\s+or\s+ios)\b", re.I)),
    ("notification", re.compile(r"\bnotification\s+triggers?\b|\bdelivery\s+channels\b", re.I)),
    ("offline sync", re.compile(r"\boffline\s+sync\b|\bconflict(?:ing)?\s+edits\b", re.I)),
    ("device permission", re.compile(r"\bdevice\s+permissions?\b", re.I)),
    ("backend api", re.compile(r"\bbackend\s+api\b", re.I)),
    ("data source", re.compile(r"\bdata\s+source\b|\bdataset\s+source\b", re.I)),
    ("data ownership", re.compile(r"\bdata\s+ownership\b|\busage\s+rights\b", re.I)),
    ("prediction target", re.compile(r"\bprediction\s+target\b", re.I)),
    ("evaluation", re.compile(r"\b(?:model\s+evaluation|evaluation\s+criteria)\b", re.I)),
    ("monitoring", re.compile(r"\bmodel\s+deployment\s+and\s+monitoring\b|\bdrift\s+monitoring\b", re.I)),
    ("privacy", re.compile(r"\bdata\s+privacy\b|\banonymization\b", re.I)),
    ("hosting", re.compile(r"\bhosting\s+and\s+deployment\b", re.I)),
    ("third-party", re.compile(r"\bthird[- ]party\s+(?:integration|services)\b", re.I)),
)


def sanitize_user_text(value: str | None) -> str:
    """Remove internal requirement/question IDs from user-facing text while staying idempotent."""
    if not value:
        return ""
    cleaned = _INTERNAL_ID_PATTERN.sub("", value)
    cleaned = re.sub(r"\(\s*\)|\[\s*\]", "", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    cleaned = re.sub(r"\s+([?,.;:])", r"\1", cleaned)
    return cleaned.strip()


def refine_scope_outputs(requirements: list[Requirement], scope: ScopeOutputs) -> ScopeOutputs:
    """Run unified, idempotent scope reconciliation across AI-generated and deterministic outputs."""
    req_by_id = {item.id: item for item in requirements}
    preserve_ai_wording = scope.ai_draft_used

    questions = _refine_questions(
        requirements,
        req_by_id,
        scope.questions,
        preserve_ai_wording=preserve_ai_wording,
    )
    deliverables = _refine_deliverables(req_by_id, scope.deliverables)
    brief = _reconcile_brief(scope.project_brief, questions)
    return ScopeOutputs(
        questions=questions,
        deliverables=deliverables,
        project_brief=brief,
        ai_draft_used=scope.ai_draft_used,
        fallback_category=scope.fallback_category,
        partial_fallback=scope.partial_fallback,
        fallback_details=list(scope.fallback_details),
    )


def _refine_questions(
    requirements: list[Requirement],
    req_by_id: dict[str, Requirement],
    questions: list[ClarificationQuestion],
    *,
    preserve_ai_wording: bool = False,
) -> list[ClarificationQuestion]:
    refined: list[ClarificationQuestion] = []
    covered_req_ids: set[str] = set()

    for q in questions:
        if q.related_requirement_id not in req_by_id:
            continue
        rel = req_by_id[q.related_requirement_id]
        updated = _reconcile_question(q, rel, preserve_ai_wording=preserve_ai_wording)
        covered_req_ids.add(updated.related_requirement_id)
        refined.append(updated)

    # Ensure every missing-information gap has a linked clarification question without inventing features.
    for req in requirements:
        if req.id in covered_req_ids:
            continue
        if req.category is RequirementCategory.MISSING_INFORMATION or req.status is RequirementStatus.MISSING:
            label = req.title.replace("Missing information:", "").strip() or req.description
            synthetic = ClarificationQuestion(
                id=f"q-gap-{len(refined) + 1}",
                question=f"Can you clarify {label}?",
                priority=QuestionPriority.IMPORTANT,
                related_requirement_id=req.id,
                reason="This project specification was identified as missing from the request.",
                expected_clarification=f"Confirmed specification for {label}.",
                needs_human_review=True,
            )
            refined.append(_reconcile_question(synthetic, req, preserve_ai_wording=False))
            covered_req_ids.add(req.id)

    # Deduplicate duplicates safely without merging distinct questions on different details.
    deduped: list[ClarificationQuestion] = []
    by_topic: dict[str, int] = {}
    for item in refined:
        key = _question_topic_key(item.question, req_by_id.get(item.related_requirement_id))
        if key in by_topic:
            existing_idx = by_topic[key]
            existing = deduped[existing_idx]
            if _prefer_question(item, existing):
                deduped[existing_idx] = item
            continue
        by_topic[key] = len(deduped)
        deduped.append(item)

    deduped.sort(key=lambda item: -_PRIORITY_RANK[item.priority])
    return [
        item.model_copy(update={"id": f"question-{idx}"})
        for idx, item in enumerate(deduped, start=1)
    ]


def _prefer_question(candidate: ClarificationQuestion, current: ClarificationQuestion) -> bool:
    if _PRIORITY_RANK[candidate.priority] != _PRIORITY_RANK[current.priority]:
        return _PRIORITY_RANK[candidate.priority] > _PRIORITY_RANK[current.priority]
    return len(candidate.question) > len(current.question)


def _reconcile_question(
    question: ClarificationQuestion,
    requirement: Requirement | None,
    *,
    preserve_ai_wording: bool = False,
) -> ClarificationQuestion:
    q_text = sanitize_user_text(question.question)
    reason = sanitize_user_text(question.reason) if question.reason is not None else None
    priority = question.priority
    expected = (
        sanitize_user_text(question.expected_clarification)
        if question.expected_clarification is not None
        else None
    )

    if requirement is not None:
        haystack = f"{requirement.title} {requirement.description} {q_text}"
        generic_question = (
            "details for" in q_text.casefold()
            or "clarify missing information" in q_text.casefold()
            or "provide specifics" in q_text.casefold()
            or q_text.casefold().startswith("can you clarify ")
        )
        for pattern, rich_q, rich_priority, rich_reason, rich_expected in _SPECIFIC_GAP_TEMPLATES:
            if pattern.search(haystack):
                if generic_question or not preserve_ai_wording:
                    q_text = rich_q
                    reason = rich_reason
                    expected = rich_expected
                if _PRIORITY_RANK[rich_priority] > _PRIORITY_RANK[priority]:
                    priority = rich_priority
                break
        priority = _aligned_priority(haystack, requirement, priority)

    return question.model_copy(
        update={
            "question": q_text,
            "reason": reason,
            "priority": priority,
            "expected_clarification": expected,
        }
    )


def _aligned_priority(
    haystack: str,
    requirement: Requirement,
    current: QuestionPriority,
) -> QuestionPriority:
    if requirement.verification_outcome is VerificationOutcome.CONTRADICTED:
        return QuestionPriority.BLOCKING
    if any(pattern.search(haystack) for pattern in _BLOCKING_TOPIC_PATTERNS):
        return QuestionPriority.BLOCKING
    if any(pattern.search(haystack) for pattern in _IMPORTANT_TOPIC_PATTERNS):
        if _PRIORITY_RANK[current] < _PRIORITY_RANK[QuestionPriority.IMPORTANT]:
            return QuestionPriority.IMPORTANT
    return current


def _refine_deliverables(
    req_by_id: dict[str, Requirement],
    deliverables: list[Deliverable],
) -> list[Deliverable]:
    refined: list[Deliverable] = []
    seen: set[str] = set()
    for item in deliverables:
        valid_ids = [rid for rid in item.related_requirement_ids if rid in req_by_id]
        if not valid_ids:
            continue
        clean_title = sanitize_user_text(item.title)
        if not clean_title:
            continue
        dedupe_key = f"{clean_title.casefold()}::{','.join(valid_ids)}"
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        refined.append(
            item.model_copy(
                update={
                    "title": clean_title,
                    "description": sanitize_user_text(item.description) if item.description else None,
                    "related_requirement_ids": valid_ids,
                }
            )
        )
    return refined


def _reconcile_brief(
    brief: ProjectBrief,
    questions: list[ClarificationQuestion],
) -> ProjectBrief:
    updates: dict[str, str] = {}
    for field in (
        "project_overview",
        "objectives",
        "functional_requirements",
        "non_functional_requirements",
        "user_roles_responsibilities",
        "technical_considerations",
        "deliverables",
        "timeline",
        "budget",
        "assumptions",
    ):
        value = getattr(brief, field)
        cleaned = sanitize_user_text(value) if value else value
        if cleaned != value:
            updates[field] = cleaned

    if questions:
        updates["open_questions"] = "\n".join(
            f"- [{q.priority.value.capitalize()}] {q.question}"
            for q in questions
        )
    elif not brief.open_questions or brief.open_questions.strip() == "":
        updates["open_questions"] = "No unresolved questions were generated."
    elif _INTERNAL_ID_PATTERN.search(brief.open_questions):
        updates["open_questions"] = sanitize_user_text(brief.open_questions)

    return brief.model_copy(update=updates) if updates else brief


def _question_topic_key(question_text: str, requirement: Requirement | None) -> str:
    combined = f"{question_text} {requirement.title if requirement else ''}".casefold()
    for canonical, pattern in _CANONICAL_TOPIC_RULES:
        if pattern.search(combined):
            return f"topic:{canonical}"
    words = re.findall(r"[a-z]{4,}", question_text.casefold())
    req_ref = requirement.id if requirement is not None else ""
    return f"req:{req_ref}::" + " ".join(sorted(set(words)))
