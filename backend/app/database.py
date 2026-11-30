"""Database engine and session factory."""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import DATABASE_URL, DB_PGBOUNCER

connect_args: dict = {"connect_timeout": 15}
if DB_PGBOUNCER:
    # Disable prepared statements when behind PgBouncer / Supabase pooler
    connect_args["prepare_threshold"] = None

try:
    engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=300, connect_args=connect_args)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
    db_available = True
except Exception:
    engine = None  # type: ignore[assignment]
    SessionLocal = None  # type: ignore[assignment,misc]
    db_available = False


def get_db() -> Generator[Session, None, None]:
    if not db_available or SessionLocal is None:
        from app.errors import AppError
        raise AppError(503, "DATABASE_UNAVAILABLE")
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
