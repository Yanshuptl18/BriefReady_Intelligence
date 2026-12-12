"""Conservative detection for a small set of high-impact, explicit conflicts."""

import re

from app.schemas.requirement import (
    EvidenceMatchType,
    Requirement,
    RequirementCategory,
    RequirementStatus,
    VerificationOutcome,
)
from app.services.pairwise_conflict_service import detect_role_permission_conflict

_CONTRAST = re.compile(
    r"(?:\s+(?:but|however|whereas|while)\s+|,\s+and\s+|;\s+|"
    r"\s+and\s+(?=(?:only|no\s+login|without\s+(?:login|authentication)|approved\s+members?|members?\s+only|public(?:ly)?|private|restricted\s+to)\b)|"
    r"(?<=[.!?])\s+|\n+)",
    re.I,
)
_AXES = (
    (
        "website access",
        re.compile(r"\b(?:public(?:ly)?(?:\s+(?:to|for|accessible|available|open))?|open to (?:everyone|all(?:\s+(?:visitors?|users?))?)|anyone can (?:access|view)|visitors? without login)\b", re.I),
        re.compile(r"\b(?:private|only approved(?:\s+(?:members?|users?))?|approved (?:members?|users?)\s+only|members?[- ]only|restricted to(?:\s+(?:approved|authorized|registered|members?|users?))?|limited to(?:\s+(?:approved|authorized|registered|members?|users?))?|only (?:approved\s+)?(?:members?|authorized(?:\s+users?)?))\b", re.I),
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
        re.compile(r"\b(?:card only|only card|card payments only|no cash|cash must not be accepted|must not (?:accept|take) cash|do not accept cash|don't accept cash)\b", re.I),
        "The request specifies mutually exclusive payment methods.",
        "Should the project accept cash only, or card payments only?",
        RequirementCategory.INTEGRATION,
    ),
    (
        "budget",
        re.compile(r"\b(?:budget|project cost|project price)\b[^.\n]{0,45}(?:\$|₹|\b(?:USD|INR)\b)\s?\d[\d,.]*", re.I),
        re.compile(r"\b(?:budget|project cost|project price)\b[^.\n]{0,45}(?:\$|₹|\b(?:USD|INR)\b)\s?\d[\d,.]*", re.I),
        "The request gives conflicting project budget values.",
        "Which project budget amount should the team use?",
        RequirementCategory.BUDGET,
    ),
    (
        "target platform",
        re.compile(r"\b(?:android[- ]only|only android)\b", re.I),
        re.compile(r"\b(?:ios[- ]only|only ios)\b", re.I),
        "The request specifies mutually exclusive Android-only and iOS-only platforms.",
        "Should the application target Android only or iOS only?",
        RequirementCategory.PLATFORM,
    ),
)


def detect_contradictions(original_text: str) -> list[Requirement]:
    """Return two traceable, human-review items only for explicit opposing wording."""
    segments = [part.strip(" ,.;\n\t") for part in _CONTRAST.split(original_text) if part.strip(" ,.;\n\t")]
    found: list[Requirement] = []
    for axis, left_pattern, right_pattern, explanation, _question, *category_arg in _AXES:
        category = category_arg[0] if category_arg else RequirementCategory.CONSTRAINT
        pair = None
        for left_index, left in enumerate(segments):
            for right in segments[left_index + 1:]:
                if axis == "budget" and _budget_context(left) != _budget_context(right):
                    continue
                if axis == "budget" and _budget_amount(left) == _budget_amount(right):
                    continue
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
                category=category,
                status=RequirementStatus.UNCLEAR,
                evidence_quote=quote,
                evidence_match_type=EvidenceMatchType.EXACT,
                verification_outcome=VerificationOutcome.CONTRADICTED,
                verification_explanation="This source statement conflicts with the other quoted direction. Neither direction was selected.",
                needs_human_review=True,
            ))
    _add_deadline_conflict(segments, found)
    _add_role_permission_conflicts(segments, found)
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
            left_match = _quotes_overlap(quote, left_quote)
            right_match = _quotes_overlap(quote, right_quote)
            if left_match and right_match:
                remaining.remove(candidate)
            elif left_match or right_match:
                explanation = (
                    pair[0].verification_explanation
                    if pair[0].id.startswith("conflict-role-permission-")
                    else "This source statement conflicts with another direction in the request."
                )
                remaining[remaining.index(candidate)] = candidate.model_copy(update={
                    "category": pair[0].category,
                    "status": RequirementStatus.UNCLEAR,
                    "verification_outcome": VerificationOutcome.CONTRADICTED,
                    "verification_explanation": explanation,
                    "needs_human_review": True,
                })
        for conflict in pair:
            if not any(_quotes_overlap(item.evidence_quote or "", conflict.evidence_quote or "") for item in remaining):
                additions.append(conflict)
    return [*remaining, *additions]


def _add_role_permission_conflicts(segments: list[str], found: list[Requirement]) -> None:
    seen_quotes = {_quote_key(item.evidence_quote or "") for item in found}
    pair_num = 0
    for left_idx, left in enumerate(segments):
        if _quote_key(left) in seen_quotes:
            continue
        for right in segments[left_idx + 1 :]:
            if _quote_key(right) in seen_quotes:
                continue
            conflict = detect_role_permission_conflict(left, right)
            if conflict is None or conflict.category != "role_permission_conflict":
                continue
            pair_num += 1
            seen_quotes.add(_quote_key(left))
            seen_quotes.add(_quote_key(right))
            for idx, quote in enumerate((left, right), 1):
                found.append(Requirement(
                    id=f"conflict-role-permission-{pair_num}-{idx}",
                    title=f"Conflict: Role permissions ({'direction A' if idx == 1 else 'direction B'})",
                    description=conflict.explanation,
                    category=RequirementCategory.CONSTRAINT,
                    status=RequirementStatus.UNCLEAR,
                    evidence_quote=quote,
                    evidence_match_type=EvidenceMatchType.EXACT,
                    verification_outcome=VerificationOutcome.CONTRADICTED,
                    verification_explanation=conflict.explanation,
                    needs_human_review=True,
                ))
            break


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
                dated.append((segment, value.group(0).casefold(), _milestone_key(segment)))
    if len(dated) < 2:
        return
    pair = None
    for first_index, first in enumerate(dated):
        for second in dated[first_index + 1:]:
            if first[1] != second[1] and first[2] == second[2]:
                pair = (first, second)
                break
        if pair:
            break
    if not pair:
        return
    for index, (segment, _date, _milestone) in enumerate(pair, 1):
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


def _milestone_key(segment: str) -> str:
    """Normalize explicit milestone labels; distinct stages are not conflicts."""
    text = segment.casefold()
    for pattern, label in (
        (r"\b(?:first|1st)\s+phase\b|\bphase\s*1\b", "phase-1"),
        (r"\b(?:second|2nd)\s+phase\b|\bphase\s*2\b", "phase-2"),
        (r"\bbeta\b", "beta"),
        (r"\bproduction\b", "production"),
        (r"\bfinal\s+(?:project\s+)?(?:deadline|delivery|completion)\b", "final-project"),
        (r"\bfinal\s+project\b", "final-project"),
    ):
        if re.search(pattern, text):
            return label
    return "project"


def _budget_context(segment: str) -> str:
    match = re.search(r"\b((?:(?:phase\s*\d+|first\s+phase|second\s+phase|project|marketing|development|engineering)\s+)?budget)\b", segment, re.I)
    return re.sub(r"\s+", " ", match.group(1).casefold()) if match else ""


def _budget_amount(segment: str) -> str | None:
    match = re.search(r"(?:\$|₹|\b(?:USD|INR)\b)\s?(\d[\d,.]*)", segment, re.I)
    return re.sub(r"[,.]", "", match.group(1)) if match else None


def _quote_key(value: str) -> str:
    return " ".join(re.sub(r"[^\w]+", " ", value.casefold()).split())


def _quotes_overlap(candidate_quote: str, conflict_quote: str) -> bool:
    cand_key = _quote_key(candidate_quote)
    conf_key = _quote_key(conflict_quote)
    if not cand_key or not conf_key:
        return False
    if conf_key in cand_key:
        return True
    return (len(cand_key) >= 12 and len(cand_key.split()) >= 2) and cand_key in conf_key


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")
