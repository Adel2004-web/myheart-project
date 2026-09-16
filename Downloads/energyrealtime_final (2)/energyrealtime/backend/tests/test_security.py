from app.security import (
    authenticate_admin,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
    verify_token_string,
)
from app.config import settings


def test_hash_password_and_verify_roundtrip():
    h = hash_password("MonMotDePasse123")
    assert h != "MonMotDePasse123"  # jamais stocké en clair
    assert verify_password("MonMotDePasse123", h) is True
    assert verify_password("MauvaisMotDePasse", h) is False


def test_create_and_decode_access_token():
    token = create_access_token("admin")
    username = decode_access_token(token)
    assert username == "admin"


def test_verify_token_string_rejects_garbage():
    assert verify_token_string("ceci-nest-pas-un-jwt") is None


def test_verify_token_string_accepts_valid_token():
    token = create_access_token("admin")
    assert verify_token_string(token) == "admin"


def test_authenticate_admin_rejects_wrong_username(monkeypatch):
    monkeypatch.setattr(settings, "admin_username", "admin")
    monkeypatch.setattr(settings, "admin_password_hash", hash_password("secret"))
    assert authenticate_admin("pasadmin", "secret") is False


def test_authenticate_admin_rejects_wrong_password(monkeypatch):
    monkeypatch.setattr(settings, "admin_username", "admin")
    monkeypatch.setattr(settings, "admin_password_hash", hash_password("secret"))
    assert authenticate_admin("admin", "mauvais") is False


def test_authenticate_admin_accepts_correct_credentials(monkeypatch):
    monkeypatch.setattr(settings, "admin_username", "admin")
    monkeypatch.setattr(settings, "admin_password_hash", hash_password("secret"))
    assert authenticate_admin("admin", "secret") is True


def test_authenticate_admin_rejects_when_no_hash_configured(monkeypatch):
    monkeypatch.setattr(settings, "admin_password_hash", "")
    assert authenticate_admin("admin", "anything") is False
