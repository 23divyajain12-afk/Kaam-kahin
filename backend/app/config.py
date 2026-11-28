"""Application configuration — all env vars optional."""

from __future__ import annotations

import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env", override=False)


def _env(key: str, default: str = "") -> str:
    return os.environ.get(key, default)


DATABASE_URL: str = _env(
    "DATABASE_URL", "postgresql+psycopg://kaam:kaam@db:5432/kaamkahin"
)
DB_PGBOUNCER: bool = _env("DB_PGBOUNCER", "false").lower() == "true"

JWT_SECRET: str = _env("JWT_SECRET", "")
_jwt_generated = False
if not JWT_SECRET:
    JWT_SECRET = secrets.token_urlsafe(32)
    _jwt_generated = True

COOKIE_SECURE: bool = _env("COOKIE_SECURE", "false").lower() == "true"
SEED_DEMO_DATA: bool = _env("SEED_DEMO_DATA", "false").lower() == "true"

LOGIN_MAX_ATTEMPTS: int = int(_env("LOGIN_MAX_ATTEMPTS", "5"))
LOGIN_LOCK_MINUTES: int = int(_env("LOGIN_LOCK_MINUTES", "15"))

SARVAM_API_KEY: str = _env("SARVAM_API_KEY", "")
GEMINI_API_KEY: str = _env("GEMINI_API_KEY", "")
GEOCODING_PROVIDER: str = _env("GEOCODING_PROVIDER", "")
GEOCODING_API_KEY: str = _env("GEOCODING_API_KEY", "")

CORS_ORIGINS: str = _env("CORS_ORIGINS", "")
