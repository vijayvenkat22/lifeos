from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def test_health_returns_ok() -> None:
    client = TestClient(create_app(Settings(app_env="local")))

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_docs_are_hidden_outside_local() -> None:
    client = TestClient(create_app(Settings(app_env="prod")))

    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404