"""
Authentification — compte administrateur unique, jeton JWT.

Design volontairement simple (un seul compte, pas de base "utilisateurs") :
le besoin réel est de protéger le dashboard/l'API contre un accès public non
autorisé, pas de gérer une base d'utilisateurs multi-rôles. Si ce besoin
apparaît plus tard, ce module est le seul endroit à faire évoluer.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import settings

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
_bearer_scheme = HTTPBearer(auto_error=False)

ALGORITHM = "HS256"


def hash_password(plain_password: str) -> str:
    return _pwd_context.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    return _pwd_context.verify(plain_password, password_hash)


def create_access_token(username: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {"sub": username, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=ALGORITHM)


def decode_access_token(token: str) -> str:
    """Retourne le username si le token est valide, lève JWTError sinon."""
    payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[ALGORITHM])
    username = payload.get("sub")
    if not username:
        raise JWTError("Token sans sujet (sub).")
    return username


def authenticate_admin(username: str, password: str) -> bool:
    if username != settings.admin_username:
        return False
    if not settings.admin_password_hash:
        return False
    return verify_password(password, settings.admin_password_hash)


async def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme)) -> str:
    """Dépendance FastAPI : protège une route, lève 401 si le token est absent/invalide."""
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentification requise.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized
    try:
        return decode_access_token(credentials.credentials)
    except JWTError as exc:
        raise unauthorized from exc


def verify_token_string(token: str) -> str | None:
    """Variante non-levante utilisée par le WebSocket (pas de header possible à la connexion)."""
    try:
        return decode_access_token(token)
    except JWTError:
        return None
