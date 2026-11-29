"""Pytest fixtures; all database-backed tests require PostgreSQL TEST_DATABASE_URL."""

from __future__ import annotations

import json
import os
from collections.abc import Generator
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env", override=False)

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import BigInteger, create_engine, event
from sqlalchemy.dialects.postgresql import ARRAY, INET, JSONB, UUID
from sqlalchemy.engine import make_url
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import Session, sessionmaker
from app.database import get_db
from app.main import app
from app.models import Base
from app.seed import seed_skills


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    test_url = os.environ.get("TEST_DATABASE_URL")
    if not test_url:
        raise RuntimeError("TEST_DATABASE_URL is required; SQLite test runs are disabled")
    if make_url(test_url).get_backend_name() != "postgresql":
        raise RuntimeError("TEST_DATABASE_URL must use PostgreSQL; SQLite test runs are disabled")
    engine = create_engine(test_url)

    Base.metadata.create_all(bind=engine)
    if engine.dialect.name == "postgresql":
        with engine.begin() as connection:
            connection.exec_driver_sql(
                """
                CREATE OR REPLACE FUNCTION distance_km(
                    lat1 float8, lng1 float8, lat2 float8, lng2 float8
                )
                RETURNS float8
                LANGUAGE sql
                IMMUTABLE
                AS $$
                    SELECT 6371 * 2 * asin(sqrt(
                        power(sin(radians(lat2 - lat1) / 2), 2) +
                        cos(radians(lat1)) * cos(radians(lat2)) *
                        power(sin(radians(lng2 - lng1) / 2), 2)
                    ))
                $$;
                """
            )
    TestingSession = sessionmaker(bind=engine, expire_on_commit=False)

    with TestingSession() as session:
        seed_skills(session)
        yield session

    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session: Session, monkeypatch) -> Generator[TestClient, None, None]:
    def _override_get_db():
        yield db_session

    monkeypatch.setattr("app.main.run_seed", lambda: None)
    monkeypatch.setattr("app.routes.health.engine", db_session.get_bind())
    monkeypatch.setattr("app.routes.health.db_available", True)
    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
