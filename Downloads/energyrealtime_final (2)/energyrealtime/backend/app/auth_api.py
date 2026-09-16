"""
Service "Auth" — connexion de l'unique compte administrateur.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.security import authenticate_admin, create_access_token, get_current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest):
    if not authenticate_admin(payload.username, payload.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Identifiants invalides.")
    from app.config import settings
    return LoginResponse(
        access_token=create_access_token(payload.username),
        expires_in_minutes=settings.jwt_expire_minutes,
    )


@router.get("/me")
def me(current_user: str = Depends(get_current_user)):
    return {"username": current_user}
