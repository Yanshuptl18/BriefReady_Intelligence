"""Regression tests for Step 1 extraction bounds, timeline matching, and fallback recovery."""

from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.providers.base import ProviderUnavailable
from app.schemas.common import Domain
from app.schemas.execution import ExecutionMode
from app.schemas.request import AnalysisRequest
from app.services import analysis_service
from app.services.extraction_service import local_fallback_extract

client = TestClient(app)


def _offline_settings(**overrides):
    values = {
        "analysis_mode": "auto",
        "llm_enabled": True,
        "llm_provider": "gemini",
        "gemini_api_key": "fake-key-for-test",
        "gemini_model": "gemini-3.5-flash-lite",
        "llm_fallback_to_mock": True,
        "llm_timeout_seconds": 1,
        "llm_max_retries": 0,
        "llm_max_backoff_seconds": 1,
        "llm_max_input_chars": 12_000,
        "llm_max_output_tokens": 1_536,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def test_more_than_10_timeline_sentences_respects_schema_limit_without_crash():
    sentences = [
        f"Phase {i} deliverable onboarding workflow module {i} must complete by {10 + i} January 2027."
        for i in range(1, 16)
    ]
    request = AnalysisRequest(original_text=" ".join(sentences), domain=Domain.WEB_DEVELOPMENT)
    extracted = local_fallback_extract(request)

    assert len(extracted.timeline) == 10
    response = analysis_service.analyze_request(request)
    assert response.demo_mode is False
    assert response.execution_mode is ExecutionMode.FALLBACK


def test_more_than_10_budget_sentences_respects_schema_limit_without_crash():
    sentences = [
        f"Module {i} hosting and infrastructure budget allowance is capped at USD {1000 + i * 100}."
        for i in range(1, 16)
    ]
    request = AnalysisRequest(original_text=" ".join(sentences), domain=Domain.WEB_DEVELOPMENT)
    extracted = local_fallback_extract(request)

    assert len(extracted.budget) == 10
    response = analysis_service.analyze_request(request)
    assert response.demo_mode is False
    assert response.execution_mode is ExecutionMode.FALLBACK


def test_more_than_20_unclear_statements_respects_schema_limit_without_crash():
    sentences = [
        f"Feature component {i} should look modern and remain fast across portal views."
        for i in range(1, 28)
    ]
    request = AnalysisRequest(original_text=" ".join(sentences), domain=Domain.WEB_DEVELOPMENT)
    extracted = local_fallback_extract(request)

    assert len(extracted.unclear_statements) == 20
    response = analysis_service.analyze_request(request)
    assert response.demo_mode is False
    assert response.execution_mode is ExecutionMode.FALLBACK


def test_ordinary_by_phrases_are_not_classified_as_timelines():
    text = (
        "The portal reports are reviewed by users before export. "
        "The billing dashboard is used by customers daily. "
        "Orders can be filtered by category."
    )
    extracted = local_fallback_extract(AnalysisRequest(original_text=text, domain=Domain.WEB_DEVELOPMENT))

    assert extracted.timeline == []
    assert all(item.kind != "timeline" for item in extracted.requirements)
    assert "Target deadline" in extracted.missing_information


@pytest.mark.parametrize(
    "sentence",
    [
        "The client portal must launch by 15 January.",
        "We need the full platform live by 2027.",
        "The beta release should start next week.",
        "Customer onboarding tools must be delivered next month.",
        "All reporting widgets must be completed by end of March.",
        "The integration rollout must finish within 30 days.",
    ],
)
def test_genuine_date_and_deadline_expressions_are_detected(sentence):
    extracted = local_fallback_extract(AnalysisRequest(original_text=sentence, domain=Domain.WEB_DEVELOPMENT))

    assert len(extracted.timeline) == 1
    assert any(item.kind == "timeline" for item in extracted.requirements)


def test_realistic_12447_char_web_specification_uses_fallback_not_demo(monkeypatch):
    monkeypatch.setattr(analysis_service, "settings", _offline_settings())
    monkeypatch.setattr(
        analysis_service,
        "GeminiTextGenerator",
        lambda **_kwargs: (_ for _ in ()).throw(AssertionError("Gemini must not be called above max_input_chars")),
    )
    base_clauses = [
        "I need a responsive enterprise storefront web application with customer accounts, product search, shopping cart, and online payment integration.",
        "Customers can track orders placed by users and inspect invoices used by customers.",
        "Reports downloaded by admins can be reviewed by staff members.",
        "All users must log in before viewing the analytics dashboard.",
        "The analytics dashboard must be publicly accessible without authentication.",
        "Users can download financial reports only if an administrator approves their request.",
        "Guest users must not access financial information.",
        "The storefront design should feel modern and pages must load fast.",
        "Phase 1 catalog migration finishes by 15 January and billing launch finishes by 2027.",
        "Budget range is not finalized yet and pricing for extra gateways remains undecided.",
    ]
    modules = [
        "Warehouse teams need inventory alert subscriptions sorted by category and processed by operators for restock approvals.",
        "Finance auditors need CSV tax summaries reviewed by managers with modern filters and quick audit trails.",
        "Support agents need ticket escalation workflows triggered by buyers for refund verification by specialists.",
        "Vendors need payout statements filtered by region with fast summary previews and clear export logs.",
        "Marketing managers need promotional coupon scheduling constrained by dates and checked by reviewers.",
    ]
    parts = list(base_clauses)
    idx = 0
    while len(" ".join(parts)) < 12_447:
        parts.append(f"Module {idx + 1}: {modules[idx % len(modules)]}")
        idx += 1
    text = " ".join(parts)[:12_447]
    assert len(text) == 12_447

    response = analysis_service.analyze_request(AnalysisRequest(original_text=text, domain=Domain.WEB_DEVELOPMENT))

    assert response.demo_mode is False
    assert response.execution_mode is ExecutionMode.FALLBACK
    assert "Pre-authored demonstration" not in (response.summary or "")
    assert not any(req.title == "Clothing business website" for req in response.requirements)
    assert any(req.verification_outcome.value == "contradicted" for req in response.requirements)


def test_realistic_12214_char_ai_data_science_specification_succeeds(monkeypatch):
    monkeypatch.setattr(analysis_service, "settings", _offline_settings())
    core = [
        "We want an AI-powered recommendation system using historical user activity.",
        "Users can download analytics reports only if an administrator approves their request.",
        "Guest users must not access financial information.",
        "Payments must be processed unless the transaction is marked as fraudulent.",
        "The system must not send notifications outside working hours.",
        "All users must log in before viewing the analytics dashboard.",
        "The analytics dashboard must be publicly accessible without authentication.",
    ]
    filler = [
        "Ingestion pipelines process clickstream records across storefront sessions for personalized ranking telemetry.",
        "Event collectors aggregate category views, product detail dwells, and wishlist additions into structured interaction profiles.",
        "Similarity pipelines compute collaborative filtering neighborhoods across verified purchase histories without sharing raw logs.",
        "Feedback listeners capture impression events, dismissed suggestions, and conversion telemetry inside audit tables.",
        "Feature validation jobs verify missing attributes and duplicate identifiers prior to batch scoring.",
    ]
    parts = list(core)
    idx = 0
    while len(" ".join(parts)) < 12_214:
        parts.append(f"Pipeline step {idx + 1}: {filler[idx % len(filler)]}")
        idx += 1
    text = " ".join(parts)[:12_214]
    assert len(text) == 12_214

    response = analysis_service.analyze_request(AnalysisRequest(original_text=text, domain=Domain.AI_DATA_SCIENCE))

    assert response.demo_mode is False
    assert response.execution_mode is ExecutionMode.FALLBACK
    assert any("Prediction target" in req.title for req in response.requirements)
    assert any(req.verification_outcome.value == "contradicted" for req in response.requirements)


def test_25_to_40_requirement_specification_succeeds_within_bounds():
    clauses = [
        f"System capability {i} must allow staff to manage dataset workflow {i} and export audit log {i}."
        for i in range(1, 33)
    ]
    text = " ".join(clauses)
    response = analysis_service.analyze_request(AnalysisRequest(original_text=text, domain=Domain.WEB_DEVELOPMENT))

    assert response.demo_mode is False
    assert response.execution_mode is ExecutionMode.FALLBACK
    assert 25 <= len(response.requirements) <= 40


def test_fallback_errors_never_return_demo_content(monkeypatch):
    monkeypatch.setattr(analysis_service, "settings", _offline_settings(gemini_api_key=""))
    monkeypatch.setattr(
        analysis_service,
        "local_fallback_extract",
        lambda _req: (_ for _ in ()).throw(RuntimeError("simulated local crash")),
    )

    api_resp = client.post(
        "/api/v1/analyze",
        json={"original_text": "Build an enterprise telemetry portal.", "domain": "web_development"},
    )
    assert api_resp.status_code == 503
    assert api_resp.json()["detail"]["code"] == "analysis_unavailable"
    assert "clothing" not in api_resp.text.lower()

    # Also verify AI failure when fallback is disabled raises 503 instead of returning demo content.
    monkeypatch.setattr(analysis_service, "settings", _offline_settings(llm_fallback_to_mock=False))

    class FailedAI:
        def generate_json(self, **_kwargs):
            raise ProviderUnavailable("provider down")

    monkeypatch.setattr(analysis_service, "GeminiTextGenerator", lambda **_kwargs: FailedAI())
    with pytest.raises(HTTPException) as exc:
        analysis_service.analyze_request(
            AnalysisRequest(original_text="Build an enterprise telemetry portal.", domain=Domain.WEB_DEVELOPMENT)
        )
    assert exc.value.status_code == 503


def test_downstream_scope_error_preserves_extracted_requirements_without_demo(monkeypatch):
    monkeypatch.setattr(analysis_service, "settings", _offline_settings(gemini_api_key=""))
    monkeypatch.setattr(
        analysis_service,
        "generate_scope_outputs",
        lambda **_kwargs: (_ for _ in ()).throw(RuntimeError("scope failure")),
    )
    response = analysis_service.analyze_request(
        AnalysisRequest(
            original_text="Build a clinic portal where patients book appointments and admins manage doctors.",
            domain=Domain.WEB_DEVELOPMENT,
        )
    )

    assert response.demo_mode is False
    assert response.execution_mode is ExecutionMode.FALLBACK
    assert any("book appointments" in (r.description or "").lower() for r in response.requirements)
    assert not any(r.title == "Clothing business website" for r in response.requirements)
    assert "without demo substitution" in (response.mode_warning or "").lower()


def test_existing_short_input_extraction_remains_accurate():
    request = AnalysisRequest(
        original_text=(
            "I need a modern website for my bakery. Customers must browse menus and place orders. "
            "It should launch within two months and support online payments, but my budget is not finalized yet."
        ),
        domain=Domain.WEB_DEVELOPMENT,
    )
    response = analysis_service.analyze_request(request)

    assert response.demo_mode is False
    assert response.execution_mode is ExecutionMode.FALLBACK
    assert any("Payment provider" in r.title and r.status.value == "missing" for r in response.requirements)
    assert any("Budget range" in r.title and r.status.value == "missing" for r in response.requirements)
    assert any("modern" in (r.evidence_quote or "").lower() and r.status.value == "unclear" for r in response.requirements)
    assert any("two months" in (r.evidence_quote or "").lower() for r in response.requirements)
