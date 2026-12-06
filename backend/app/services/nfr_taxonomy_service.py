"""Context-aware labels for quality requirements in deterministic analysis."""

from __future__ import annotations

import re

from app.schemas.requirement import NonFunctionalAttribute


_ACTOR_PREFIX = re.compile(
    r"^\s*as\s+.+?,\s*i\s+(?:want|need|would like)\s+", re.I
)
_PERFORMANCE_AS_FEATURE = re.compile(
    r"\b(?:compare|comparing|evaluate|evaluating|assess|assessing|measure|measuring|"
    r"report|reporting|display|displaying|view|review|select|identify)\w*\b"
    r"[^.!?\n]{0,55}\b(?:model\s+)?performance\b",
    re.I,
)
_NEGATION = re.compile(
    r"\b(?:not|never|without|don't|do not|must not|should not|shall not|cannot|can't)\b"
    r"[^.!?\n]{0,100}\b(?:response[- ]?time|latency|throughput|uptime|availability|"
    r"fault[- ]toleran\w*|recovery|encryption|encrypt\w*|secure\w*|privacy|access control|"
    r"authentication|authorization|audit logging|protect\w*|reliability|reliable|resilien\w*|"
    r"screen reader|keyboard navigation|accessib\w*|scalab\w*|concurren\w+ users?|"
    r"maintainab\w*|modular\w*|compatib\w*|interoperab\w*|portability|performance|"
    r"efficien\w*|safety|real[- ]time|fast|quick|responsive|intuitive|user[- ]friendly)\b",
    re.I,
)


_MEASURABLE_PERFORMANCE = re.compile(
    r"\b(?:response[- ]?time|latency|throughput|processing time|load time|"
    r"requests? per second|transactions? per second|CPU seconds?|memory limit|"
    r"within\s+(?:\d+(?:\.\d+)?|zero|one|two|three|four|five|six|seven|eight|nine|ten)\s*(?:milliseconds?|ms|seconds?|secs?|minutes?|mins?)|"
    r"under\s+\d+(?:\.\d+)?\s*(?:milliseconds?|ms|seconds?|secs?|minutes?|mins?)|"
    r"every\s+\d+(?:\.\d+)?\s*(?:milliseconds?|ms|seconds?|secs?|minutes?|mins?))\b",
    re.I,
)


_ATTRIBUTE_PATTERNS: tuple[tuple[NonFunctionalAttribute, re.Pattern[str]], ...] = (
    (NonFunctionalAttribute.ACCESSIBILITY, re.compile(
        r"\b(?:screen readers?|keyboard navigation|WCAG|accessible|accessibility|"
        r"color contrast|colour contrast|font size|legible|readable by|without a mouse)\b", re.I)),
    (NonFunctionalAttribute.SECURITY_PRIVACY, re.compile(
        r"\b(?:security|secure(?:ly)?|encrypt\w*|privacy|private|confidential|"
        r"authentication|authorization|authori[sz]ed users?|access control|"
        r"protect\w*\s+(?:against\s+)?(?:unauthorized|unauthorised)\s+access)\b", re.I)),
    (NonFunctionalAttribute.COMPLIANCE_AUDITABILITY, re.compile(
        r"\b(?:comply with|compliant with|compliance|GDPR|HIPAA|PCI DSS|SOX|"
        r"legal requirement|regulatory requirement|audit trail|audit logging)\b", re.I)),
    (NonFunctionalAttribute.AVAILABILITY_UPTIME, re.compile(
        r"\b(?:available|uptime|availability|remain online|always available|99(?:\.\d+)?\s*%\s*(?:uptime|availability))\b", re.I)),
    (NonFunctionalAttribute.RELIABILITY_FAULT_TOLERANCE, re.compile(
        r"\b(?:reliab\w*|resilien\w*|robust|fault[- ]toleran\w*|fault recovery|backup and recovery|"
        r"recover\w*[^.!?\n]{0,40}\bfailure\b|restore\w*.{0,35}(?:failure|online))\b", re.I)),
    (NonFunctionalAttribute.SCALABILITY_CAPACITY, re.compile(
        r"\b(?:scalab\w*|scale up|scale to|concurrent users?|simultaneous users?|"
        r"capacity for \d+|support \d+ users?|handle \d+ users?)\b", re.I)),
    (NonFunctionalAttribute.COMPATIBILITY_INTEROPERABILITY, re.compile(
        r"\b(?:interoperab\w*|compatib\w*|cross[- ]browser|portable|portability|"
        r"adapt\w* to (?:different|multiple|a range of)|flexib\w* across|"
        r"integrat\w* (?:with|into) existing(?:\s+\w+){0,2}\s+"
        r"(?:systems?|apps?|devices?|platforms?|workflows?|formats?)|"
        r"support (?:multiple|different|a range of)\s+"
        r"(?:image|data|text|file)?\s*(?:formats?|devices?|platforms?))\b", re.I)),
    (NonFunctionalAttribute.MAINTAINABILITY_EXTENSIBILITY, re.compile(
        r"\b(?:maintainab\w*|extensib\w*|modular(?:ity)?|testab\w*|easy to maintain|"
        r"easy to update|well[- ]documented code)\b", re.I)),
    (NonFunctionalAttribute.USABILITY_UX, re.compile(
        r"\b(?:user[- ]friendly|easy to use|easy to learn|intuitive|no training|"
        r"without training|untrained.{0,60}(?:without|no) instructions?|professional appearance|look and feel)\b", re.I)),
    (NonFunctionalAttribute.PERFORMANCE_RESPONSE_TIME, re.compile(
        r"\b(?:response[- ]?time|latency|throughput|processing time|load time|"
        r"requests? per second|transactions? per second|CPU seconds?|"
        r"fast|quick|quickly|responsive|efficient|efficiency|real[- ]time|"
        r"accuracy|accurate|precision|recall)\b", re.I)),
)


def _quality_text(text: str) -> str:
    return _ACTOR_PREFIX.sub("", text, count=1).strip()


def classify_nonfunctional_attribute(text: str) -> NonFunctionalAttribute | None:
    """Classify an explicitly stated quality constraint, not an actor or topic mention."""
    value = _quality_text(text)
    if not value or _PERFORMANCE_AS_FEATURE.search(value):
        return None
    if _MEASURABLE_PERFORMANCE.search(value):
        return NonFunctionalAttribute.PERFORMANCE_RESPONSE_TIME

    for attribute, pattern in _ATTRIBUTE_PATTERNS:
        if not pattern.search(value):
            continue
        if attribute in {
            NonFunctionalAttribute.AVAILABILITY_UPTIME,
            NonFunctionalAttribute.RELIABILITY_FAULT_TOLERANCE,
            NonFunctionalAttribute.SCALABILITY_CAPACITY,
            NonFunctionalAttribute.COMPATIBILITY_INTEROPERABILITY,
            NonFunctionalAttribute.MAINTAINABILITY_EXTENSIBILITY,
        } and not _has_product_quality_context(value, attribute):
            continue
        if attribute is NonFunctionalAttribute.PERFORMANCE_RESPONSE_TIME and not _has_performance_context(value):
            continue
        return attribute
    return None


def _has_product_quality_context(text: str, attribute: NonFunctionalAttribute) -> bool:
    if attribute is NonFunctionalAttribute.AVAILABILITY_UPTIME:
        return bool(re.search(r"\b(?:system|service|application|app|website|platform|API|product)\b[^.!?\n]{0,70}\b(?:available|availability|uptime|online)\b", text, re.I))
    if attribute is NonFunctionalAttribute.RELIABILITY_FAULT_TOLERANCE:
        return bool(re.search(r"\b(?:system|service|application|app|website|platform|model|product|data)\b[^.!?\n]{0,80}\b(?:reliab\w*|resilien\w*|fault|recover\w*|restore\w*|backup)\b|\b(?:failure|offline)\b[^.!?\n]{0,60}\b(?:recover\w*|restore\w*|backup)\b", text, re.I))
    if attribute is NonFunctionalAttribute.SCALABILITY_CAPACITY:
        return bool(re.search(r"\b(?:system|service|application|app|website|platform|API|product|server)\b[^.!?\n]{0,85}\b(?:scalab\w*|scale|handle|support|capacity|concurrent|simultaneous)\b", text, re.I))
    if attribute is NonFunctionalAttribute.COMPATIBILITY_INTEROPERABILITY:
        return bool(re.search(r"\b(?:system|service|application|app|website|platform|API|product|model|ML[- ]ACS|digital twin|data|file)\b[^.!?\n]{0,85}\b(?:compatib\w*|interoperab\w*|portable|adapt\w*|flexib\w*|support|integrat\w*)\b|\b(?:compatible|interoperable|portable|adapt\w*|flexib\w*|integrat\w*)\b[^.!?\n]{0,65}\b(?:with|into|across|different|multiple|existing)\b", text, re.I))
    if attribute is NonFunctionalAttribute.MAINTAINABILITY_EXTENSIBILITY:
        return bool(re.search(r"\b(?:system|service|application|app|website|platform|API|product|code|software)\b[^.!?\n]{0,70}\b(?:maintainab\w*|extensib\w*|modular\w*|testab\w*|documented|maintain|update)\b", text, re.I))
    return True


def _has_performance_context(text: str) -> bool:
    if _PERFORMANCE_AS_FEATURE.search(text):
        return False
    return bool(
        _MEASURABLE_PERFORMANCE.search(text)
        or re.search(r"\b(?:system|service|application|app|website|platform|API|product|model|classifier|interface)\b[^.!?\n]{0,75}\b(?:fast|quick|quickly|responsive|efficient|efficiency|accurate|accuracy|precision|recall|real[- ]time)\b", text, re.I)
        or re.search(r"\b(?:fast|quick|responsive|efficient|accurate|reliable|secure|intuitive|accessible)\b[^.!?\n]{0,60}\b(?:system|service|application|app|website|platform|API|product|model|interface)\b", text, re.I)
        or re.search(r"\b(?:system|service|application|app|website|platform|API|product)\b[^.!?\n]{0,45}\b(?:respond|load|run|process)\b[^.!?\n]{0,35}\b(?:fast|quick|quickly|responsive)\b", text, re.I)
        or re.search(r"\b(?:improv\w*|maintain\w*|achiev\w*|ensure\w*|increase\w*|reach\w*)\b[^.!?\n]{0,45}\b(?:accuracy|precision|recall|performance)\b[^.!?\n]{0,55}\b(?:model|system|classifier|prediction)\b", text, re.I)
        or re.search(r"\b(?:model|system|classifier|prediction model)\b[^.!?\n]{0,55}\b(?:accurately|reliably)\s+(?:predict|classify|detect|identify)\b", text, re.I)
    )


def is_negated_quality(text: str) -> bool:
    return bool(_NEGATION.search(_quality_text(text)))
