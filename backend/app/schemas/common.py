from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict


class APIModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Domain(str, Enum):
    WEB_DEVELOPMENT = "web_development"
    MOBILE_APPLICATIONS = "mobile_applications"
    AI_DATA_SCIENCE = "ai_data_science"


class HealthResponse(APIModel):
    status: Literal["healthy"] = "healthy"
    application: str
    version: str
