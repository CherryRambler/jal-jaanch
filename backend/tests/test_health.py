"""Tests for the /health endpoint."""
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import create_app


def test_health_returns_ok():
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["app"] == "Jal Jaanch API"
    assert "server_time" in body


def test_health_uses_injected_settings():
    app = create_app()
    # Swap the real settings for test settings, without touching .env
    app.dependency_overrides[get_settings] = lambda: Settings(environment="test")
    client = TestClient(app)

    body = client.get("/health").json()

    assert body["environment"] == "test"