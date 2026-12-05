from app.schemas.common import APIModel

TO_BE_CONFIRMED = "To be confirmed."


class ProjectBrief(APIModel):
    project_overview: str = TO_BE_CONFIRMED
    objectives: str = TO_BE_CONFIRMED
    functional_requirements: str = TO_BE_CONFIRMED
    non_functional_requirements: str = TO_BE_CONFIRMED
    user_roles_responsibilities: str = TO_BE_CONFIRMED
    technical_considerations: str = TO_BE_CONFIRMED
    deliverables: str = TO_BE_CONFIRMED
    timeline: str = TO_BE_CONFIRMED
    budget: str = TO_BE_CONFIRMED
    assumptions: str = TO_BE_CONFIRMED
    open_questions: str = TO_BE_CONFIRMED
