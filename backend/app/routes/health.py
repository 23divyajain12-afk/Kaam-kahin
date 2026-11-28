"""GET /api/health — per-service status, works with zero env vars."""

from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import text

from app import config
from app.database import engine, db_available

router = APIRouter(prefix="/api")


def _check_db() -> str:
    if not db_available or engine is None:
        return "error"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return "ok"
    except Exception:
        return "error"


def _check_stt() -> str:
    return "ok" if config.SARVAM_API_KEY else "not_configured"


def _check_tts() -> str:
    return "ok" if config.SARVAM_API_KEY else "not_configured"


def _check_llm() -> str:
    return "ok" if config.GEMINI_API_KEY else "not_configured"


def _check_geocoding() -> str:
    return "ok" if config.GEOCODING_API_KEY else "not_configured"


@router.get("/health")
def health():
    services = {
        "database": _check_db(),
        "stt": _check_stt(),
        "tts": _check_tts(),
        "llm": _check_llm(),
        "geocoding": _check_geocoding(),
    }

    all_ok = all(v == "ok" for v in services.values())
    any_error = any(v == "error" for v in services.values())

    if all_ok:
        status = "ok"
    elif any_error:
        status = "down" if services["database"] == "error" else "degraded"
    else:
        status = "degraded"

    return {"status": status, "services": services}
