from fastapi import APIRouter

from app.schemas.request import AnalysisRequest
from app.schemas.response import AnalysisResponse
from app.services.analysis_service import analyze_request

router = APIRouter()


@router.post(
    "/analyze",
    response_model=AnalysisResponse,
    summary="Extract project requirement candidates",
    description=(
        "Uses the configured Gemini provider when available and safely falls back to local "
        "deterministic extraction. Execution mode is returned on every response. Demo mode "
        "returns clearly labeled pre-authored data."
    ),
    responses={
        422: {"description": "The request body is invalid."},
        500: {"description": "The service returned an invalid response."},
    },
)
def post_analysis(payload: AnalysisRequest) -> AnalysisResponse:
    return analyze_request(payload)
