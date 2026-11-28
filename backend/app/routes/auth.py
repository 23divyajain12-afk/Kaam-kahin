"""Authentication routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import clear_auth_cookies, get_current_user, set_auth_cookies
from app.services import auth_service

router = APIRouter(prefix="/api/auth", tags=["auth"])


class SignupRequest(BaseModel):
    full_name: str
    mobile: str
    password: str
    role: str
    consent: bool
    language: str = "hi"


class LoginRequest(BaseModel):
    mobile: str
    password: str


class RoleRequest(BaseModel):
    role: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


def _user_out(user: User) -> dict:
    return {
        "id": str(user.id),
        "full_name": user.full_name,
        "mobile": user.mobile,
        "language": user.language,
        "is_worker": user.is_worker,
        "is_employer": user.is_employer,
        "status": user.status,
    }


@router.post("/signup", status_code=201)
def signup(body: SignupRequest, response: Response, db: Session = Depends(get_db)):
    user, access, refresh = auth_service.signup(
        db,
        full_name=body.full_name,
        mobile=body.mobile,
        password=body.password,
        role=body.role,
        consent=body.consent,
        language=body.language,
    )
    set_auth_cookies(response, access, refresh)
    return {"user": _user_out(user)}


@router.post("/login")
def login(body: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else None
    user, access, refresh = auth_service.login(
        db,
        mobile=body.mobile,
        password=body.password,
        ip=ip,
    )
    set_auth_cookies(response, access, refresh)
    return {"user": _user_out(user)}


@router.post("/role")
def add_role(
    body: RoleRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    updated = auth_service.add_role(db, user, body.role)
    return {"user": _user_out(updated)}


@router.post("/change-password")
def change_password(
    body: ChangePasswordRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_refresh = request.cookies.get("refresh_token")
    auth_service.change_password(
        db,
        user,
        current_password=body.current_password,
        new_password=body.new_password,
        current_refresh_raw=current_refresh,
    )
    return {"ok": True}


@router.post("/refresh")
def refresh(request: Request, response: Response, db: Session = Depends(get_db)):
    raw_refresh = request.cookies.get("refresh_token")
    user, access, new_refresh = auth_service.refresh_session(db, raw_refresh)
    set_auth_cookies(response, access, new_refresh)
    return {"user": _user_out(user)}


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    raw_refresh = request.cookies.get("refresh_token")
    auth_service.logout(db, raw_refresh)
    clear_auth_cookies(response)
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"user": _user_out(user)}
