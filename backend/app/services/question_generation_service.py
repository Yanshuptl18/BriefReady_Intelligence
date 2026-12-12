"""Conservative client questions derived only from unresolved verified requirements."""

import re

from app.schemas.question import ClarificationQuestion, QuestionPriority
from app.schemas.requirement import (
    Requirement,
    RequirementCategory,
    RequirementStatus,
    VerificationOutcome,
)
from app.services.text_utils import truncate_at_word_boundary

_DANGLING_TOPIC_TAIL = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "to", "of", "in", "on", "at", "for", "by", "with", "from", "if",
    "only", "unless", "except", "and", "or", "but", "as", "can", "could",
    "may", "might", "must", "shall", "should", "will", "would", "that",
    "which", "when", "where", "who", "handle", "their", "your", "our",
    "its", "this", "these", "those", "not",
}
_CONDITIONAL_CLAUSE = re.compile(
    r"\b(?:only\s+if|unless|except(?:\s+(?:for|when|if|that))?|provided\s+that|"
    r"as\s+long\s+as|excluding|subject\s+to\s+approval|when\s+approved)\b",
    re.I,
)
_VAGUE_PERFORMANCE = re.compile(
    r"\b(?:fast|quick|quickly|responsive|speed|latency|response\s+time|load\s+time|scalab\w*)\b",
    re.I,
)
_VAGUE_UX = re.compile(
    r"\b(?:modern|intuitive|user[- ]friendly|simple|easy|clean|sleek|polished)\b",
    re.I,
)
_VAGUE_SECURITY = re.compile(r"\b(?:secure|security|robust|reliable|reliability)\b", re.I)
_VAGUE_OPTIONS = re.compile(r"\b(?:maybe|somehow|etc\.?|not\s+sure|undecided|flexible)\b", re.I)
_ACRONYM_PREFIX = re.compile(r"^[A-Z]{2,}(?:\b|[/-])")
_ACCESS_AUTH_MARKERS = (
    "website access",
    "publicly accessible",
    "public access",
    "open to everyone",
    "without authentication",
    "without login",
    "without logging in",
    "no login",
    "no authentication",
    "members only",
    "approved members",
    "approved users",
    "authentication",
    "sign in",
    "sign-in",
    "log in",
    "login",
    "public",
    "member",
)


def generate_questions(
    original_text: str, requirements: list[Requirement]
) -> list[ClarificationQuestion]:
    """Generate one practical question per distinct unresolved requirement."""
    source = _normalize(original_text)
    questions_by_topic: dict[str, tuple[int, ClarificationQuestion]] = {}

    for requirement in requirements:
        if not _requires_clarification(requirement):
            continue
        if _has_more_specific_category(requirement, requirements):
            continue
        question_text, expected = _question_for(requirement)
        normalized = _normalize(question_text)
        if _already_answered(source, requirement):
            continue
        priority = _priority(requirement, requirements)
        specificity = _specificity(requirement)
        candidate = ClarificationQuestion(
                id=f"question-{requirement.id}",
                question=question_text,
                priority=priority,
                related_requirement_id=requirement.id,
                reason=_reason(requirement),
                expected_clarification=expected,
                needs_human_review=True,
            )
        evidence_key = _normalize(requirement.evidence_quote or "")
        topic_key = _group_key(requirement) or evidence_key or normalized
        previous = questions_by_topic.get(topic_key)
        if previous is None or specificity > previous[0]:
            questions_by_topic[topic_key] = (specificity, candidate)
    return [item for _, item in list(questions_by_topic.values())[:12]]


def _requires_clarification(requirement: Requirement) -> bool:
    return (
        requirement.status is not RequirementStatus.CONFIRMED
        or requirement.verification_outcome is not VerificationOutcome.SUPPORTED
        or requirement.needs_human_review
    )


def _question_for(requirement: Requirement) -> tuple[str, str]:
    topic = _topic(requirement)
    category = requirement.category
    text = f"{requirement.title} {requirement.description}".casefold()
    if requirement.verification_outcome is VerificationOutcome.CONTRADICTED:
        if "role permission conflict" in f"{requirement.description} {requirement.verification_explanation}".casefold():
            match = re.search(r"role permission conflict on '([^']+)'", f"{requirement.description} {requirement.verification_explanation}", re.I)
            action_target = match.group(1) if match else topic
            return (
                f"Which user roles should be permitted or restricted for '{action_target}'?",
                f"Confirmed role permissions and any allowed exceptions for {action_target}.",
            )
        if "deadline" in text or category is RequirementCategory.TIMELINE:
            return "Which project completion date should the team plan against?", "The agreed project deadline."
        if _mentions_access_or_auth_conflict(text):
            return (
                "Should this resource be publicly accessible without login, or restricted to authenticated and approved users?",
                "The intended access and authentication policy.",
            )
        if "platform" in text or "mobile-only" in text or "desktop-only" in text:
            if "android-only" in text or "ios-only" in text:
                return "Should the application target Android only or iOS only?", "The supported mobile platform."
            return "Should the application support mobile devices only, or desktop devices only?", "The supported target platform."
        if "payment" in text:
            if "cash" in text:
                return "Should the shop accept cash, or must cash payments be excluded?", "The accepted payment methods."
            return "Should the project accept cash only, or card payments only?", "The accepted payment method."
        if category is RequirementCategory.BUDGET:
            return "Which project budget amount should the team use?", "The agreed project budget."
        return f'The request gives conflicting direction regarding "{topic}". Which direction should the team follow?', f"The preferred direction for {topic}."
    if requirement.verification_outcome is VerificationOutcome.PARTIALLY_SUPPORTED and "role permissions for '" in (requirement.verification_explanation or "").casefold():
        match = re.search(r"role permissions for '([^']+)'", requirement.verification_explanation or "", re.I)
        action_target = match.group(1) if match else topic
        return (
            f"How should role permission scopes or exceptions be bounded for '{action_target}'?",
            f"Confirmed role permission boundaries and allowed exceptions for {action_target}.",
        )
    if category is RequirementCategory.TIMELINE or any(word in text for word in ("deadline", "launch date", "target date", "timeframe", "timeline")):
        return "What is the expected project timeline or target launch date?", "A target date or planning timeframe."
    if category is RequirementCategory.BUDGET or "budget" in text:
        return "What budget range should we plan for?", "An approximate project budget range."
    if any(word in text for word in ("provider", "gateway", "processor")) and any(word in text for word in ("payment", "checkout", "billing")):
        return (
            "Which payment provider would you prefer, or would you like us to recommend suitable options?",
            "A provider choice or permission to recommend options.",
        )
    if (
        category is RequirementCategory.PLATFORM
        or any(word in text for word in ("technology", "technologies", "tech stack", "framework", "mobile platform", "android or ios"))
    ):
        if "android" in text or "ios" in text or "mobile platform" in text:
            return (
                "Should the mobile application support Android, iOS, or both platforms?",
                "The supported mobile platform(s).",
            )
        return (
            "Which technologies or platforms should be used?",
            "Preferred technologies, frameworks, or target platforms.",
        )
    if "prediction target" in text:
        return (
            "What exact prediction target, labels, or forecast horizon should the model produce?",
            "Defined target variable, labels, or prediction output schema.",
        )
    if "data source" in text or ("dataset" in text and requirement.status is RequirementStatus.MISSING):
        return (
            "Which data sources or formats will supply training and inference data?",
            "Confirmed dataset source, format, and access rights.",
        )
    if "evaluation" in text or "model evaluation" in text or ("metric" in text and requirement.status is RequirementStatus.MISSING):
        return (
            "Which evaluation metrics and success thresholds should measure model readiness?",
            "Target evaluation metrics and acceptance thresholds.",
        )
    if "acceptance criteria" in text or "success criteria" in text:
        return (
            "Which measurable acceptance criteria must be met before sign-off?",
            "Confirmed acceptance criteria.",
        )
    if requirement.status is RequirementStatus.MISSING:
        if topic.casefold() in {"this requirement", "project requirement", "missing information", "unclear requirement"}:
            return (
                "Which specific project details or technical constraints are still needed here?",
                "Confirmed specification for this missing item.",
            )
        formatted_topic = topic if _ACRONYM_PREFIX.match(topic) else (topic[0].casefold() + topic[1:])
        if formatted_topic.endswith(("details", "criteria", "environment", "controls", "plan", "policy", "behavior", "permissions", "specification")):
            return f"Which {formatted_topic} should be confirmed?", f"Confirmed {formatted_topic}."
        return f"Which {formatted_topic} details should be confirmed?", f"Confirmed {formatted_topic} specification."
    if _CONDITIONAL_CLAUSE.search(topic):
        return (
            f'What conditions must "{topic}" satisfy?',
            f"Confirmed conditions and exceptions for {topic}.",
        )
    if topic.casefold() in {"this requirement", "project requirement", "unclear requirement"}:
        return (
            "Which specific capabilities or constraints should be confirmed before implementation?",
            "Confirmed scope and acceptance criteria.",
        )
    if _VAGUE_PERFORMANCE.search(topic):
        return (
            f'What measurable performance or response-time targets should "{topic}" meet?',
            f"Measurable speed or scalability targets for {topic}.",
        )
    if _VAGUE_UX.search(topic):
        return (
            f'What specific design or usability criteria should "{topic}" meet?',
            f"Concrete design or usability expectations for {topic}.",
        )
    if _VAGUE_SECURITY.search(topic):
        return (
            f'What specific security or reliability controls are required for "{topic}"?',
            f"Concrete security or reliability controls for {topic}.",
        )
    if _VAGUE_OPTIONS.search(topic):
        return (
            f'Which specific options should be confirmed for "{topic}"?',
            f"Confirmed options and scope for {topic}.",
        )
    return f'What specific scope or acceptance criteria should apply to "{topic}"?', f"The intended scope or acceptance criteria for {topic}."


_INTERNAL_ID_PHRASE = re.compile(
    r"\s*(?:\b(?:under|for|in|from|about|regarding|per|on|of)\s+|[\(\[]\s*)?\b(?:requirement|missing|deliverable|conflict|question|req)-[a-z0-9-]+\b(?:\s*[\)\]])?",
    re.I,
)


def sanitize_user_question_text(text: str) -> str:
    """Remove backend requirement/item IDs from client-facing question text."""
    cleaned = _INTERNAL_ID_PHRASE.sub("", text)
    cleaned = re.sub(r"\s+([?.!,;:])", r"\1", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" ,;:-")
    return cleaned


def _clean_topic_phrase(raw: str) -> str:
    phrase = re.sub(
        r"^(?:missing information|unclear requirement|unclear|requirement|project objective|constraint|integration|platform|functional|non[- ]functional):\s*",
        "",
        raw,
        flags=re.I,
    )
    phrase = sanitize_user_question_text(phrase)
    phrase = re.sub(r"\s+", " ", phrase).strip(" .:;-")
    return phrase


def _is_incomplete_phrase(phrase: str) -> bool:
    if not phrase:
        return True
    if phrase.endswith(("…", "...")):
        return True
    last_word = phrase.split()[-1].rstrip(",;:-").casefold()
    return last_word in _DANGLING_TOPIC_TAIL


def _shorten_topic_preserving_meaning(phrase: str, max_chars: int = 150) -> str:
    if len(phrase) <= max_chars:
        return phrase
    for match in re.finditer(r"[.;:]|,\s+(?=(?:and|or|while|whereas|so|which|where)\b)", phrase):
        if 45 <= match.start() <= max_chars:
            clause = phrase[: match.start()].strip(" ,;:-")
            if clause and not _is_incomplete_phrase(clause):
                return clause
    bounded = truncate_at_word_boundary(phrase, max_chars)
    words = bounded.split()
    while len(words) > 2 and words[-1].rstrip(",;:-").casefold() in _DANGLING_TOPIC_TAIL:
        words.pop()
    return " ".join(words).strip(" ,;:-") or bounded


def _looks_like_clause(phrase: str) -> bool:
    words = phrase.split()
    if len(words) >= 6:
        return True
    return bool(
        re.search(
            r"\b(?:only if|unless|except|provided that|as long as|must|should|shall|will|can|cannot|must not|without)\b",
            phrase,
            re.I,
        )
    )


def _topic(requirement: Requirement) -> str:
    title = _clean_topic_phrase(requirement.title)
    description = _clean_topic_phrase(requirement.description)
    if (
        description
        and description.casefold() != title.casefold()
        and (_is_incomplete_phrase(title) or (len(description) > len(title) and len(title.split()) <= 8))
    ):
        chosen = description
    else:
        chosen = title or description
    chosen = _shorten_topic_preserving_meaning(chosen, max_chars=150)
    words = chosen.split()
    while len(words) > 1 and words[-1].rstrip(",;:-").casefold() in _DANGLING_TOPIC_TAIL:
        words.pop()
    chosen = " ".join(words).strip(" ,;:-") or chosen
    return chosen or "this requirement"


def _reason(requirement: Requirement) -> str:
    if requirement.verification_outcome is VerificationOutcome.CONTRADICTED:
        return "The source conflicts with this candidate, so the intended direction needs confirmation."
    if requirement.status is RequirementStatus.MISSING:
        return "This specification is missing from the request and affects planning or implementation."
    if requirement.verification_outcome is VerificationOutcome.PARTIALLY_SUPPORTED:
        return "The request supports only part of this requirement; its remaining scope is unclear."
    return "The requirement is uncertain or lacks enough evidence to treat it as agreed scope."


def _priority(requirement: Requirement, requirements: list[Requirement]) -> QuestionPriority:
    title = f"{requirement.title} {requirement.description}".casefold()
    if requirement.verification_outcome is VerificationOutcome.CONTRADICTED:
        return QuestionPriority.BLOCKING
    if requirement.status is RequirementStatus.MISSING and requirement.category is RequirementCategory.INTEGRATION:
        return QuestionPriority.BLOCKING
    if requirement.status is RequirementStatus.MISSING and "provider" in title:
        has_confirmed_integration = any(
            item.status is RequirementStatus.CONFIRMED
            and item.verification_outcome is VerificationOutcome.SUPPORTED
            and item.category is RequirementCategory.INTEGRATION
            for item in requirements
        )
        if has_confirmed_integration:
            return QuestionPriority.BLOCKING
    if requirement.category in {RequirementCategory.TIMELINE, RequirementCategory.BUDGET}:
        return QuestionPriority.IMPORTANT
    if requirement.status is RequirementStatus.MISSING:
        return QuestionPriority.IMPORTANT
    return QuestionPriority.MINOR


def _already_answered(source: str, requirement: Requirement) -> bool:
    # A requirement already verified as supported should never be questioned. For an
    # open question, only suppress it when the source explicitly supplies a value.
    if (
        requirement.status is RequirementStatus.CONFIRMED
        and requirement.verification_outcome is VerificationOutcome.SUPPORTED
        and not requirement.needs_human_review
    ):
        return True
    if requirement.status is RequirementStatus.MISSING:
        topic = f"{requirement.title} {requirement.description}".casefold()
        if requirement.category is RequirementCategory.BUDGET or "budget" in topic:
            return bool(re.search(r"(?:[$₹]\s?\d|\b\d[\d,.]*\s?(?:usd|inr|dollars?|rupees?|k|thousand)\b)", source))
        if requirement.category is RequirementCategory.TIMELINE or any(term in topic for term in ("deadline", "target date", "timeline")):
            return bool(re.search(r"\b(?:by\s+\w+|\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?|tomorrow|next week|next month|in \d+ (?:days?|weeks?|months?))\b", source))
        if "provider" in topic and any(term in topic for term in ("payment", "checkout", "billing")):
            return bool(re.search(r"\b(stripe|paypal|square|razorpay|adyen|authorize\.net)\b", source))
        return False
    quote = _normalize(requirement.evidence_quote or "")
    return bool(quote and quote not in source)


def _has_more_specific_category(requirement: Requirement, requirements: list[Requirement]) -> bool:
    text = f"{requirement.title} {requirement.description}".casefold()
    is_generic = requirement.category in {RequirementCategory.FUNCTIONAL, RequirementCategory.UNCLEAR}
    mentions_timeline = any(term in text for term in ("deadline", "timeframe", "ready soon", "ready quickly", "target date"))
    return is_generic and mentions_timeline and any(
        other.id != requirement.id
        and other.category is RequirementCategory.TIMELINE
        and (
            _normalize(other.evidence_quote or "") == _normalize(requirement.evidence_quote or "")
            or not requirement.evidence_quote
        )
        for other in requirements
    )


def _specificity(requirement: Requirement) -> int:
    if requirement.category in {RequirementCategory.TIMELINE, RequirementCategory.BUDGET, RequirementCategory.INTEGRATION}:
        return 3
    if requirement.status is RequirementStatus.MISSING:
        return 2
    return 1


def _mentions_access_or_auth_conflict(text: str) -> bool:
    return any(marker in text for marker in _ACCESS_AUTH_MARKERS)


def _group_key(requirement: Requirement) -> str | None:
    text = f"{requirement.title} {requirement.description} {requirement.verification_explanation}".casefold()
    if requirement.verification_outcome is VerificationOutcome.CONTRADICTED:
        if "role permission conflict" in text:
            match = re.search(r"role permission conflict on '([^']+)'", text, re.I)
            if match:
                return f"conflict:role_permission:{match.group(1)}"
        if _mentions_access_or_auth_conflict(text):
            return "conflict:access_auth"
        if any(marker in text for marker in ("platform", "mobile-only", "desktop-only", "android-only", "ios-only")):
            return "conflict:target_platform"
        if any(marker in text for marker in ("cash", "card", "payment method")):
            return "conflict:payment_method"
        if "offline" in text and ("cloud" in text or "online" in text):
            return "conflict:offline_sync"
        if "paired" in text and "unpaired" in text:
            return "conflict:data_pairing"
        if requirement.category is RequirementCategory.TIMELINE or "deadline" in text:
            return "conflict:timeline"
        if requirement.category is RequirementCategory.BUDGET or "budget" in text:
            return "conflict:budget"
        if requirement.evidence_spans:
            starts = min(span.start for span in requirement.evidence_spans)
            ends = max(span.end for span in requirement.evidence_spans)
            return f"conflict:spans:{starts}-{ends}"
        return f"conflict:{requirement.category}"
    if (
        requirement.verification_outcome is VerificationOutcome.PARTIALLY_SUPPORTED
        and "may be compatible" in text
        and requirement.evidence_spans
    ):
        starts = min(span.start for span in requirement.evidence_spans)
        ends = max(span.end for span in requirement.evidence_spans)
        return f"tension:spans:{starts}-{ends}"
    if requirement.category is RequirementCategory.TIMELINE or any(term in text for term in ("deadline", "target date", "timeframe")):
        return "planning:timeline"
    if requirement.category is RequirementCategory.BUDGET or "budget" in text:
        return "planning:budget"
    if "provider" in text and any(term in text for term in ("payment", "checkout", "billing")):
        return "payment:provider"
    return None


def _normalize(value: str) -> str:
    return " ".join(value.casefold().split())
