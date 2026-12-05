from pydantic import ConfigDict, Field, field_validator

from app.schemas.common import APIModel, Domain


class AnalysisRequest(APIModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "original_text": "I need a website for my clothing business. Customers should be able to browse products.",
                    "domain": "web_development",
                }
            ]
        },
    )

    original_text: str = Field(
        min_length=1,
        max_length=20_000,
        description="Original client wording. Preserved without trimming or rewriting.",
    )
    domain: Domain = Field(description="Project domain selected by the user.")

    @field_validator("original_text")
    @classmethod
    def reject_whitespace_only_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("original_text cannot be empty or whitespace-only")
        return value
