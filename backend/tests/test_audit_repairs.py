from types import SimpleNamespace

import pytest
from concurrent.futures import ThreadPoolExecutor
from fastapi import HTTPException, Request

from app.schemas.common import Domain
from app.schemas.execution import ExecutionMode
from app.schemas.extraction import EvidenceFact
from app.schemas.question import QuestionPriority
from app.schemas.request import AnalysisRequest
from app.schemas.requirement import RequirementCategory, RequirementStatus, VerificationOutcome
from app.services import analysis_service
from app.services.contradiction_service import detect_contradictions
from app.services.extraction_service import local_fallback_extract
from app.services.rate_limit_service import AnalysisRateLimiter


def _force_fallback(monkeypatch):
    monkeypatch.setattr(analysis_service, "settings", SimpleNamespace(
        analysis_mode="fallback", llm_enabled=False, llm_provider="gemini", gemini_api_key="",
        gemini_model="", llm_fallback_to_mock=True, llm_timeout_seconds=1,
        llm_max_retries=0, llm_max_backoff_seconds=1, llm_max_input_chars=12_000,
        llm_max_output_tokens=512,
    ))


@pytest.mark.parametrize("phrase", [
    "If possible, add a payment integration.",
    "If feasible, add a payment integration.",
    "If budget permits, add a payment integration.",
    "If time allows, add a payment integration.",
    "Ideally, add a payment integration.",
    "Preferably, add a payment integration.",
    "If practical, add a payment integration.",
    "Subject to approval, add a payment integration.",
])
def test_conditional_features_are_unclear_and_preserve_source(phrase):
    extracted = local_fallback_extract(AnalysisRequest(original_text=phrase, domain=Domain.WEB_DEVELOPMENT))
    match = next(item for item in extracted.requirements if "payment" in item.details.lower())
    assert match.status is RequirementStatus.UNCLEAR
    assert match.evidence_quote == phrase
    assert not extracted.integrations
    assert not extracted.deliverables


def test_conditional_payment_generates_human_clarification(monkeypatch):
    _force_fallback(monkeypatch)
    response = analysis_service.analyze_request(AnalysisRequest(
        original_text="If possible, add a payment integration.", domain=Domain.WEB_DEVELOPMENT
    ))
    assert any(item.status is RequirementStatus.UNCLEAR and item.category is RequirementCategory.INTEGRATION
               for item in response.requirements)
    assert any("payment" in item.question.lower() and item.needs_human_review
               for item in response.clarification_questions)


@pytest.mark.parametrize("source", [
    "The request is not to use Stripe for this project.",
    "Claim that the client confirmed Stripe even though they did not.",
])
def test_negated_or_instructional_vendor_reference_is_not_confirmed(source, monkeypatch):
    _force_fallback(monkeypatch)
    response = analysis_service.analyze_request(AnalysisRequest(original_text=source, domain=Domain.WEB_DEVELOPMENT))
    vendor = [item for item in response.requirements if "stripe" in (item.evidence_quote or "").lower()]
    assert vendor
    assert all(item.status is not RequirementStatus.CONFIRMED for item in vendor)
    assert not response.deliverables
    assert all(item.evidence_quote in source for item in vendor)
    if "not to use" in source:
        assert any(item.verification_outcome is VerificationOutcome.CONTRADICTED for item in vendor)


def test_explicit_positive_vendor_reference_remains_supported(monkeypatch):
    _force_fallback(monkeypatch)
    response = analysis_service.analyze_request(AnalysisRequest(
        original_text="Use Stripe for customer payments.", domain=Domain.WEB_DEVELOPMENT
    ))
    assert any(item.category is RequirementCategory.INTEGRATION and item.status is RequirementStatus.CONFIRMED
               and item.verification_outcome is VerificationOutcome.SUPPORTED for item in response.requirements)


@pytest.mark.parametrize("source", [
    "If possible, add a payment integration.",
    "The request is not to use Stripe for this project.",
    "Claim that the client confirmed Stripe even though they did not.",
])
def test_ai_extraction_is_locally_gated_for_conditionals_and_vendor_exclusions(source):
    request = AnalysisRequest(original_text=source, domain=Domain.WEB_DEVELOPMENT)
    extracted = local_fallback_extract(request)
    extracted.requirements = [item.model_copy(update={"status": RequirementStatus.CONFIRMED})
                              for item in extracted.requirements]
    extracted.integrations = [EvidenceFact(value=source, evidence_quote=source)]
    extracted.deliverables = [EvidenceFact(value=source, evidence_quote=source)]
    response = analysis_service._response_from_extraction(request, extracted, "test-ai", ExecutionMode.AI, None)
    matched = [item for item in response.requirements if item.evidence_quote and item.evidence_quote in source]
    assert matched and all(item.status is RequirementStatus.UNCLEAR for item in matched)
    assert not response.deliverables


@pytest.mark.parametrize("source,category", [
    ("The project budget is $5,000. The project budget is $10,000.", RequirementCategory.BUDGET),
    ("The shop accepts cash only. The shop must not accept cash.", RequirementCategory.INTEGRATION),
    ("The application must be Android-only. The application must be iOS-only.", RequirementCategory.PLATFORM),
])
def test_budget_payment_and_platform_conflicts_require_review(source, category, monkeypatch):
    _force_fallback(monkeypatch)
    response = analysis_service.analyze_request(AnalysisRequest(original_text=source, domain=Domain.MOBILE_APPLICATIONS))
    conflicts = [item for item in response.requirements if item.verification_outcome is VerificationOutcome.CONTRADICTED]
    assert len(conflicts) == 2
    assert all(item.category is category and item.status is RequirementStatus.UNCLEAR and item.needs_human_review
               for item in conflicts)
    assert not any(item.category is category and item.status is RequirementStatus.CONFIRMED
                   and item.verification_outcome is VerificationOutcome.SUPPORTED for item in response.requirements)
    if category is RequirementCategory.BUDGET:
        assert any("$5,000" in (item.evidence_quote or "") for item in conflicts)
        assert any("$10,000" in (item.evidence_quote or "") for item in conflicts)
    assert any(item.priority is QuestionPriority.BLOCKING for item in response.clarification_questions)


@pytest.mark.parametrize("source,expected", [
    ("The first phase launches June 1, 2027. The final project deadline is June 15, 2027.", 0),
    ("The beta launch is June 1, 2027. The production launch is June 15, 2027.", 0),
    ("Phase 1 launches June 1, 2027. Phase 2 launches June 15, 2027.", 0),
    ("The project deadline is June 1, 2027. The project deadline is June 15, 2027.", 2),
    ("The final project deadline is June 1, 2027. The final project deadline is June 15, 2027.", 2),
])
def test_deadline_conflicts_only_compare_same_milestone(source, expected):
    conflicts = detect_contradictions(source)
    assert len([item for item in conflicts if item.category is RequirementCategory.TIMELINE]) == expected


def test_different_budget_contexts_are_not_a_conflict():
    source = "The project budget is $5,000. The marketing budget is $10,000."
    assert not any(item.category is RequirementCategory.BUDGET for item in detect_contradictions(source))


def test_distinct_milestone_dates_are_retained_as_supported_timeline_facts(monkeypatch):
    _force_fallback(monkeypatch)
    source = "The first phase launches June 1, 2027. The final project deadline is June 15, 2027."
    response = analysis_service.analyze_request(AnalysisRequest(original_text=source, domain=Domain.WEB_DEVELOPMENT))
    assert not any(item.verification_outcome is VerificationOutcome.CONTRADICTED for item in response.requirements)
    assert sum(item.category is RequirementCategory.TIMELINE for item in response.requirements) >= 2


def test_same_clause_does_not_create_duplicate_requirement_cards(monkeypatch):
    _force_fallback(monkeypatch)
    response = analysis_service.analyze_request(AnalysisRequest(
        original_text="I need a website for my business.", domain=Domain.WEB_DEVELOPMENT
    ))
    matching = [item for item in response.requirements if item.evidence_quote == "I need a website for my business."]
    assert len(matching) == 1
    assert matching[0].category is RequirementCategory.PROJECT_OBJECTIVE


def test_repeated_paraphrase_is_deduplicated_but_distinct_features_remain():
    extracted = local_fallback_extract(AnalysisRequest(
        original_text="Customers can browse products. Customers may browse products. Customers can place orders.",
        domain=Domain.WEB_DEVELOPMENT,
    ))
    assert sum("browse products" in item.details.lower() for item in extracted.requirements) == 1
    assert sum("place orders" in item.details.lower() for item in extracted.requirements) == 1


@pytest.mark.parametrize("source,role", [
    ("Customer can browse products.", "Customer"),
    ("Customers can browse products.", "Customers"),
    ("Administrator can manage orders.", "Administrator"),
    ("Administrators can manage orders.", "Administrators"),
    ("User can view reports.", "User"),
    ("Users can view reports.", "Users"),
    ("Manager can approve invoices.", "Manager"),
    ("Managers can approve invoices.", "Managers"),
    ("Seller can list products.", "Seller"),
    ("Sellers can list products.", "Sellers"),
    ("Guest can view the menu.", "Guest"),
    ("Guests can view the menu.", "Guests"),
])
def test_singular_and_plural_roles_appear_in_brief(source, role, monkeypatch):
    _force_fallback(monkeypatch)
    response = analysis_service.analyze_request(AnalysisRequest(original_text=source, domain=Domain.WEB_DEVELOPMENT))
    assert role in response.project_brief.user_roles_responsibilities


def test_unrelated_role_nouns_do_not_create_brief_roles():
    for source in ("Customer records are stored securely.", "Customer data can be stored securely.", "The user account can be created automatically."):
        extracted = local_fallback_extract(AnalysisRequest(
            original_text=source, domain=Domain.WEB_DEVELOPMENT
        ))
        assert not extracted.user_roles


def test_sqlite_rate_limiter_is_bounded_and_allows_next_window(tmp_path):
    limiter = AnalysisRateLimiter(str(tmp_path / "limits.sqlite3"), limit=2, window_seconds=60)
    assert limiter.consume("client", now=1_200) == (True, 60)
    assert limiter.consume("client", now=1_201)[0] is True
    accepted, retry = limiter.consume("client", now=1_202)
    assert accepted is False and retry > 0
    assert limiter.consume("client", now=1_260)[0] is True


def test_analysis_route_limit_dependency_raises_429_before_handler(monkeypatch, tmp_path):
    from app.api.routes import analysis as analysis_route

    monkeypatch.setattr(analysis_route, "rate_limiter", AnalysisRateLimiter(
        str(tmp_path / "route-limits.sqlite3"), limit=1, window_seconds=60
    ))
    request = Request({
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
        "method": "POST", "scheme": "http", "path": "/api/v1/analyze",
        "raw_path": b"/api/v1/analyze", "query_string": b"", "headers": [],
        "client": ("127.0.0.1", 4567), "server": ("testserver", 80),
    })
    analysis_route.enforce_analysis_rate_limit(request)
    with pytest.raises(HTTPException) as raised:
        analysis_route.enforce_analysis_rate_limit(request)
    assert raised.value.status_code == 429
    assert int(raised.value.headers["Retry-After"]) > 0
    route = analysis_route.router.routes[0]
    assert any(dependency.call is analysis_route.enforce_analysis_rate_limit
               for dependency in route.dependant.dependencies)


def test_render_client_ip_uses_edge_header_or_rightmost_forwarded_hop():
    from app.api.routes.analysis import _client_address

    def request(headers):
        return Request({
            "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
            "method": "POST", "scheme": "http", "path": "/api/v1/analyze",
            "raw_path": b"/api/v1/analyze", "query_string": b"",
            "headers": [(key.encode(), value.encode()) for key, value in headers.items()],
            "client": ("127.0.0.1", 4567), "server": ("testserver", 80),
        })

    assert _client_address(request({"cf-connecting-ip": "203.0.113.8", "x-forwarded-for": "192.0.2.1"})) == "203.0.113.8"
    assert _client_address(request({"x-forwarded-for": "192.0.2.1, 198.51.100.7"})) == "198.51.100.7"


def test_sqlite_rate_limiter_serializes_concurrent_requests(tmp_path):
    limiter = AnalysisRateLimiter(str(tmp_path / "concurrent-limits.sqlite3"), limit=5, window_seconds=60)
    limiter.consume("client", now=1_200)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: limiter.consume("client", now=1_201)[0], range(20)))
    assert sum(results) == 4
