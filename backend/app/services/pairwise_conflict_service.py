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

_ROLE_GROUP = (
    r"(?:regular\s+users?|standard\s+users?|end\s+users?|normal\s+users?|registered\s+users?|"
    r"administrators?|admins?|super[- ]?admins?|project\s+owners?|owners?|"
    r"project\s+leads?|team\s+leads?|leads?|authors?|customers?|buyers?|shoppers?|clients?|"
    r"guests?|visitors?|anonymous\s+users?|employees?|staff(?:\s+members?)?|workers?|operators?|"
    r"managers?|supervisors?|moderators?|reviewers?|members?|users?|everyone|anyone)"
)
_ACTION_WORDS = (
    r"(?:export(?:ing|s)?|delet(?:e|ing|es)|remov(?:e|ing|es)|edit(?:ing|s)?|modif(?:y|ying|ies)|"
    r"updat(?:e|ing|es)|view(?:ing|s)?|read(?:ing|s)?|creat(?:e|ing|es)|add(?:ing|s)?|"
    r"approv(?:e|ing|es)|manag(?:e|ing|es)|access(?:ing|es)?|download(?:ing|s)?)"
)
_ACTION_NOUN_WORDS = (
    r"(?:exports?|deletions?|removals?|edits?|modifications?|updates?|views?|"
    r"creations?|approvals?|management|access|downloads?)"
)
_ACTIVE_PERMISSION = re.compile(
    rf"\b(?P<lead_only>(?:only|exclusively)\s+)?(?:(?:a|an|the)\s+)?(?P<role>{_ROLE_GROUP})"
    rf"(?P<mid_only>\s+exclusively)?\s+"
    rf"(?P<modal>"
    rf"cannot|can't|must\s+not|mustn't|should\s+not|shouldn't|shall\s+not|may\s+not|"
    rf"(?:are|is)\s+not\s+(?:allowed|permitted)\s+to|"
    rf"(?:are|is)\s+(?:prohibited|forbidden|prevented)\s+from|"
    rf"(?:must|should|shall|will)\s+be\s+able\s+to|"
    rf"(?:are|is)\s+(?:able|allowed|permitted)\s+to|"
    rf"can|may|must|should|shall|will"
    rf")\s+"
    rf"(?P<action>{_ACTION_WORDS})\s+"
    rf"(?P<object>[^.!?\n]{{1,90}})",
    re.I,
)
_PASSIVE_RESTRICTED_TO = re.compile(
    rf"\b(?P<action>{_ACTION_WORDS})\s+(?P<object>[^.!?\n]{{1,60}}?)\s+"
    rf"(?:is|are)\s+(?:restricted\s+to|limited\s+to|exclusively\s+(?:for|by|to))\s+"
    rf"(?P<role>{_ROLE_GROUP})\b",
    re.I,
)
_PASSIVE_OBJ_ACTION_RESTRICTED_TO = re.compile(
    rf"\b(?P<object>[a-z0-9][a-z0-9\s-]{{1,50}}?)\s+(?P<action>{_ACTION_NOUN_WORDS})\s+"
    rf"(?:is|are)\s+(?:restricted\s+to|limited\s+to|exclusively\s+(?:for|by|to))\s+"
    rf"(?P<role>{_ROLE_GROUP})\b",
    re.I,
)
_OBJECT_STOP_CLAUSE = re.compile(
    r"\b(?:only\s+if|unless|except(?:\s+(?:for|when|if|that))?|provided\s+that|as\s+long\s+as|"
    r"before|after|during|without|while|when|where|whereas|but|however)\b",
    re.I,
)
_CONDITIONAL_PERMISSION = re.compile(
    r"\b(?:only\s+if|unless|except(?:\s+(?:for|when|if|that))?|provided\s+that|"
    r"subject\s+to\s+approval|when\s+approved)\b",
    re.I,
)
_BROAD_SCOPE = re.compile(r"\b(?:all|every|entire|full|company[- ]wide|organization[- ]wide|system[- ]wide|global)\b", re.I)
_SUBSET_SCOPE = re.compile(
    r"\b(?:assigned\s+to\s+(?:them|\w+)|created\s+by\s+them|owned\s+by\s+them|"
    r"their\s+(?:own|assigned)|for\s+their\s+(?:own\s+)?(?:team|department|account|clients?))\b",
    re.I,
)
_RESTRICTED_SCOPE = re.compile(r"\bonly\b", re.I)
_RESOURCE_FILLER = {
    "the", "a", "an", "any", "their", "own", "all", "every", "entire", "full",
    "assigned", "to", "them", "created", "by", "owned", "for", "of", "in", "on",
    "at", "from", "with", "his", "her", "its", "our", "your", "only", "system",
    "existing", "global", "company", "organization",
}


@dataclass(frozen=True)
class _RolePermission:
    role: str
    role_label: str
    modality: str  # "exclusive" | "denied" | "granted"
    action: str
    resource: str
    resource_head: str
    has_broad_scope: bool
    has_subset_scope: bool
    has_restricted_scope: bool
    is_conditional: bool
    raw_text: str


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

    role_conflict = detect_role_permission_conflict(left, right)
    if role_conflict is not None:
        candidates.append(role_conflict)
    return candidates


def detect_role_permission_conflict(left_text: str, right_text: str) -> PairwiseConflictCandidate | None:
    """Detect incompatible or tension-prone role-action permissions across two statements."""
    left_perm = _parse_role_permission(left_text)
    right_perm = _parse_role_permission(right_text)
    if left_perm is None or right_perm is None:
        return None
    if left_perm.action != right_perm.action:
        return None
    if not _same_resource(left_perm, right_perm):
        return None

    # Compare broad vs. restricted/scoped granted permissions instead of blindly discarding granted pairs.
    if left_perm.modality == "granted" and right_perm.modality == "granted":
        broad = (
            left_perm
            if left_perm.has_broad_scope and not left_perm.has_subset_scope and not left_perm.has_restricted_scope
            else right_perm
            if right_perm.has_broad_scope and not right_perm.has_subset_scope and not right_perm.has_restricted_scope
            else None
        )
        narrow = right_perm if broad is left_perm else left_perm if broad is right_perm else None
        if broad is not None and narrow is not None and (
            narrow.has_subset_scope or narrow.has_restricted_scope or narrow.is_conditional
        ):
            return PairwiseConflictCandidate(
                left_text=left_text,
                right_text=right_text,
                category="role_permission_scope",
                explanation=(
                    f"Role permissions for '{left_perm.action} {left_perm.resource}' differ in scope "
                    f"({broad.role_label} has broad access while {narrow.role_label} has scoped or restricted access). "
                    "These rules may be compatible; clarify exact scope boundaries."
                ),
                left_evidence=left_text,
                right_evidence=right_text,
                confidence=0.58,
            )
        if _roles_overlap(left_perm.role, right_perm.role) and (
            left_perm.is_conditional != right_perm.is_conditional
            or left_perm.has_restricted_scope != right_perm.has_restricted_scope
            or left_perm.has_subset_scope != right_perm.has_subset_scope
        ):
            return PairwiseConflictCandidate(
                left_text=left_text,
                right_text=right_text,
                category="role_permission_scope",
                explanation=(
                    f"Role permissions for '{left_perm.action} {left_perm.resource}' specify differing conditions "
                    f"or scope limits ({left_perm.role_label} vs. {right_perm.role_label}). "
                    "These rules may be compatible; clarify the exact boundary."
                ),
                left_evidence=left_text,
                right_evidence=right_text,
                confidence=0.58,
            )
        return None

    exclusive = left_perm if left_perm.modality == "exclusive" else right_perm if right_perm.modality == "exclusive" else None
    other = right_perm if exclusive is left_perm else left_perm if exclusive is right_perm else None

    if exclusive is not None and other is not None:
        if exclusive.role == other.role and other.modality == "granted":
            return None
        if exclusive.role != other.role and other.modality == "denied":
            return None
        if exclusive.role == other.role and other.modality == "denied":
            return PairwiseConflictCandidate(
                left_text=left_text,
                right_text=right_text,
                category="role_permission_conflict",
                explanation=(
                    f"Role permission conflict on '{left_perm.action} {left_perm.resource}': "
                    f"'{exclusive.role_label}' is both exclusively granted and explicitly denied this permission."
                ),
                left_evidence=left_text,
                right_evidence=right_text,
                confidence=0.76,
            )
        # Exclusive roleA vs granted/exclusive roleB (roleA != roleB)
        if other.modality == "granted" and (
            (exclusive.has_broad_scope and other.has_subset_scope)
            or exclusive.is_conditional
            or other.is_conditional
        ):
            return PairwiseConflictCandidate(
                left_text=left_text,
                right_text=right_text,
                category="role_permission_scope",
                explanation=(
                    f"Role permissions for '{left_perm.action} {left_perm.resource}' differ in scope "
                    f"({exclusive.role_label} vs. {other.role_label}). These rules may be compatible; "
                    "clarify scope boundaries and exceptions."
                ),
                left_evidence=left_text,
                right_evidence=right_text,
                confidence=0.58,
            )
        return PairwiseConflictCandidate(
            left_text=left_text,
            right_text=right_text,
            category="role_permission_conflict",
            explanation=(
                f"Role permission conflict on '{left_perm.action} {left_perm.resource}': "
                f"one statement restricts it exclusively to {exclusive.role_label} while the other allows {other.role_label}."
            ),
            left_evidence=left_text,
            right_evidence=right_text,
            confidence=0.75,
        )

    # Denied vs Granted (or Denied vs Denied is harmless)
    denied = left_perm if left_perm.modality == "denied" else right_perm if right_perm.modality == "denied" else None
    granted = right_perm if denied is left_perm else left_perm if denied is right_perm else None
    if denied is not None and granted is not None and granted.modality == "granted":
        if not _roles_overlap(denied.role, granted.role):
            return None
        if (
            denied.is_conditional
            or granted.is_conditional
            or (denied.has_broad_scope and granted.has_subset_scope)
            or (
                denied.role == "any_user"
                and granted.role != "any_user"
                and (granted.has_subset_scope or granted.has_restricted_scope)
            )
        ):
            return PairwiseConflictCandidate(
                left_text=left_text,
                right_text=right_text,
                category="role_permission_scope",
                explanation=(
                    f"Role permissions for '{left_perm.action} {left_perm.resource}' involve conditional or "
                    f"scoped exceptions ({denied.role_label} vs. {granted.role_label}). "
                    "These rules may be compatible; clarify whether the exception applies and confirm the exact rule."
                ),
                left_evidence=left_text,
                right_evidence=right_text,
                confidence=0.58,
            )
        return PairwiseConflictCandidate(
            left_text=left_text,
            right_text=right_text,
            category="role_permission_conflict",
            explanation=(
                f"Role permission conflict on '{left_perm.action} {left_perm.resource}': "
                f"'{denied.role_label}' is both denied and granted this action."
            ),
            left_evidence=left_text,
            right_evidence=right_text,
            confidence=0.78,
        )
    return None


def _parse_role_permission(text: str) -> _RolePermission | None:
    cleaned = " ".join(text.split())
    if not cleaned:
        return None
    is_conditional = bool(_CONDITIONAL_PERMISSION.search(cleaned))

    match = _ACTIVE_PERMISSION.search(cleaned)
    if match:
        role_raw = match.group("role")
        modal_raw = " ".join(match.group("modal").casefold().split())
        if modal_raw in {"must", "should", "shall", "will"} and not (match.group("lead_only") or match.group("mid_only")):
            # Plain requirement obligations like "Users must reset passwords" without "be able to"/"only"
            # are treated as granted only if affirmative; allow granted modal check consistently.
            modality = "granted"
        elif re.search(r"\bnot\b|cannot|can't|mustn't|shouldn't|prohibited|forbidden|prevented", modal_raw):
            modality = "denied"
        elif match.group("lead_only") or match.group("mid_only"):
            modality = "exclusive"
        else:
            modality = "granted"
        obj_phrase = _OBJECT_STOP_CLAUSE.split(match.group("object"), maxsplit=1)[0].strip(" ,.;:!?")
        action = _canonical_action(match.group("action"))
        resource, resource_head = _normalize_resource(obj_phrase)
        if not resource:
            return None
        return _RolePermission(
            role=_canonical_role(role_raw),
            role_label=role_raw.strip().casefold(),
            modality=modality,
            action=action,
            resource=resource,
            resource_head=resource_head,
            has_broad_scope=bool(_BROAD_SCOPE.search(obj_phrase)),
            has_subset_scope=bool(_SUBSET_SCOPE.search(obj_phrase)),
            has_restricted_scope=bool(_RESTRICTED_SCOPE.search(obj_phrase)),
            is_conditional=is_conditional,
            raw_text=text,
        )

    passive = _PASSIVE_RESTRICTED_TO.search(cleaned) or _PASSIVE_OBJ_ACTION_RESTRICTED_TO.search(cleaned)
    if passive:
        obj_phrase = passive.group("object").strip(" ,.;:!?")
        resource, resource_head = _normalize_resource(obj_phrase)
        if not resource:
            return None
        role_raw = passive.group("role")
        return _RolePermission(
            role=_canonical_role(role_raw),
            role_label=role_raw.strip().casefold(),
            modality="exclusive",
            action=_canonical_action(passive.group("action")),
            resource=resource,
            resource_head=resource_head,
            has_broad_scope=bool(_BROAD_SCOPE.search(obj_phrase)),
            has_subset_scope=bool(_SUBSET_SCOPE.search(obj_phrase)),
            has_restricted_scope=bool(_RESTRICTED_SCOPE.search(obj_phrase)),
            is_conditional=is_conditional,
            raw_text=text,
        )
    return None


def _canonical_role(raw: str) -> str:
    norm = " ".join(raw.casefold().split())
    if re.search(r"\b(?:super[- ]?)?admins?\b|\badministrators?\b", norm):
        return "administrator"
    if re.search(r"\b(?:project\s+)?owners?\b", norm):
        return "owner"
    if re.search(r"\b(?:(?:project|team)\s+)?leads?\b", norm):
        return "lead"
    if re.search(r"\bauthors?\b", norm):
        return "author"
    if re.search(r"\b(?:regular|standard|end|normal|registered)\s+users?\b|\bmembers?\b", norm):
        return "regular_user"
    if re.search(r"\b(?:customers?|buyers?|shoppers?|clients?)\b", norm):
        return "customer"
    if re.search(r"\b(?:guests?|visitors?|anonymous\s+users?)\b", norm):
        return "guest"
    if re.search(r"\b(?:employees?|staff(?:\s+members?)?|workers?|operators?)\b", norm):
        return "employee"
    if re.search(r"\b(?:managers?|supervisors?)\b", norm):
        return "manager"
    if re.search(r"\b(?:moderators?|reviewers?)\b", norm):
        return "moderator"
    return "any_user"


def _roles_overlap(left_role: str, right_role: str) -> bool:
    return left_role == right_role or "any_user" in {left_role, right_role}


def _canonical_action(raw: str) -> str:
    word = raw.casefold().strip()
    for canonical, prefixes in (
        ("export", ("export",)),
        ("download", ("download",)),
        ("delete", ("delet", "remov")),
        ("edit", ("edit", "modif", "updat")),
        ("view", ("view", "read")),
        ("create", ("creat", "add")),
        ("approve", ("approv",)),
        ("manage", ("manag",)),
        ("access", ("access",)),
    ):
        if any(word.startswith(prefix) for prefix in prefixes):
            return canonical
    return word


def _singularize(word: str) -> str:
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("ches", "shes", "xes", "sses", "zes")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def _normalize_resource(phrase: str) -> tuple[str, str]:
    tokens = [
        _singularize(tok)
        for tok in re.findall(r"[a-z0-9]+", phrase.casefold())
        if tok not in _RESOURCE_FILLER
    ]
    if not tokens:
        return "", ""
    head = tokens[-1]
    if len(head) < 3 or head in {"it", "them", "this", "that", "one"}:
        return "", ""
    return " ".join(tokens[-2:]), head


def _same_resource(left: _RolePermission, right: _RolePermission) -> bool:
    if left.resource == right.resource:
        return True
    if left.resource_head != right.resource_head:
        return False
    # Allow unqualified resource ("report") to match qualified specialization ("financial report"),
    # but keep differently qualified types ("financial report" vs "marketing report") separate.
    return len(left.resource.split()) == 1 or len(right.resource.split()) == 1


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
