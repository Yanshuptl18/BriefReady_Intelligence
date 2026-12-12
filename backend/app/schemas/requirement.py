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


class NonFunctionalAttribute(str, Enum):
    PERFORMANCE_RESPONSE_TIME = "performance_response_time"
    SECURITY_PRIVACY = "security_privacy"
    RELIABILITY_FAULT_TOLERANCE = "reliability_fault_tolerance"
    AVAILABILITY_UPTIME = "availability_uptime"
    SCALABILITY_CAPACITY = "scalability_capacity"
    USABILITY_UX = "usability_ux"
    ACCESSIBILITY = "accessibility"
    COMPATIBILITY_INTEROPERABILITY = "compatibility_interoperability"
    MAINTAINABILITY_EXTENSIBILITY = "maintainability_extensibility"
    COMPLIANCE_AUDITABILITY = "compliance_auditability"


class EvidenceMatchType(str, Enum):
    EXACT = "exact"
    NORMALIZED = "normalized"
    UNMATCHED = "unmatched"
    NONE = "none"


class SourceSpan(APIModel):
    start: int = Field(ge=0)
    end: int = Field(ge=0)
    quote: str = Field(min_length=1, max_length=20_000)
    match_type: EvidenceMatchType = EvidenceMatchType.EXACT


class Requirement(APIModel):
    id: str = Field(description="Stable identifier for this requirement in the response.")
    title: str
    description: str
    category: RequirementCategory | None = None
    non_functional_attribute: NonFunctionalAttribute | None = None
    status: RequirementStatus
    evidence_quote: str | None = Field(
        default=None,
        description="Exact source phrase when available; null when no quote is available.",
    )
    evidence_spans: list[SourceSpan] = Field(
        default_factory=list,
        description="Normalized character-offset spans for verified source evidence.",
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
