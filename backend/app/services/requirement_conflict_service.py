"""Pairwise conflict and compatibility reconciliation across extracted requirements."""

from __future__ import annotations

import re

from app.schemas.requirement import Requirement, RequirementCategory, RequirementStatus, VerificationOutcome
from app.services.evidence_matcher import match_evidence_spans, merge_source_spans
from app.services.pairwise_conflict_service import detect_pairwise_conflicts

_PUBLIC_NO_AUTH = re.compile(
    r"\b(?:completely\s+public|public\s+to\s+(?:everyone|anyone|all\s+visitors)|no\s+(?:login|authentication)\s+(?:needed|required)|without\s+(?:logging\s+in|an?\s+account|authentication))\b",
    re.I,
)
_STRICT_AUTH_REQUIRED = re.compile(
    r"\b(?:only\s+(?:approved|registered|authenticated)\s+(?:members|users)\s+can\s+access|every\s+(?:page|action|endpoint|user)\s+requires?\s+(?:login|authentication|2fa|two-factor)|all\s+(?:pages|users|visitors)\s+must\s+(?:log\s+in|authenticate))\b",
    re.I,
)
_EXPLICIT_EXCLUDE_VERB = re.compile(
    r"\b(?:do\s+not|don't|must\s+not|should\s+not|never|not\s+to)\s+"
    r"(?:use|include|support|allow|store|collect|send)\s+"
    r"(?:the\s+|any\s+|a\s+|an\s+)?([a-z0-9][a-z0-9-]{1,25}(?:\s+[a-z0-9][a-z0-9-]{1,20})?)",
    re.I,
)
_OFFLINE_ONLY = re.compile(r"\b(?:offline[- ]only|completely\s+offline|without\s+(?:internet|network|server|cloud))\b", re.I)
_CLOUD_SYNC_ONLY = re.compile(r"\b(?:continuous(?:ly)?\s+cloud\s+sync|live\s+cloud\s+sync|always\s+online|real[- ]time\s+sync\s+to\s+(?:the\s+)?cloud)\b", re.I)


def reconcile_requirement_conflicts(requirements: list[Requirement], original_text: str) -> list[Requirement]:
    """Compare extracted requirements pairwise and flag genuine conflicts or tensions for review."""
    if not requirements:
        return requirements

    updated = [
        item.model_copy(
            update={
                "evidence_spans": item.evidence_spans or match_evidence_spans(original_text, item.evidence_quote),
            }
        )
        for item in requirements
    ]

    # Link pre-existing contradicted requirements from the same conflict pair so multi-span highlighting shows both clauses.
    by_conflict_group: dict[tuple[RequirementCategory | None, str], list[int]] = {}
    for index, item in enumerate(updated):
        if item.verification_outcome is VerificationOutcome.CONTRADICTED:
            by_conflict_group.setdefault((item.category, item.verification_explanation), []).append(index)
    for indices in by_conflict_group.values():
        if len(indices) >= 2:
            combined_spans = merge_source_spans([span for idx in indices for span in updated[idx].evidence_spans])
            for idx in indices:
                updated[idx] = updated[idx].model_copy(update={"evidence_spans": combined_spans})

    eligible = [
        index
        for index, item in enumerate(updated)
        if item.category is not RequirementCategory.MISSING_INFORMATION
        and item.status is not RequirementStatus.MISSING
        and bool(item.evidence_quote)
    ]

    for pos, left_idx in enumerate(eligible):
        for right_idx in eligible[pos + 1 :]:
            left = updated[left_idx]
            right = updated[right_idx]
            if (
                left.verification_outcome is VerificationOutcome.CONTRADICTED
                and right.verification_outcome is VerificationOutcome.CONTRADICTED
            ):
                continue

            left_text = left.evidence_quote or left.description
            right_text = right.evidence_quote or right.description
            if _same_text(left_text, right_text):
                continue

            outcome, explanation = _evaluate_pair(left_text, right_text)
            if outcome is None:
                continue

            combined_spans = merge_source_spans([*left.evidence_spans, *right.evidence_spans])
            updated[left_idx] = left.model_copy(
                update={
                    "status": RequirementStatus.UNCLEAR,
                    "verification_outcome": outcome,
                    "verification_explanation": explanation,
                    "evidence_spans": combined_spans,
                    "needs_human_review": True,
                }
            )
            updated[right_idx] = right.model_copy(
                update={
                    "status": RequirementStatus.UNCLEAR,
                    "verification_outcome": outcome,
                    "verification_explanation": explanation,
                    "evidence_spans": combined_spans,
                    "needs_human_review": True,
                }
            )

    return updated


def _evaluate_pair(left_text: str, right_text: str) -> tuple[VerificationOutcome | None, str]:
    candidates = detect_pairwise_conflicts(left_text, right_text)
    if candidates:
        candidate = candidates[0]
        if "may be compatible" in candidate.explanation.casefold():
            return VerificationOutcome.PARTIALLY_SUPPORTED, candidate.explanation
        return VerificationOutcome.CONTRADICTED, candidate.explanation

    if (
        (_PUBLIC_NO_AUTH.search(left_text) and _STRICT_AUTH_REQUIRED.search(right_text))
        or (_PUBLIC_NO_AUTH.search(right_text) and _STRICT_AUTH_REQUIRED.search(left_text))
    ):
        return (
            VerificationOutcome.CONTRADICTED,
            "Access requirements conflict between unrestricted public access and mandatory member authentication.",
        )

    if (
        (_OFFLINE_ONLY.search(left_text) and _CLOUD_SYNC_ONLY.search(right_text))
        or (_OFFLINE_ONLY.search(right_text) and _CLOUD_SYNC_ONLY.search(left_text))
    ):
        return (
            VerificationOutcome.CONTRADICTED,
            "Operating constraints conflict between offline-only operation and continuous cloud synchronization.",
        )

    exclusion_conflict = _explicit_inclusion_vs_exclusion(left_text, right_text)
    if exclusion_conflict:
        return VerificationOutcome.CONTRADICTED, exclusion_conflict

    return None, ""


def _explicit_inclusion_vs_exclusion(left_text: str, right_text: str) -> str | None:
    for negative, positive in ((left_text, right_text), (right_text, left_text)):
        match = _EXPLICIT_EXCLUDE_VERB.search(negative)
        if not match:
            continue
        if _EXPLICIT_EXCLUDE_VERB.search(positive):
            continue
        raw_target = match.group(1).strip(" .,:;")
        words = [
            word.casefold()
            for word in raw_target.split()
            if word.casefold() not in {"in", "for", "with", "on", "to", "at", "during", "by", "from", "the", "a", "an", "any"}
        ]
        target = words[0] if words else ""
        if len(target) < 3 or target in {"data", "users", "user", "system", "app", "website", "this", "that", "item", "items"}:
            continue
        if re.search(rf"\b{re.escape(target)}\b", positive, re.I):
            return (
                f"One requirement excludes '{target}' while another requests it; "
                "confirm which rule applies before implementation."
            )
    return None


def _same_text(left: str, right: str) -> bool:
    return " ".join(left.split()).casefold() == " ".join(right.split()).casefold()
