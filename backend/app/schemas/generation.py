"""Provider-only schema for one batched scope-generation request."""

from pydantic import Field

from app.schemas.brief import ProjectBrief
from app.schemas.common import APIModel


class GeneratedQuestion(APIModel):
    related_requirement_id: str
    question: str = Field(min_length=8, max_length=280)


class GeneratedDeliverable(APIModel):
    title: str = Field(min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=500)
    related_requirement_ids: list[str] = Field(min_length=1, max_length=8)
    evidence_quote: str | None = Field(default=None, max_length=1_000)


class GeneratedProjectBrief(ProjectBrief):
    project_overview: str = Field(min_length=1, max_length=3_000)
    objectives: str = Field(min_length=1, max_length=3_000)
    functional_requirements: str = Field(min_length=1, max_length=3_000)
    non_functional_requirements: str = Field(min_length=1, max_length=3_000)
    technical_considerations: str = Field(min_length=1, max_length=3_000)
    deliverables: str = Field(min_length=1, max_length=3_000)
    timeline: str = Field(min_length=1, max_length=500)
    budget: str = Field(min_length=1, max_length=500)
    assumptions: str = Field(min_length=1, max_length=1_000)
    open_questions: str = Field(min_length=1, max_length=3_000)
    project_overview_requirement_ids: list[str] = Field(default_factory=list, max_length=12)
    objectives_requirement_ids: list[str] = Field(default_factory=list, max_length=12)


class ScopeGenerationDraft(APIModel):
    questions: list[GeneratedQuestion] = Field(max_length=12)
    deliverables: list[GeneratedDeliverable] = Field(max_length=24)
    project_brief: GeneratedProjectBrief
