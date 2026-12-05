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
        "technical_considerations",
        "deliverables",
        "timeline",
        "budget",
        "assumptions",
        "open_questions",
    }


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
