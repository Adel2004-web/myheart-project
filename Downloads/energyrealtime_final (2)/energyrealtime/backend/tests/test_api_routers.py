import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.security import hash_password


@pytest.fixture
def admin_credentials(monkeypatch):
    monkeypatch.setattr(settings, "admin_username", "admin")
    monkeypatch.setattr(settings, "admin_password_hash", hash_password("test1234"))
    return {"username": "admin", "password": "test1234"}


@pytest.fixture
def auth_token(admin_credentials):
    with TestClient(app) as client:
        response = client.post("/api/auth/login", json=admin_credentials)
        return response.json()["access_token"]


def test_login_rejects_wrong_password(admin_credentials):
    with TestClient(app) as client:
        response = client.post("/api/auth/login", json={"username": "admin", "password": "wrong"})
        assert response.status_code == 401


def test_login_succeeds_with_correct_credentials(admin_credentials):
    with TestClient(app) as client:
        response = client.post("/api/auth/login", json=admin_credentials)
        assert response.status_code == 200
        body = response.json()
        assert "access_token" in body
        assert body["token_type"] == "bearer"


def test_me_requires_valid_token(auth_token):
    with TestClient(app) as client:
        response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {auth_token}"})
        assert response.status_code == 200
        assert response.json()["username"] == "admin"


@pytest.mark.parametrize("path", [
    "/api/data/mesures/recent",
    "/api/analytics/kpis",
    "/api/analytics/models",
    "/api/alerts/log",
    "/api/alerts/config",
])
def test_service_routes_reject_missing_token(path):
    with TestClient(app) as client:
        response = client.get(path)
        assert response.status_code == 401


@pytest.mark.parametrize("path", [
    "/api/data/mesures/recent",
    "/api/analytics/kpis",
    "/api/alerts/log",
])
def test_service_routes_accept_valid_token_even_without_db(auth_token, path):
    """Sans DB, on attend un 503 (dégradation propre) — jamais un 401 avec un token valide."""
    with TestClient(app) as client:
        response = client.get(path, headers={"Authorization": f"Bearer {auth_token}"})
        assert response.status_code == 503


def test_websocket_rejects_missing_token():
    with TestClient(app) as client:
        with pytest.raises(Exception):
            with client.websocket_connect("/ws/mesures"):
                pass


def test_websocket_rejects_invalid_token():
    with TestClient(app) as client:
        with pytest.raises(Exception):
            with client.websocket_connect("/ws/mesures?token=invalide"):
                pass


def test_websocket_accepts_valid_token(auth_token):
    with TestClient(app) as client:
        with client.websocket_connect(f"/ws/mesures?token={auth_token}"):
            pass  # la connexion ne doit pas lever d'exception


def test_health_endpoint_does_not_require_auth():
    """Le healthcheck Docker doit rester public."""
    with TestClient(app) as client:
        response = client.get("/api/health")
        assert response.status_code == 200


def test_pipeline_run_requires_auth():
    with TestClient(app) as client:
        response = client.post("/api/data/pipeline/run", files={"file": ("x.xlsx", b"data")})
        assert response.status_code == 401
