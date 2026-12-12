from pydantic import Field

from app.schemas.common import APIModel
from app.schemas.requirement import VerificationOutcome


class EvidenceQuoteMatch(APIModel):
    quote: str | None
    exact_match: bool
    normalized_match: bool
    evidence_start: int | None = Field(default=None, ge=0)
    evidence_end: int | None = Field(default=None, ge=0)
    validation_message: str

    @property
    def found(self) -> bool:
        return self.exact_match or self.normalized_match


class SemanticVerificationDecision(APIModel):
    requirement_id: str
    verification_outcome: VerificationOutcome
    verification_explanation: str = Field(min_length=1, max_length=300)
    supporting_quote: str = Field(max_length=1_000)
    supporting_quotes: list[str] = Field(default_factory=list, max_length=5)
    confidence: float = Field(ge=0, le=1)
    needs_human_review: bool


class SemanticVerificationBatch(APIModel):
    decisions: list[SemanticVerificationDecision] = Field(max_length=20)
