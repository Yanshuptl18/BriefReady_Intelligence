from enum import Enum

from app.schemas.common import APIModel


class QuestionPriority(str, Enum):
    BLOCKING = "blocking"
    IMPORTANT = "important"
    MINOR = "minor"


class ClarificationQuestion(APIModel):
    id: str
    question: str
    priority: QuestionPriority
    related_requirement_id: str | None = None
    reason: str = "This detail remains unresolved in the request."
    expected_clarification: str | None = None
    needs_human_review: bool = True
