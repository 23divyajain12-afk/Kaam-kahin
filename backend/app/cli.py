"""Operator CLI — python -m app.cli reset-password <mobile>."""

from __future__ import annotations

import argparse
import getpass
import sys
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select

from app.database import SessionLocal
from app.errors import AppError
from app.models import RefreshToken, User
from app.security import hash_password, normalize_mobile, validate_password
from app.services.rating_service import moderate_rating


def reset_password_cmd(mobile: str, password: str | None = None) -> int:
    try:
        mobile_e164 = normalize_mobile(mobile)
    except AppError:
        print(f"Invalid Indian mobile number: {mobile}", file=sys.stderr)
        return 1

    if password is None:
        password = getpass.getpass("New password (min 6 chars): ")
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("Passwords do not match.", file=sys.stderr)
            return 1

    try:
        validate_password(password, mobile_e164)
    except AppError as exc:
        print(f"Invalid password: {exc.code}", file=sys.stderr)
        return 1

    if SessionLocal is None:
        print("Database is not configured.", file=sys.stderr)
        return 1

    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.mobile == mobile_e164))
        if not user:
            print(f"No user found with mobile {mobile_e164}", file=sys.stderr)
            return 1

        now = datetime.now(timezone.utc)
        user.password_hash = hash_password(password)
        user.password_changed_at = now
        user.failed_login_count = 0
        user.locked_until = None

        tokens = db.scalars(
            select(RefreshToken).where(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.is_(None),
            )
        ).all()
        for tok in tokens:
            tok.revoked_at = now

        db.commit()
        print(f"Password reset for {user.full_name} ({mobile_e164}).")
        return 0


def moderate_rating_cmd(rating_id: str, action: str) -> int:
    if SessionLocal is None:
        print("Database is not configured.", file=sys.stderr)
        return 1
    try:
        rating_uuid = UUID(rating_id)
    except ValueError:
        print("Invalid rating ID.", file=sys.stderr)
        return 1

    with SessionLocal() as db:
        try:
            result = moderate_rating(db, rating_uuid, action)
        except AppError as exc:
            print(f"Rating moderation failed: {exc.code}", file=sys.stderr)
            return 1
        print(f"Rating {result['id']} is {result['status']}.")
        return 0


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="command", required=True)

    rp = sub.add_parser("reset-password", help="Reset a user's password")
    rp.add_argument("mobile", help="10-digit or +91 mobile number")
    rp.add_argument("--password", help="New password (optional; prompts if omitted)")

    mr = sub.add_parser("moderate-rating", help="Publish or remove a reported rating")
    mr.add_argument("rating_id", help="Rating UUID")
    mr.add_argument("action", choices=("publish", "remove"))

    args = parser.parse_args()
    if args.command == "reset-password":
        sys.exit(reset_password_cmd(args.mobile, args.password))
    if args.command == "moderate-rating":
        sys.exit(moderate_rating_cmd(args.rating_id, args.action))


if __name__ == "__main__":
    main()
