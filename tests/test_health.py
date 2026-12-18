from fastapi.testclient import TestClient

from dataflow.api.main import app
from dataflow.infrastructure.settings import get_settings


def test_health_endpoint_returns_ok() -> None:
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_without_database(monkeypatch) -> None:
    monkeypatch.delenv("DATAFLOW_DATABASE_URL", raising=False)
    get_settings.cache_clear()
    try:
        with TestClient(app) as client:
            response = client.get("/ready")
    finally:
        get_settings.cache_clear()
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "not_configured"}
