from fastapi import APIRouter

from app.core.config import settings

router = APIRouter()


@router.get("/health", tags=["health"])
def get_health() -> dict[str, str]:
    return {"status": "healthy", "application": settings.application_name}
