"""Conservative client questions derived only from unresolved verified requirements."""

import re

from app.schemas.question import ClarificationQuestion, QuestionPriority
from app.schemas.requirement import (
    Requirement,
    RequirementCategory,
    RequirementStatus,
    VerificationOutcome,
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
        if "deadline" in text or category is RequirementCategory.TIMELINE:
            return "Which project completion date should the team plan against?", "The agreed project deadline."
        if "website access" in text or "public" in text or "member" in text:
            return "Should the website be publicly accessible to everyone, or restricted to approved members only?", "The intended access policy."
        if "authentication" in text or "sign in" in text or "login" in text:
            return "Should users have to sign in, or should they be able to use the application without authentication?", "The intended authentication policy."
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
        return f"The request gives conflicting direction about {topic}. Which direction should we follow?", f"The preferred direction for {topic}."
    if category is RequirementCategory.TIMELINE or any(word in text for word in ("deadline", "launch date", "target date", "timeframe")):
        return "What launch date or target timeframe should we plan for?", "A target date or planning timeframe."
    if category is RequirementCategory.BUDGET or "budget" in text:
        return "What budget range should we plan around?", "An approximate project budget range."
    if "provider" in text and any(word in text for word in ("payment", "checkout", "billing")):
        return (
            "Which payment provider would you prefer, or would you like us to recommend suitable options?",
            "A provider choice or permission to recommend options.",
        )
    if requirement.status is RequirementStatus.MISSING:
        return f"What should we use or decide for {topic}?", f"The missing {topic} decision or specification."
    return f"Could you clarify what you expect for {topic}?", f"The intended scope or acceptance criteria for {topic}."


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


def _topic(requirement: Requirement) -> str:
    title = re.sub(r"^(missing information|unclear requirement|requirement):\s*", "", requirement.title, flags=re.I)
    title = sanitize_user_question_text(title)
    title = re.sub(r"\s+", " ", title).strip(" .:;-")
    if title:
        return title[:100]
    return "this requirement"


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


def _group_key(requirement: Requirement) -> str | None:
    text = f"{requirement.title} {requirement.description}".casefold()
    if requirement.verification_outcome is VerificationOutcome.CONTRADICTED:
        for key, markers in {
            "website access": ("website access", "public", "member"),
            "authentication": ("authentication", "sign in", "login"),
            "target platform": ("platform", "mobile-only", "desktop-only"),
            "payment method": ("payment", "cash", "card"),
        }.items():
            if any(marker in text for marker in markers):
                return f"conflict:{key}"
        return f"conflict:{requirement.category}"
    if requirement.category is RequirementCategory.TIMELINE or any(term in text for term in ("deadline", "target date", "timeframe")):
        return "planning:timeline"
    if requirement.category is RequirementCategory.BUDGET or "budget" in text:
        return "planning:budget"
    if "provider" in text and any(term in text for term in ("payment", "checkout", "billing")):
        return "payment:provider"
    return None


def _normalize(value: str) -> str:
    return " ".join(value.casefold().split())
