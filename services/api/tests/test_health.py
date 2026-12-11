import json
from unittest.mock import MagicMock
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError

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


@pytest.mark.parametrize(
    "scenario, expected_status",
    [
        ("success", 200),
        ("missing_engine", 503),
        ("connection_failure", 503),
        ("query_failure", 503),
    ],
)
def test_readiness(scenario: str, expected_status: int) -> None:
    settings = Settings(
        _env_file=None,
        app_env="local",
        db_password=None,
    )
    app = create_app(settings)
    engine = MagicMock(spec=Engine)
    connection = engine.connect.return_value.__enter__.return_value
    connection.execute.return_value.scalar_one.return_value = 1

    if scenario == "connection_failure":
        engine.connect.side_effect = SQLAlchemyError("Private error details")
    elif scenario == "query_failure":
        connection.execute.side_effect = SQLAlchemyError("Private error details")

    with TestClient(app) as client:
        if scenario != "missing_engine":
            app.state.db_engine = engine

        response = client.get("/ready")

        assert response.status_code == expected_status
        expected_body = (
            {"status": "ready"}
            if expected_status == 200
            else {"detail": "Service not ready"}
        )
        assert response.json() == expected_body
        assert client.get("/health").status_code == 200

    if scenario in ("success", "query_failure"):
        connection.execute.assert_called_once()
        engine.connect.return_value.__exit__.assert_called_once()


@pytest.mark.parametrize("path, status_code", [("/health", 200), ("/fail", 500)])
def test_request_logging(path, status_code, capsys) -> None:
    app = create_app(Settings(_env_file=None, db_password=None))

    @app.get("/fail")
    def fail():
        raise RuntimeError("secret-marker")

    with TestClient(app) as client:
        response = client.get(
            path + "?token=secret-marker",
            headers={"Authorization": "Bearer secret-marker"},
        )

    assert response.status_code == status_code
    request_id = response.headers["X-Request-ID"]
    assert str(UUID(request_id)) == request_id
    output = capsys.readouterr().out
    event = json.loads(output.strip())
    assert event["request_id"] == request_id
    assert event["status_code"] == status_code
    assert "secret-marker" not in output + response.text
