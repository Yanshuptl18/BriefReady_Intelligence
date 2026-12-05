import pytest
from pydantic import ValidationError

from app.schemas import (
    AnalysisRequest,
    AnalysisResponse,
    Domain,
    ProjectBrief,
    QuestionPriority,
    RequirementStatus,
    VerificationOutcome,
)


def test_analysis_request_preserves_original_text() -> None:
    text = "  Build a mobile app.\n"
    request = AnalysisRequest(original_text=text, domain=Domain.MOBILE_APPLICATIONS)

    assert request.original_text == text
    assert request.domain is Domain.MOBILE_APPLICATIONS


@pytest.mark.parametrize("text", ["", "   ", "\t\n"])
def test_analysis_request_rejects_empty_or_whitespace_text(text: str) -> None:
    with pytest.raises(ValidationError):
        AnalysisRequest(original_text=text, domain=Domain.WEB_DEVELOPMENT)


def test_analysis_request_rejects_text_over_limit() -> None:
    with pytest.raises(ValidationError):
        AnalysisRequest(original_text="x" * 20_001, domain=Domain.WEB_DEVELOPMENT)


def test_analysis_request_rejects_unsupported_domain() -> None:
    with pytest.raises(ValidationError):
        AnalysisRequest.model_validate({"original_text": "Build an app", "domain": "marketing"})


def test_status_and_verification_are_separate_enums() -> None:
    response = AnalysisResponse.model_validate(
        {
            "analysis_id": "demo",
            "domain": "web_development",
            "demo_mode": True,
            "requirements": [
                {
                    "id": "payment-provider",
                    "title": "Payment provider",
                    "description": "No provider was selected.",
                    "status": "missing",
                    "evidence_quote": None,
                    "verification_outcome": "insufficient_evidence",
                }
            ],
            "project_brief": {},
        }
    )

    requirement = response.requirements[0]
    assert requirement.status is RequirementStatus.MISSING
    assert requirement.verification_outcome is VerificationOutcome.INSUFFICIENT_EVIDENCE
    assert ProjectBrief().budget == "To be confirmed."
    assert {priority.value for priority in QuestionPriority} == {"blocking", "important", "minor"}
