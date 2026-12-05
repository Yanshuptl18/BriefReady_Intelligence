import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError, ResponseValidationError

from app.api.routes.analysis import router as analysis_router
from app.api.routes.health import router as health_router
from app.core.config import settings

logging.basicConfig(level=settings.log_level.upper())
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.application_name,
    version=settings.version,
    debug=settings.debug,
    description="Versioned API contract for BriefReady Intelligence. Analysis is currently demonstration-only.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.frontend_allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)
app.include_router(health_router, prefix=settings.api_prefix)
app.include_router(analysis_router, prefix=settings.api_prefix)
# Preserve the Phase 1 frontend health check while the frontend remains on its demo flow.
app.include_router(health_router, prefix="/api", include_in_schema=False)


@app.get(
    "/",
    tags=["health"],
    summary="Get application status",
    description="Returns a short status message and the configured API version.",
)
def get_root() -> dict[str, str]:
    return {
        "status": "BriefReady Intelligence API is running.",
        "api_version": settings.api_version,
    }


@app.exception_handler(RequestValidationError)
async def handle_request_validation_error(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    # Exclude Pydantic's `input` field so client text is never echoed in an error response.
    errors = [
        {
            "location": list(error.get("loc", ())),
            "message": error.get("msg", "Invalid value."),
            "type": error.get("type", "value_error"),
        }
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={
            "detail": {
                "code": "validation_error",
                "message": "Request validation failed.",
                "errors": errors,
            }
        },
    )


@app.exception_handler(ResponseValidationError)
async def handle_response_validation_error(
    request: Request, exc: ResponseValidationError
) -> JSONResponse:
    logger.error("Invalid response produced for %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={
            "detail": {
                "code": "invalid_service_response",
                "message": "The analysis service returned an invalid response.",
            }
        },
    )


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unexpected API error for %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={
            "detail": {
                "code": "internal_error",
                "message": "An unexpected server error occurred.",
            }
        },
    )
