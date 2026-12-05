from typing import Literal

from pydantic import Field, field_validator

from app.schemas.common import APIModel
from app.schemas.requirement import RequirementStatus


class EvidenceFact(APIModel):
    value: str = Field(max_length=500)
    evidence_quote: str = Field(max_length=20_000)


class RequirementCandidate(APIModel):
    title: str = Field(min_length=1, max_length=160)
    details: str = Field(min_length=1, max_length=1_000)
    kind: Literal["functional", "non_functional", "integration", "constraint", "platform", "timeline", "budget"]
    status: RequirementStatus
    evidence_quote: str | None = Field(default=None, max_length=20_000)
    ambiguity_reason: str = Field(max_length=500)


class ExtractionResult(APIModel):
    """Provider output contract, intentionally narrower than the public API response."""

    objective: EvidenceFact
    requirements: list[RequirementCandidate] = Field(max_length=40)
    user_roles: list[EvidenceFact] = Field(max_length=20)
    integrations: list[EvidenceFact] = Field(max_length=20)
    technical_constraints: list[EvidenceFact] = Field(max_length=20)
    platform_requirements: list[EvidenceFact] = Field(max_length=20)
    timeline: list[EvidenceFact] = Field(max_length=10)
    budget: list[EvidenceFact] = Field(max_length=10)
    deliverables: list[EvidenceFact] = Field(max_length=20)
    dependencies_assumptions: list[EvidenceFact] = Field(max_length=20)
    unclear_statements: list[EvidenceFact] = Field(max_length=20)
    missing_information: list[str] = Field(max_length=20)

    @field_validator("missing_information")
    @classmethod
    def bound_missing_information(cls, values: list[str]) -> list[str]:
        if any(not value.strip() or len(value) > 160 for value in values):
            raise ValueError("missing information entries must be concise and non-empty")
        return values
