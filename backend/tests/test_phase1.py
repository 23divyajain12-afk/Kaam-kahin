"""Phase 1 tests: signup, duplicate mobile, wrong password, lockout, skills, privacy."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditLog


def test_health_degraded_without_keys(client: TestClient, monkeypatch):
    monkeypatch.setattr("app.ai.providers.language_model.status", "not_configured")
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "degraded"
    assert data["services"]["llm"] == "not_configured"
    assert "stt" not in data["services"]
    assert "tts" not in data["services"]


def test_signup_and_me(client: TestClient):
    res = client.post(
        "/api/auth/signup",
        json={
            "full_name": "रमेश कुमार",
            "mobile": "9876543210",
            "password": "secret99",
            "role": "worker",
            "consent": True,
            "language": "hi",
        },
    )
    assert res.status_code == 201, res.text
    user = res.json()["user"]
    assert user["mobile"] == "+919876543210"
    assert user["is_worker"] is True
    assert user["is_employer"] is False
    assert "password_hash" not in user

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["user"]["full_name"] == "रमेश कुमार"


def test_duplicate_mobile_rejected(client: TestClient):
    payload = {
        "full_name": "Ramesh",
        "mobile": "9876543211",
        "password": "secret99",
        "role": "worker",
        "consent": True,
    }
    r1 = client.post("/api/auth/signup", json=payload)
    assert r1.status_code == 201

    r2 = client.post("/api/auth/signup", json=payload)
    assert r2.status_code == 409
    assert r2.json()["error"]["code"] == "MOBILE_ALREADY_REGISTERED"


def test_password_validation(client: TestClient):
    # Too short
    r1 = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Test",
            "mobile": "9876543212",
            "password": "123",
            "role": "worker",
            "consent": True,
        },
    )
    assert r1.status_code == 422
    assert r1.json()["error"]["code"] == "WEAK_PASSWORD"

    # Equals mobile
    r2 = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Test",
            "mobile": "9876543212",
            "password": "9876543212",
            "role": "worker",
            "consent": True,
        },
    )
    assert r2.status_code == 422
    assert r2.json()["error"]["code"] == "PASSWORD_EQUALS_MOBILE"


def test_wrong_password_and_lockout(client: TestClient):
    client.post(
        "/api/auth/signup",
        json={
            "full_name": "Sunil",
            "mobile": "9876543213",
            "password": "mypassword9",
            "role": "employer",
            "consent": True,
        },
    )
    client.post("/api/auth/logout")

    # 4 failed attempts -> 401
    for _ in range(4):
        res = client.post(
            "/api/auth/login",
            json={"mobile": "9876543213", "password": "wrongpassword"},
        )
        assert res.status_code == 401
        assert res.json()["error"]["code"] == "INVALID_CREDENTIALS"

    # 5th failed attempt -> 429 lockout
    res5 = client.post(
        "/api/auth/login",
        json={"mobile": "9876543213", "password": "wrongpassword"},
    )
    assert res5.status_code == 429
    assert res5.json()["error"]["code"] == "TOO_MANY_ATTEMPTS"

    # Even correct password is locked out for 15 minutes
    res6 = client.post(
        "/api/auth/login",
        json={"mobile": "9876543213", "password": "mypassword9"},
    )
    assert res6.status_code == 429
    assert res6.json()["error"]["code"] == "TOO_MANY_ATTEMPTS"


def test_refresh_and_logout(client: TestClient):
    client.post(
        "/api/auth/signup",
        json={
            "full_name": "Amit",
            "mobile": "9876543214",
            "password": "mypassword9",
            "role": "worker",
            "consent": True,
        },
    )
    r_ref = client.post("/api/auth/refresh")
    assert r_ref.status_code == 200
    assert r_ref.json()["user"]["mobile"] == "+919876543214"

    r_out = client.post("/api/auth/logout")
    assert r_out.status_code == 200

    r_me = client.get("/api/auth/me")
    assert r_me.status_code == 401


def test_skill_add_remove_and_audit_log(client: TestClient, db_session: Session):
    client.post(
        "/api/auth/signup",
        json={
            "full_name": "Ramesh",
            "mobile": "9876543215",
            "password": "mypassword9",
            "role": "worker",
            "consent": True,
        },
    )
    skills = client.get("/api/skills").json()["skills"]
    assert len(skills) >= 2
    s1, s2 = skills[0]["id"], skills[1]["id"]

    # Add two skills
    put_res = client.put(
        "/api/workers/skills",
        json=[
            {"skill_id": s1, "years": 4, "is_primary": True},
            {"skill_id": s2, "years": 2, "is_primary": False},
        ],
    )
    assert put_res.status_code == 200
    assert len(put_res.json()["skills"]) == 2

    # Remove one skill
    del_res = client.delete(f"/api/workers/skills/{s2}")
    assert del_res.status_code == 200
    assert len(del_res.json()["skills"]) == 1

    # Cannot remove last skill
    del_last = client.delete(f"/api/workers/skills/{s1}")
    assert del_last.status_code == 400
    assert del_last.json()["error"]["code"] == "LAST_SKILL_CANNOT_BE_REMOVED"

    # Audit log recorded skill changes
    logs = db_session.scalars(
        select(AuditLog).where(AuditLog.action.like("worker_skills.%"))
    ).all()
    assert len(logs) >= 2


def test_worker_cannot_view_another_users_mobile(client: TestClient):
    # Create worker 1
    r1 = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Worker One",
            "mobile": "9876543216",
            "password": "mypassword9",
            "role": "worker",
            "consent": True,
        },
    )
    worker1_id = r1.json()["user"]["id"]
    client.post("/api/auth/logout")

    # Create worker 2
    client.post(
        "/api/auth/signup",
        json={
            "full_name": "Worker Two",
            "mobile": "9876543217",
            "password": "mypassword9",
            "role": "worker",
            "consent": True,
        },
    )

    # Worker 2 fetches public profile of Worker 1 -> mobile must NOT be present
    pub = client.get(f"/api/workers/{worker1_id}")
    assert pub.status_code == 200
    data = pub.json()
    assert data["full_name"] == "Worker One"
    assert "mobile" not in data
    assert "address_text" not in data
