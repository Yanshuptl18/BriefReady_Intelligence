from pydantic import Field

from app.schemas.common import APIModel
from app.schemas.requirement import RequirementStatus, VerificationOutcome
from app.schemas.question import QuestionPriority


class Deliverable(APIModel):
    id: str
    title: str
    description: str | None = None
    completed: bool = False
    related_requirement_ids: list[str] = Field(default_factory=list)
    priority: QuestionPriority | None = None
    needs_confirmation: bool = False
    needs_human_review: bool = False
    evidence_quote: str | None = None
    source_status: RequirementStatus | None = None
    verification_outcome: VerificationOutcome | None = None
