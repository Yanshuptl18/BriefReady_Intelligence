from fastapi import APIRouter

from app.schemas.request import AnalysisRequest
from app.schemas.response import AnalysisResponse
from app.services.analysis_service import analyze_request

router = APIRouter()


@router.post(
    "/analyze",
    response_model=AnalysisResponse,
    summary="Create a demonstration project brief",
    description=(
        "Accepts the original client text and selected domain, then returns a clearly "
        "identified, deterministic demonstration response. This phase does not call an LLM "
        "or analyze the submitted text."
    ),
    responses={
        422: {"description": "The request body is invalid."},
        500: {"description": "The demonstration service returned an invalid or failed response."},
    },
)
def post_analysis(payload: AnalysisRequest) -> AnalysisResponse:
    return analyze_request(payload)
