from fastapi import APIRouter

from app.core.config import settings
from app.schemas.common import HealthResponse

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    tags=["health"],
    summary="Check backend health",
    description="Returns the configured application name and version when the API is available.",
)
def get_health() -> HealthResponse:
    return HealthResponse(application=settings.application_name, version=settings.version)
