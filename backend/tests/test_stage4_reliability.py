from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest

from app.api.routes import analysis as analysis_routes
from app.main import app
from app.providers.base import ProviderRateLimited, ProviderTimeout, ProviderUnavailable
from app.schemas.common import Domain
from app.schemas.execution import ExecutionMode, VerificationMode
from app.schemas.request import AnalysisRequest
from app.schemas.requirement import RequirementStatus, VerificationOutcome
from app.services import analysis_service
from app.services.rate_limit_service import AnalysisRateLimiter

client = TestClient(app)


def _fallback_settings(max_input_chars: int = 12_000):
    return SimpleNamespace(
        analysis_mode="fallback",
        llm_enabled=False,
        llm_provider="gemini",
        gemini_api_key="",
        gemini_model="",
        llm_fallback_to_mock=True,
        llm_timeout_seconds=1,
        llm_max_retries=0,
        llm_max_backoff_seconds=1,
        llm_max_input_chars=max_input_chars,
        llm_max_output_tokens=512,
    )


def _ai_settings():
    return SimpleNamespace(
        analysis_mode="ai",
        llm_enabled=True,
        llm_provider="gemini",
        gemini_api_key="test-placeholder-never-used",
        gemini_model="gemini-3.5-flash-lite",
        llm_fallback_to_mock=True,
        llm_timeout_seconds=1,
        llm_max_retries=0,
        llm_max_backoff_seconds=1,
        llm_max_input_chars=12_000,
        llm_max_output_tokens=512,
    )


@pytest.mark.parametrize("payload", [
    {"original_text": "", "domain": "web_development"},
    {"original_text": "   \n\t   ", "domain": "web_development"},
    {"original_text": "x" * 20_001, "domain": "web_development"},
    {"original_text": "Build an app", "domain": "unsupported_domain"},
])
def test_invalid_inputs_return_safe_422_validation_error(payload, tmp_path, monkeypatch):
    monkeypatch.setattr(analysis_routes, "rate_limiter", AnalysisRateLimiter(tmp_path / "rl.sqlite3", 30, 60))
    response = client.post("/api/v1/analyze", json=payload)
    assert response.status_code == 422


def test_vague_only_request_keeps_all_items_unclear_and_asks_clarifications(monkeypatch):
    monkeypatch.setattr(analysis_service, "settings", _fallback_settings())
    response = analysis_service.analyze_request(
        AnalysisRequest(
            original_text="Build something fast, easy, modern, and flexible.",
            domain=Domain.WEB_DEVELOPMENT,
        )
    )
    assert response.execution_mode is ExecutionMode.FALLBACK
    assert all(item.status is not RequirementStatus.CONFIRMED for item in response.requirements)
    assert response.clarification_questions


def test_large_40_clause_request_remains_bounded_and_grounded(monkeypatch):
    monkeypatch.setattr(analysis_service, "settings", _fallback_settings())
    clauses = [f"Customers can view report module {i}." for i in range(1, 46)]
    source = " ".join(clauses)
    response = analysis_service.analyze_request(
        AnalysisRequest(original_text=source, domain=Domain.WEB_DEVELOPMENT)
    )
    assert 20 <= len(response.requirements) <= 40
    assert all(
        (item.evidence_quote is None or item.evidence_quote in source)
        for item in response.requirements
    )


def test_non_actionable_greeting_request_completes_without_hallucination(monkeypatch):
    monkeypatch.setattr(analysis_service, "settings", _fallback_settings())
    response = analysis_service.analyze_request(
        AnalysisRequest(original_text="Hello team, thanks so much for meeting today!", domain=Domain.WEB_DEVELOPMENT)
    )
    assert response.success is True
    assert response.execution_mode is ExecutionMode.FALLBACK
    assert not any(item.status is RequirementStatus.CONFIRMED for item in response.requirements)


@pytest.mark.parametrize("exc_cls,expected_hint", [
    (ProviderUnavailable, "temporarily unavailable"),
    (ProviderTimeout, "timeout"),
    (ProviderRateLimited, "rate limits"),
])
def test_mocked_gemini_failures_degrade_to_fallback_without_leaking_secrets(exc_cls, expected_hint, monkeypatch):
    class FailingGenerator:
        def generate_json(self, **_kwargs):
            raise exc_cls("SECRET_DO_NOT_LEAK_12345")

    monkeypatch.setattr(analysis_service, "settings", _ai_settings())
    monkeypatch.setattr(analysis_service, "GeminiTextGenerator", lambda *_args, **_kwargs: FailingGenerator())

    response = analysis_service.analyze_request(
        AnalysisRequest(original_text="Customers can browse products.", domain=Domain.WEB_DEVELOPMENT)
    )
    assert response.execution_mode is ExecutionMode.FALLBACK
    assert response.verification_mode is VerificationMode.DETERMINISTIC
    assert expected_hint in (response.mode_warning or "").casefold()
    assert "SECRET_DO_NOT_LEAK" not in (response.mode_warning or "")
    assert "SECRET_DO_NOT_LEAK" not in (response.summary or "")


def test_oversized_ai_limit_input_uses_safe_local_fallback(monkeypatch):
    monkeypatch.setattr(analysis_service, "settings", _fallback_settings(max_input_chars=200))
    long_text = "Customers can browse products. " * 20
    response = analysis_service.analyze_request(
        AnalysisRequest(original_text=long_text, domain=Domain.WEB_DEVELOPMENT)
    )
    assert response.execution_mode is ExecutionMode.FALLBACK
    assert response.requirements


@pytest.mark.parametrize("domain", [Domain.WEB_DEVELOPMENT, Domain.MOBILE_APPLICATIONS, Domain.AI_DATA_SCIENCE])
def test_all_three_domains_process_end_to_end_consistently(domain, monkeypatch):
    monkeypatch.setattr(analysis_service, "settings", _fallback_settings())
    response = analysis_service.analyze_request(
        AnalysisRequest(
            original_text="Users can log in and view dashboards. Budget is not finalized yet.",
            domain=domain,
        )
    )
    assert response.domain is domain
    assert response.project_brief.budget == "To be confirmed."
    assert response.clarification_questions
