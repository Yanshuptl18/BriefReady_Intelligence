"""Conservative pairwise conflict and tension candidates for evaluation.

This is deliberately separate from contradiction_service.detect_contradictions,
which handles opposing clauses inside one client message. Pairwise candidates
always preserve both statements and require human review; the heuristic score
is not a calibrated probability.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class PairwiseConflictCandidate:
    left_text: str
    right_text: str
    category: str
    explanation: str
    left_evidence: str
    right_evidence: str
    confidence: float
    needs_human_review: bool = True


_EXCLUSIVE_PAIRS: tuple[tuple[str, re.Pattern[str], re.Pattern[str], str], ...] = (
    (
        "paired_data_assumption",
        re.compile(r"\bpaired\s+(?:training\s+)?data\b", re.I),
        re.compile(r"\bunpaired\s+(?:training\s+)?data\b|data\s+without\s+matching\s+pairs", re.I),
        "The stories describe incompatible paired-data and unpaired-data assumptions for the same model workflow.",
    ),
    (
        "exclusive_access",
        re.compile(r"\b(?:public(?:ly)?\s+(?:accessible|available)|anyone\s+can\s+access|open\s+to\s+everyone)\b", re.I),
        re.compile(r"\b(?:members?\s+only|only\s+approved\s+users?|restricted\s+to\s+authorized|private\s+access)\b", re.I),
        "One story allows general access while the other restricts the same resource to an approved group.",
    ),
    (
        "authentication",
        re.compile(r"\b(?:must|required|require)\s+(?:users?\s+to\s+)?(?:log\s*in|sign\s*in|authenticate)\b", re.I),
        re.compile(r"\b(?:no\s+(?:login|sign[- ]?in|authentication)|without\s+(?:login|sign[- ]?in|authentication))\b", re.I),
        "One story requires authentication while the other explicitly removes it.",
    ),
    (
        "exclusive_platform",
        re.compile(r"\b(?:android[- ]only|only\s+android|mobile[- ]only|only\s+mobile)\b", re.I),
        re.compile(r"\b(?:ios[- ]only|only\s+ios|desktop[- ]only|only\s+desktop)\b", re.I),
        "The stories state mutually exclusive platform-only constraints.",
    ),
    (
        "exclusive_payment_method",
        re.compile(r"\b(?:cash[- ]only|only\s+cash|cash\s+is\s+the\s+only\s+payment)\b", re.I),
        re.compile(r"\b(?:card[- ]only|only\s+card|no\s+cash|cash\s+must\s+not\s+be\s+accepted)\b", re.I),
        "The stories specify mutually exclusive payment-method constraints.",
    ),
)

_COLLECT_OR_MONITOR = re.compile(
    r"\b(?:monitor|track|record|collect|capture|surveil)\w*\b[^.!?\n]{0,100}\b(?:student|child|patient|personal|activity|behavior|location|biometric|health|user|data)\b|"
    r"\b(?:student|child|patient|personal|activity|behavior|location|biometric|health|user)\b[^.!?\n]{0,100}\b(?:monitor|track|record|collect|capture|surveil)\w*\b",
    re.I,
)
_PRIVACY_OR_CONTROL = re.compile(
    r"\b(?:privacy|confidential|control\s+over\s+(?:their\s+)?data|protect\w*\s+(?:children'?s?\s+|patient\s+|user\s+)?data)\b",
    re.I,
)
_PRIVACY_SAFEGUARD = re.compile(
    r"\b(?:secure(?:ly)?|encrypt\w*|anonymi[sz]\w*|consent|access controls?|authorized access|privacy notice)\b",
    re.I,
)
_MONEY = re.compile(
    r"\b(?:budget|project cost|project spending)\b[^.!?\n]{0,60}(?:\$|₹|\b(?:USD|INR)\b)\s?(\d[\d,.]*)(?:\s*(k|thousand|million|m))?",
    re.I,
)
_PROJECT_DEADLINE = re.compile(
    r"\bproject\s+(?:deadline|must be (?:finished|completed|delivered))\b[^.!?\n]{0,60}",
    re.I,
)
_DATE_OR_DURATION = re.compile(
    r"\b(?:20\d{2}-\d{1,2}-\d{1,2}|(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+\d{1,2}(?:,?\s+20\d{2})?|\d+\s*(?:days?|weeks?|months?))\b",
    re.I,
)
_TIME_MAX = re.compile(r"\b(?:within|under|at most|no more than)\s+(\d+(?:\.\d+)?)\s*(milliseconds?|ms|seconds?|secs?|minutes?|mins?)\b", re.I)
_TIME_MIN = re.compile(r"\b(?:at least|no less than|over|more than)\s+(\d+(?:\.\d+)?)\s*(milliseconds?|ms|seconds?|secs?|minutes?|mins?)\b", re.I)


def detect_pairwise_conflicts(left_text: str, right_text: str) -> list[PairwiseConflictCandidate]:
    """Return explicit incompatibilities and narrow privacy/data-use tensions.

    Different actors, milestones, or complementary features do not by
    themselves count as conflicts. The privacy rule emits a reviewable tension,
    not a claim that collection and privacy are logically incompatible.
    """
    left = left_text.strip()
    right = right_text.strip()
    if not left or not right:
        return []

    candidates: list[PairwiseConflictCandidate] = []
    for category, first, second, explanation in _EXCLUSIVE_PAIRS:
        left_match = first.search(left) and second.search(right)
        right_match = second.search(left) and first.search(right)
        if left_match or right_match:
            left_evidence = left
            right_evidence = right
            candidates.append(PairwiseConflictCandidate(
                left_text=left,
                right_text=right,
                category=category,
                explanation=explanation,
                left_evidence=left_evidence,
                right_evidence=right_evidence,
                confidence=0.72,
            ))

    left_money = _MONEY.search(left)
    right_money = _MONEY.search(right)
    if left_money and right_money and _money_value(left_money) != _money_value(right_money):
        candidates.append(PairwiseConflictCandidate(
            left_text=left,
            right_text=right,
            category="budget",
            explanation="The statements give different explicit amounts for the project budget or spending limit.",
            left_evidence=left,
            right_evidence=right,
            confidence=0.72,
        ))

    left_deadline = _project_deadline_value(left)
    right_deadline = _project_deadline_value(right)
    if left_deadline and right_deadline and left_deadline != right_deadline:
        candidates.append(PairwiseConflictCandidate(
            left_text=left,
            right_text=right,
            category="project_deadline",
            explanation="The statements give different explicit dates or durations for the project deadline.",
            left_evidence=left,
            right_evidence=right,
            confidence=0.7,
        ))

    left_max = _time_bound(left, _TIME_MAX)
    right_min = _time_bound(right, _TIME_MIN)
    if left_max and right_min and left_max[1] == right_min[1] and right_min[0] > left_max[0]:
        candidates.append(PairwiseConflictCandidate(
            left_text=left,
            right_text=right,
            category="performance_bound",
            explanation="One statement sets a maximum response/processing time below the minimum required by the other.",
            left_evidence=left,
            right_evidence=right,
            confidence=0.7,
        ))
    elif right_max := _time_bound(right, _TIME_MAX):
        left_min = _time_bound(left, _TIME_MIN)
        if left_min and left_min[1] == right_max[1] and left_min[0] > right_max[0]:
            candidates.append(PairwiseConflictCandidate(
                left_text=left,
                right_text=right,
                category="performance_bound",
                explanation="One statement sets a maximum response/processing time below the minimum required by the other.",
                left_evidence=left,
                right_evidence=right,
                confidence=0.7,
            ))

    # Data collection can be compatible with privacy controls. Report only a
    # potential tension when one story explicitly raises privacy and the other
    # explicitly requests monitoring or collection of sensitive-party data.
    if _PRIVACY_OR_CONTROL.search(left) and _COLLECT_OR_MONITOR.search(right) and not _PRIVACY_SAFEGUARD.search(left + " " + right):
        candidates.append(PairwiseConflictCandidate(
            left_text=left,
            right_text=right,
            category="privacy_data_use_tension",
            explanation="The stories combine an explicit privacy concern with monitoring or collection of sensitive-party data. These goals may be compatible with safeguards; clarify consent, scope, retention, and access controls.",
            left_evidence=left,
            right_evidence=right,
            confidence=0.58,
        ))
    elif _PRIVACY_OR_CONTROL.search(right) and _COLLECT_OR_MONITOR.search(left) and not _PRIVACY_SAFEGUARD.search(left + " " + right):
        candidates.append(PairwiseConflictCandidate(
            left_text=left,
            right_text=right,
            category="privacy_data_use_tension",
            explanation="The stories combine an explicit privacy concern with monitoring or collection of sensitive-party data. These goals may be compatible with safeguards; clarify consent, scope, retention, and access controls.",
            left_evidence=left,
            right_evidence=right,
            confidence=0.58,
        ))
    return candidates


def _money_value(match: re.Match[str]) -> float:
    amount = float(match.group(1).replace(",", ""))
    unit = (match.group(2) or "").casefold()
    return amount * (1_000_000 if unit in {"million", "m"} else 1_000 if unit in {"k", "thousand"} else 1)


def _project_deadline_value(text: str) -> str | None:
    milestone = _PROJECT_DEADLINE.search(text)
    if not milestone:
        return None
    value = _DATE_OR_DURATION.search(milestone.group(0))
    return value.group(0).casefold() if value else None


def _time_bound(text: str, pattern: re.Pattern[str]) -> tuple[float, str] | None:
    if not re.search(r"\b(?:response|latency|processing|completion|load)\b", text, re.I):
        return None
    match = pattern.search(text)
    if not match:
        return None
    unit = match.group(2).casefold()
    canonical_unit = "ms" if unit in {"ms", "millisecond", "milliseconds"} else "seconds" if unit in {"s", "sec", "secs", "second", "seconds"} else "minutes"
    scale = 1 if canonical_unit == "ms" else 1_000 if canonical_unit == "seconds" else 60_000
    return float(match.group(1)) * scale, canonical_unit
