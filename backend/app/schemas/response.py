from pydantic import Field

from app.schemas.brief import ProjectBrief
from app.schemas.common import APIModel, Domain
from app.schemas.deliverable import Deliverable
from app.schemas.execution import ExecutionMode, VerificationMode
from app.schemas.question import ClarificationQuestion
from app.schemas.requirement import Requirement


class AnalysisResponse(APIModel):
    success: bool = True
    analysis_id: str
    domain: Domain
    demo_mode: bool
    execution_mode: ExecutionMode = ExecutionMode.DEMO
    mode_warning: str | None = None
    verification_mode: VerificationMode = VerificationMode.DETERMINISTIC
    requirements: list[Requirement] = Field(default_factory=list)
    clarification_questions: list[ClarificationQuestion] = Field(default_factory=list)
    deliverables: list[Deliverable] = Field(default_factory=list)
    project_brief: ProjectBrief
    summary: str | None = None
