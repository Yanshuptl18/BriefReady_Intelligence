"""Conservative detection for a small set of high-impact, explicit conflicts."""

import re

from app.schemas.requirement import (
    EvidenceMatchType,
    Requirement,
    RequirementCategory,
    RequirementStatus,
    VerificationOutcome,
)

_CONTRAST = re.compile(r"(?:\s+(?:but|however|whereas|while)\s+|(?<=[.!?])\s+|\n+)", re.I)
_AXES = (
    (
        "website access",
        re.compile(r"\b(?:public|open to everyone|anyone can access)\b", re.I),
        re.compile(r"\b(?:private|only approved|members? only|restricted to|only members|only authorized)\b", re.I),
        "The request says the website should be public and also restricted to approved members.",
        "Should the website be publicly accessible to everyone, or restricted to approved members only?",
    ),
    (
        "authentication",
        re.compile(r"\b(?:login|log in|sign in|authentication|required|must authenticate)\b", re.I),
        re.compile(r"\b(?:no login|without authentication|no authentication|must not sign in|without signing in)\b", re.I),
        "The request gives conflicting authentication requirements.",
        "Should users have to sign in, or should they be able to use the application without authentication?",
    ),
    (
        "target platform",
        re.compile(r"\b(?:mobile[- ]only|only on mobile|mobile devices only)\b", re.I),
        re.compile(r"\b(?:desktop[- ]only|only on desktop|desktop devices only)\b", re.I),
        "The request gives mutually exclusive mobile-only and desktop-only requirements.",
        "Should the application support mobile devices only, or desktop devices only?",
    ),
    (
        "payment method",
        re.compile(r"\b(?:cash only|only cash|cash payments only|cash is the only payment method)\b", re.I),
        re.compile(r"\b(?:card only|only card|card payments only|no cash|cash must not be accepted)\b", re.I),
        "The request specifies mutually exclusive payment methods.",
        "Should the project accept cash only, or card payments only?",
    ),
)


def detect_contradictions(original_text: str) -> list[Requirement]:
    """Return two traceable, human-review items only for explicit opposing wording."""
    segments = [part.strip(" ,.;\n\t") for part in _CONTRAST.split(original_text) if part.strip(" ,.;\n\t")]
    found: list[Requirement] = []
    for axis, left_pattern, right_pattern, explanation, _question in _AXES:
        pair = None
        for left_index, left in enumerate(segments):
            for right in segments[left_index + 1:]:
                if left_pattern.search(left) and right_pattern.search(right):
                    pair = (left, right)
                    break
                if right_pattern.search(left) and left_pattern.search(right):
                    pair = (left, right)
                    break
            if pair:
                break
        if not pair:
            continue
        for index, quote in enumerate(pair, 1):
            found.append(Requirement(
                id=f"conflict-{_slug(axis)}-{index}",
                title=f"Conflict: {axis.title()} ({'direction A' if index == 1 else 'direction B'})",
                description=explanation,
                category=RequirementCategory.CONSTRAINT,
                status=RequirementStatus.UNCLEAR,
                evidence_quote=quote,
                evidence_match_type=EvidenceMatchType.EXACT,
                verification_outcome=VerificationOutcome.CONTRADICTED,
                verification_explanation="This source statement conflicts with the other quoted direction. Neither direction was selected.",
                needs_human_review=True,
            ))
    _add_deadline_conflict(segments, found)
    return found


def reconcile_conflicts(requirements: list[Requirement], conflicts: list[Requirement]) -> list[Requirement]:
    """Mark existing conflicting candidates and add only missing side-specific rows."""
    conflict_pairs: dict[str, list[Requirement]] = {}
    for item in conflicts:
        pair_key = item.id.rsplit("-", 1)[0]
        conflict_pairs.setdefault(pair_key, []).append(item)

    remaining = list(requirements)
    additions: list[Requirement] = []
    for pair in conflict_pairs.values():
        if len(pair) != 2:
            additions.extend(pair)
            continue
        left_quote, right_quote = (item.evidence_quote or "" for item in pair)
        for candidate in list(remaining):
            quote = candidate.evidence_quote or ""
            left_match = left_quote in quote or (len(quote) >= 20 and quote in left_quote)
            right_match = right_quote in quote or (len(quote) >= 20 and quote in right_quote)
            if left_match and right_match:
                remaining.remove(candidate)
            elif left_match or right_match:
                remaining[remaining.index(candidate)] = candidate.model_copy(update={
                    "status": RequirementStatus.UNCLEAR,
                    "verification_outcome": VerificationOutcome.CONTRADICTED,
                    "verification_explanation": "This source statement conflicts with another direction in the request.",
                    "needs_human_review": True,
                })
        for conflict in pair:
            if not any(item.evidence_quote == conflict.evidence_quote for item in remaining):
                additions.append(conflict)
    return [*remaining, *additions]


def _add_deadline_conflict(segments: list[str], found: list[Requirement]) -> None:
    date_pattern = re.compile(
        r"\b(?:20\d{2}-\d{1,2}-\d{1,2}|(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
        r"jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+\d{1,2}(?:,?\s+20\d{2})?)\b",
        re.I,
    )
    dated = []
    for segment in segments:
        if re.search(r"\b(deadline|finish\w*|complet\w*|deliver\w*|launch\w*)\b", segment, re.I):
            value = date_pattern.search(segment)
            if value:
                dated.append((segment, value.group(0).casefold()))
    if len(dated) < 2 or not any(value != dated[0][1] for _segment, value in dated[1:]):
        return
    first = next(item for item in dated[1:] if item[1] != dated[0][1])
    for index, segment in enumerate((dated[0][0], first[0]), 1):
        found.append(Requirement(
            id=f"conflict-project-deadline-{index}",
            title=f"Conflict: Project deadline (direction {index})",
            description="The request gives different target dates for the same project deadline.",
            category=RequirementCategory.TIMELINE,
            status=RequirementStatus.UNCLEAR,
            evidence_quote=segment,
            evidence_match_type=EvidenceMatchType.EXACT,
            verification_outcome=VerificationOutcome.CONTRADICTED,
            verification_explanation="This deadline conflicts with the other quoted target date. Neither date was selected.",
            needs_human_review=True,
        ))


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")
