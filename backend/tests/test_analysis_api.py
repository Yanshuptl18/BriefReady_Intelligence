import socket

from fastapi.testclient import TestClient

from app.main import app
from app.schemas.request import AnalysisRequest
from app.services.analysis_service import demo_analysis_response

client = TestClient(app)
VALID_BODY = {
    "original_text": "I need a website. Payment provider: To be confirmed.",
    "domain": "web_development",
}


def test_valid_analysis_returns_complete_fallback_contract() -> None:
    response = client.post("/api/v1/analyze", json=VALID_BODY)

    assert response.status_code == 200
    body = response.json()
    assert {
        "success",
        "analysis_id",
        "domain",
        "demo_mode",
        "execution_mode",
        "mode_warning",
        "requirements",
        "clarification_questions",
        "deliverables",
        "project_brief",
        "summary",
    } <= body.keys()
    assert body["success"] is True
    assert body["analysis_id"] != "demo"
    assert body["domain"] == "web_development"
    assert body["demo_mode"] is False
    assert body["execution_mode"] == "fallback"
    assert "Local deterministic fallback" in body["summary"]
    assert body["mode_warning"]
    assert set(body["project_brief"]) == {
        "project_overview",
        "objectives",
        "functional_requirements",
        "non_functional_requirements",
        "user_roles_responsibilities",
        "technical_considerations",
        "deliverables",
        "timeline",
        "budget",
        "assumptions",
        "open_questions",
    }


def test_response_brief_contract_matches_all_pydantic_fields() -> None:
    from app.schemas.brief import ProjectBrief

    response = client.post("/api/v1/analyze", json=VALID_BODY)
    assert response.status_code == 200
    assert set(response.json()["project_brief"]) == set(ProjectBrief.model_fields)


def test_rate_limit_returns_429_and_rejects_before_analysis(monkeypatch, tmp_path) -> None:
    from app.api.routes import analysis as analysis_route
    from app.services.rate_limit_service import AnalysisRateLimiter

    monkeypatch.setattr(analysis_route, "rate_limiter", AnalysisRateLimiter(
        str(tmp_path / "http-rate-limit.sqlite3"), limit=1, window_seconds=60
    ))
    assert client.post("/api/v1/analyze", json=VALID_BODY).status_code == 200
    monkeypatch.setattr(analysis_route, "analyze_request", lambda _payload: (_ for _ in ()).throw(
        AssertionError("provider/business analysis must not run for a rate-limited request")
    ))
    limited = client.post("/api/v1/analyze", json=VALID_BODY)
    assert limited.status_code == 429
    assert int(limited.headers["retry-after"]) > 0
    assert limited.json()["detail"]["code"] == "rate_limited"


def test_fallback_response_uses_only_allowed_requirement_and_question_values() -> None:
    body = client.post("/api/v1/analyze", json=VALID_BODY).json()
    allowed_statuses = {"confirmed", "unclear", "missing"}
    allowed_outcomes = {
        "supported",
        "partially_supported",
        "contradicted",
        "insufficient_evidence",
    }
    allowed_priorities = {"blocking", "important", "minor"}

    assert all(item["status"] in allowed_statuses for item in body["requirements"])
    assert all(item["verification_outcome"] in allowed_outcomes for item in body["requirements"])
    assert all(item["priority"] in allowed_priorities for item in body["clarification_questions"])


def test_payment_integration_remains_confirmed_when_provider_spec_is_missing() -> None:
    response = client.post(
        "/api/v1/analyze",
        json={
            "original_text": "I need payment integration, but I haven't selected a payment provider.",
            "domain": "web_development",
        },
    )
    assert response.status_code == 200
    requirements = response.json()["requirements"]
    integration = next(item for item in requirements if item["category"] == "integration")
    provider = next(item for item in requirements if "Payment provider" in item["title"])

    assert integration["status"] == "confirmed"
    assert integration["verification_outcome"] == "supported"
    assert provider["status"] == "missing"
    assert provider["verification_outcome"] == "insufficient_evidence"
    assert provider["evidence_quote"] is None
    assert provider["needs_human_review"] is True


def test_domain_context_does_not_add_optional_authentication_or_gps_features() -> None:
    web = client.post(
        "/api/v1/analyze",
        json={"original_text": "I need a simple website.", "domain": "web_development"},
    ).json()
    mobile = client.post(
        "/api/v1/analyze",
        json={"original_text": "I need a mobile app for customers.", "domain": "mobile_applications"},
    ).json()

    assert not any("authentication" in item["title"].lower() for item in web["requirements"])
    assert not any("gps" in item["title"].lower() for item in mobile["requirements"])


def test_vague_deadline_remains_unclear_and_missing_target_date_is_separate() -> None:
    body = client.post(
        "/api/v1/analyze",
        json={"original_text": "I need a website ready soon.", "domain": "web_development"},
    ).json()
    vague = next(item for item in body["requirements"] if "soon" in item["title"].lower())
    deadline = next(item for item in body["requirements"] if "Target deadline" in item["title"])

    assert vague["status"] == "unclear"
    assert vague["verification_outcome"] == "partially_supported"
    assert vague["needs_human_review"] is True
    assert deadline["status"] == "missing"
    assert deadline["verification_outcome"] == "insufficient_evidence"
    assert deadline["evidence_quote"] is None


def test_empty_input_is_rejected() -> None:
    response = client.post("/api/v1/analyze", json={**VALID_BODY, "original_text": ""})

    assert response.status_code == 422


def test_whitespace_only_input_is_rejected() -> None:
    response = client.post("/api/v1/analyze", json={**VALID_BODY, "original_text": " \t\n"})

    assert response.status_code == 422


def test_unsupported_domain_is_rejected_without_echoing_client_text() -> None:
    private_text = "private-example-client-wording"
    response = client.post(
        "/api/v1/analyze",
        json={"original_text": private_text, "domain": "marketing"},
    )

    assert response.status_code == 422
    assert private_text not in response.text


def test_maximum_text_length_is_enforced() -> None:
    response = client.post(
        "/api/v1/analyze",
        json={**VALID_BODY, "original_text": "x" * 20_001},
    )

    assert response.status_code == 422


def test_demo_service_does_not_open_network_connections(monkeypatch) -> None:
    def reject_connection(*args, **kwargs):
        raise AssertionError("The Phase 3 demo service must not open a network connection.")

    monkeypatch.setattr(socket.socket, "connect", reject_connection)

    response = demo_analysis_response(AnalysisRequest(**VALID_BODY))

    assert response.demo_mode is True


def test_demo_response_never_presents_its_pre_authored_quotes_as_verified_for_user_text() -> None:
    response = demo_analysis_response(
        AnalysisRequest(original_text="Build an unrelated mobile app.", domain="mobile_applications")
    )

    assert response.execution_mode.value == "demo"
    assert response.verification_mode.value == "demo"
    assert all(item.evidence_quote is None for item in response.requirements)
    assert all(item.verification_outcome.value == "insufficient_evidence" for item in response.requirements)


def test_unexpected_service_error_is_sanitized(monkeypatch) -> None:
    def fail_service(_request):
        raise RuntimeError("internal sample failure")

    monkeypatch.setattr("app.api.routes.analysis.analyze_request", fail_service)
    safe_client = TestClient(app, raise_server_exceptions=False)
    response = safe_client.post("/api/v1/analyze", json=VALID_BODY)

    assert response.status_code == 500
    assert "internal sample failure" not in response.text
    assert "Traceback" not in response.text


def test_invalid_service_response_is_sanitized(monkeypatch) -> None:
    monkeypatch.setattr("app.api.routes.analysis.analyze_request", lambda _request: {"demo_mode": "invalid"})
    safe_client = TestClient(app, raise_server_exceptions=False)
    response = safe_client.post("/api/v1/analyze", json=VALID_BODY)

    assert response.status_code == 500
    assert response.json()["detail"]["code"] == "invalid_service_response"
    assert "Traceback" not in response.text
