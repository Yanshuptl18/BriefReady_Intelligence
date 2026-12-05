from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint_reports_application_status() -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "application": "BriefReady Intelligence",
        "version": "0.1.0",
    }


def test_health_endpoint_allows_local_frontend_origin() -> None:
    response = client.get(
        "/api/v1/health",
        headers={"Origin": "http://localhost:5173"},
    )

    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_legacy_health_path_remains_available_for_phase_one_frontend() -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_root_reports_application_and_api_version() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "status": "BriefReady Intelligence API is running.",
        "api_version": "v1",
    }


def test_openapi_documentation_is_available() -> None:
    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200
    openapi = client.get("/openapi.json").json()
    assert "/api/v1/analyze" in openapi["paths"]
