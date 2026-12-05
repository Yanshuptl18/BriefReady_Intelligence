from enum import Enum

from pydantic import Field

from app.schemas.common import APIModel


class RequirementStatus(str, Enum):
    CONFIRMED = "confirmed"
    UNCLEAR = "unclear"
    MISSING = "missing"


class VerificationOutcome(str, Enum):
    SUPPORTED = "supported"
    PARTIALLY_SUPPORTED = "partially_supported"
    CONTRADICTED = "contradicted"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class RequirementCategory(str, Enum):
    FUNCTIONAL = "functional"
    NON_FUNCTIONAL = "non_functional"
    INTEGRATION = "integration"
    CONSTRAINT = "constraint"
    PLATFORM = "platform"
    PROJECT_OBJECTIVE = "project_objective"
    USER_ROLE = "user_role"
    UNCLEAR = "unclear"
    TIMELINE = "timeline"
    BUDGET = "budget"
    DELIVERABLE = "deliverable"
    DEPENDENCY_ASSUMPTION = "dependency_assumption"
    MISSING_INFORMATION = "missing_information"


class EvidenceMatchType(str, Enum):
    EXACT = "exact"
    NORMALIZED = "normalized"
    UNMATCHED = "unmatched"
    NONE = "none"


class Requirement(APIModel):
    id: str = Field(description="Stable identifier for this requirement in the response.")
    title: str
    description: str
    category: RequirementCategory | None = None
    status: RequirementStatus
    evidence_quote: str | None = Field(
        default=None,
        description="Exact source phrase when available; null when no quote is available.",
    )
    evidence_match_type: EvidenceMatchType = EvidenceMatchType.NONE
    verification_outcome: VerificationOutcome
    verification_explanation: str | None = None
    confidence: float | None = Field(
        default=None,
        ge=0,
        le=1,
        description="Uncalibrated model estimate; not a measured probability of correctness.",
    )
    needs_human_review: bool = True
