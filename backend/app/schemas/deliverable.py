from app.schemas.common import APIModel


class Deliverable(APIModel):
    id: str
    title: str
    description: str | None = None
    completed: bool = False
