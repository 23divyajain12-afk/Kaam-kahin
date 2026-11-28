"""Auth business rules: signup, login with lockout/throttling, roles, tokens."""

from __future__ import annotations

import ipaddress
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import config
from app.errors import AppError
from app.models import AuditLog, EmployerProfile, LoginAttempt, RefreshToken, User, WorkerProfile
from app.security import (
    REFRESH_TOKEN_DAYS,
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    normalize_mobile,
    validate_password,
    verify_password,
)


def _issue_session(db: Session, user: User) -> tuple[str, str]:
    access = create_access_token(user.id)
    raw_refresh, hashed_refresh = generate_refresh_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hashed_refresh,
            expires_at=datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_DAYS),
        )
    )
    return access, raw_refresh


def signup(
    db: Session,
    *,
    full_name: str,
    mobile: str,
    password: str,
    role: str,
    consent: bool,
    language: str = "hi",
) -> tuple[User, str, str]:
    if not consent:
        raise AppError(422, "CONSENT_REQUIRED")
    if role not in ("worker", "employer"):
        raise AppError(422, "ROLE_NOT_ENABLED", details={"role": role})
    if language not in ("hi", "mr", "en"):
        language = "hi"

    mobile_e164 = normalize_mobile(mobile)
    validate_password(password, mobile_e164)

    existing = db.scalar(select(User).where(User.mobile == mobile_e164))
    if existing:
        raise AppError(409, "MOBILE_ALREADY_REGISTERED")

    now = datetime.now(timezone.utc)
    user = User(
        mobile=mobile_e164,
        full_name=full_name.strip(),
        password_hash=hash_password(password),
        language=language,
        is_worker=(role == "worker"),
        is_employer=(role == "employer"),
        consent_at=now,
        last_login_at=now,
    )
    db.add(user)
    db.flush()

    if role == "worker":
        db.add(WorkerProfile(user_id=user.id, languages=[language]))
    else:
        db.add(EmployerProfile(user_id=user.id))

    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="user.signup",
            entity_type="user",
            entity_id=user.id,
            after={"role": role, "language": language},
        )
    )

    access, raw_refresh = _issue_session(db, user)
    db.commit()
    db.refresh(user)
    return user, access, raw_refresh


def login(
    db: Session,
    *,
    mobile: str,
    password: str,
    ip: str | None,
) -> tuple[User, str, str]:
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(minutes=config.LOGIN_LOCK_MINUTES)
    try:
        ip_address = str(ipaddress.ip_address(ip)) if ip else None
    except ValueError:
        ip_address = None

    # Per-IP rate limit check (20 failed attempts per IP in lock window)
    if ip_address:
        ip_failures = db.scalar(
            select(func.count())
            .select_from(LoginAttempt)
            .where(
                LoginAttempt.ip == ip_address,
                LoginAttempt.success.is_(False),
                LoginAttempt.created_at >= window_start,
            )
        ) or 0
        if ip_failures >= config.LOGIN_MAX_ATTEMPTS * 4:
            raise AppError(429, "TOO_MANY_ATTEMPTS")

    try:
        mobile_e164 = normalize_mobile(mobile)
    except AppError:
        db.add(LoginAttempt(mobile=mobile, ip=ip_address, success=False))
        db.commit()
        raise AppError(401, "INVALID_CREDENTIALS")

    user = db.scalar(select(User).where(User.mobile == mobile_e164))
    if user and user.locked_until and user.locked_until > now:
        db.add(LoginAttempt(mobile=mobile_e164, ip=ip_address, success=False))
        db.commit()
        raise AppError(429, "TOO_MANY_ATTEMPTS")

    if not user or user.status != "active" or not verify_password(password, user.password_hash):
        db.add(LoginAttempt(mobile=mobile_e164, ip=ip_address, success=False))
        if user:
            user.failed_login_count = (user.failed_login_count or 0) + 1
            if user.failed_login_count >= config.LOGIN_MAX_ATTEMPTS:
                user.locked_until = now + timedelta(minutes=config.LOGIN_LOCK_MINUTES)
                db.commit()
                raise AppError(429, "TOO_MANY_ATTEMPTS")
        db.commit()
        raise AppError(401, "INVALID_CREDENTIALS")

    # Success
    db.add(LoginAttempt(mobile=mobile_e164, ip=ip_address, success=True))
    user.failed_login_count = 0
    user.locked_until = None
    user.last_login_at = now

    access, raw_refresh = _issue_session(db, user)
    db.commit()
    db.refresh(user)
    return user, access, raw_refresh


def add_role(db: Session, user: User, role: str) -> User:
    if role not in ("worker", "employer"):
        raise AppError(422, "ROLE_NOT_ENABLED", details={"role": role})

    if role == "worker" and not user.is_worker:
        user.is_worker = True
        if not db.get(WorkerProfile, user.id):
            db.add(WorkerProfile(user_id=user.id, languages=[user.language]))
    elif role == "employer" and not user.is_employer:
        user.is_employer = True
        if not db.get(EmployerProfile, user.id):
            db.add(EmployerProfile(user_id=user.id))

    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="user.role_added",
            entity_type="user",
            entity_id=user.id,
            after={"role": role},
        )
    )
    db.commit()
    db.refresh(user)
    return user


def change_password(
    db: Session,
    user: User,
    *,
    current_password: str,
    new_password: str,
    current_refresh_raw: str | None = None,
) -> None:
    if not verify_password(current_password, user.password_hash):
        raise AppError(401, "INVALID_CREDENTIALS")

    validate_password(new_password, user.mobile)
    now = datetime.now(timezone.utc)
    user.password_hash = hash_password(new_password)
    user.password_changed_at = now

    # Revoke other active refresh tokens
    current_hash = hash_refresh_token(current_refresh_raw) if current_refresh_raw else None
    tokens = db.scalars(
        select(RefreshToken).where(
            RefreshToken.user_id == user.id,
            RefreshToken.revoked_at.is_(None),
        )
    ).all()
    for tok in tokens:
        if current_hash and tok.token_hash == current_hash:
            continue
        tok.revoked_at = now

    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="user.password_changed",
            entity_type="user",
            entity_id=user.id,
        )
    )
    db.commit()


def refresh_session(db: Session, raw_refresh: str | None) -> tuple[User, str, str]:
    if not raw_refresh:
        raise AppError(401, "INVALID_REFRESH_TOKEN")

    token_hash = hash_refresh_token(raw_refresh)
    now = datetime.now(timezone.utc)
    tok = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at > now,
        )
    )
    if not tok:
        raise AppError(401, "INVALID_REFRESH_TOKEN")

    user = db.get(User, tok.user_id)
    if not user or user.status != "active":
        raise AppError(401, "INVALID_REFRESH_TOKEN")

    # Rotate
    tok.revoked_at = now
    access, new_raw_refresh = _issue_session(db, user)
    db.commit()
    return user, access, new_raw_refresh


def logout(db: Session, raw_refresh: str | None) -> None:
    if not raw_refresh:
        return
    token_hash = hash_refresh_token(raw_refresh)
    tok = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked_at.is_(None),
        )
    )
    if tok:
        tok.revoked_at = datetime.now(timezone.utc)
        db.commit()
