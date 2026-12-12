from hashlib import sha256
from ipaddress import ip_address

from fastapi import APIRouter, Depends, HTTPException, Request

from app.schemas.request import AnalysisRequest
from app.schemas.response import AnalysisResponse
from app.services.analysis_service import analyze_request
from app.core.config import settings
from app.services.rate_limit_service import AnalysisRateLimiter

router = APIRouter()
rate_limiter = AnalysisRateLimiter(
    settings.analysis_rate_limit_db,
    settings.analysis_rate_limit_requests,
    settings.analysis_rate_limit_window_seconds,
)


def enforce_analysis_rate_limit(request: Request) -> None:
    host = _client_address(request)
    client_key = sha256(host.encode("utf-8", errors="replace")).hexdigest()
    accepted, retry_after = rate_limiter.consume(client_key)
    if not accepted:
        raise HTTPException(
            status_code=429,
            detail={"code": "rate_limited", "message": "Too many analysis requests. Please retry shortly."},
            headers={"Retry-After": str(retry_after)},
        )


def _client_address(request: Request) -> str:
    # Render sits behind Cloudflare and its load balancer. Prefer the edge-set
    # client header, then the rightmost XFF hop Render appends; never trust the
    # caller-controlled leftmost XFF entry. Validate before using either value.
    candidates = [request.headers.get("cf-connecting-ip", "")]
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        candidates.append(forwarded.split(",")[-1].strip())
    candidates.append(request.client.host if request.client else "")
    for candidate in candidates:
        try:
            return ip_address(candidate.strip()).compressed
        except ValueError:
            continue
    return "unknown"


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
        429: {"description": "Analysis request limit exceeded."},
        500: {"description": "The service returned an invalid response."},
        503: {"description": "Analysis could not be completed; retry safely without demo substitution."},
    },
    dependencies=[Depends(enforce_analysis_rate_limit)],
)
def post_analysis(payload: AnalysisRequest) -> AnalysisResponse:
    return analyze_request(payload)
