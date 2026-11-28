"""Security utilities: argon2id hashing, mobile validation, JWT & cookie auth."""

from __future__ import annotations

import hashlib
import re
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, Request, Response
from sqlalchemy.orm import Session

from app import config
from app.database import get_db
from app.errors import AppError
from app.models import User

_ph = PasswordHasher()  # Argon2id by default

MOBILE_REGEX = re.compile(r"^[6-9]\d{9}$")

COMMON_PASSWORDS = {
    "123456",
    "1234567",
    "12345678",
    "123456789",
    "1234567890",
    "password",
    "password1",
    "111111",
    "000000",
    "123123",
    "qwerty",
    "abc123",
    "iloveyou",
    "admin123",
}

ACCESS_TOKEN_MINUTES = 15
REFRESH_TOKEN_DAYS = 30


def normalize_mobile(raw: str) -> str:
    """Validate Indian mobile ^[6-9]\\d{9}$ and return +91XXXXXXXXXX."""
    cleaned = re.sub(r"[\s\-()]", "", raw.strip())
    if cleaned.startswith("+91"):
        cleaned = cleaned[3:]
    elif cleaned.startswith("91") and len(cleaned) == 12:
        cleaned = cleaned[2:]
    elif cleaned.startswith("0") and len(cleaned) == 11:
        cleaned = cleaned[1:]

    if not MOBILE_REGEX.match(cleaned):
        raise AppError(422, "INVALID_MOBILE")
    return f"+91{cleaned}"


def validate_password(password: str, mobile_e164: str) -> None:
    if len(password) < 6:
        raise AppError(422, "WEAK_PASSWORD")
    ten_digit = mobile_e164[-10:]
    if password == mobile_e164 or password == ten_digit:
        raise AppError(422, "PASSWORD_EQUALS_MOBILE")
    if password.lower() in COMMON_PASSWORDS:
        raise AppError(422, "WEAK_PASSWORD")


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _ph.verify(password_hash, password)
    except VerifyMismatchError:
        return False
    except Exception:
        return False


def create_access_token(user_id: UUID) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_MINUTES),
    }
    return jwt.encode(payload, config.JWT_SECRET, algorithm="HS256")


def decode_access_token(token: str) -> UUID:
    try:
        payload = jwt.decode(token, config.JWT_SECRET, algorithms=["HS256"])
        if payload.get("type") != "access":
            raise AppError(401, "UNAUTHORIZED")
        return UUID(payload["sub"])
    except AppError:
        raise
    except Exception:
        raise AppError(401, "UNAUTHORIZED")


def generate_refresh_token() -> tuple[str, str]:
    """Return (raw_token, sha256_hex_hash)."""
    raw = secrets.token_urlsafe(48)
    hashed = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return raw, hashed


def hash_refresh_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=config.COOKIE_SECURE,
        samesite="lax",
        path="/",
        max_age=ACCESS_TOKEN_MINUTES * 60,
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=config.COOKIE_SECURE,
        samesite="lax",
        path="/",
        max_age=REFRESH_TOKEN_DAYS * 24 * 3600,
    )


def clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(key="access_token", path="/")
    response.delete_cookie(key="refresh_token", path="/")


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get("access_token")
    if not token:
        auth_header = request.headers.get("authorization", "")
        if auth_header.lower().startswith("bearer "):
            token = auth_header[7:].strip()
    if not token:
        raise AppError(401, "UNAUTHORIZED")

    user_id = decode_access_token(token)
    user = db.get(User, user_id)
    if not user or user.status != "active":
        raise AppError(401, "UNAUTHORIZED")
    return user
