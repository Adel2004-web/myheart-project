import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.metrics import alerts_total, realtime_ticks_total
from app.security import hash_password


@pytest.fixture
def auth_token(monkeypatch):
    monkeypatch.setattr(settings, "admin_username", "admin")
    monkeypatch.setattr(settings, "admin_password_hash", hash_password("test1234"))
    with TestClient(app) as client:
        response = client.post("/api/auth/login", json={"username": "admin", "password": "test1234"})
        return response.json()["access_token"]


def test_metrics_endpoint_is_public_and_prometheus_formatted():
    with TestClient(app) as client:
        response = client.get("/metrics")
        assert response.status_code == 200
        assert "text/plain" in response.headers["content-type"]
        assert "energyrealtime_realtime_ticks_total" in response.text
        assert "energyrealtime_websocket_clients" in response.text
        assert "energyrealtime_database_up" in response.text


def test_metrics_endpoint_tracks_http_requests():
    with TestClient(app) as client:
        client.get("/api/health")
        response = client.get("/metrics")
        assert 'path="/api/health"' in response.text
        assert "energyrealtime_http_requests_total" in response.text


def test_metrics_endpoint_reflects_database_status():
    with TestClient(app) as client:
        client.get("/api/health")  # met à jour la gauge database_up
        response = client.get("/metrics")
        # Pas de DB dans ce sandbox de test -> doit être à 0, jamais planter.
        assert "energyrealtime_database_up 0.0" in response.text


def test_realtime_ticks_counter_increments():
    before = realtime_ticks_total._value.get()
    realtime_ticks_total.inc()
    after = realtime_ticks_total._value.get()
    assert after == before + 1


def test_alerts_counter_has_niveau_label():
    alerts_total.labels(niveau="critical").inc()
    alerts_total.labels(niveau="warning").inc()
    # Ne doit pas lever — les deux labels sont distincts et valides.
    assert alerts_total.labels(niveau="critical")._value.get() >= 1
    assert alerts_total.labels(niveau="warning")._value.get() >= 1


def test_metrics_endpoint_does_not_require_auth():
    """Prometheus scrape sans jeton — l'endpoint doit rester public."""
    with TestClient(app) as client:
        response = client.get("/metrics")
        assert response.status_code == 200
