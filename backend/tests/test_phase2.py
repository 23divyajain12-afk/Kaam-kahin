from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AuditLog, Job, Notification, Skill, User
from app.seed import seed_demo_users


def _signup(client: TestClient, *, name: str, mobile: str, role: str) -> dict:
    response = client.post(
        "/api/auth/signup",
        json={
            "full_name": name,
            "mobile": mobile,
            "password": "mypassword9",
            "role": role,
            "consent": True,
            "language": "hi",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["user"]


def test_phase2_employer_publish_worker_apply_and_notification(client: TestClient, db_session: Session):
    employer = _signup(client, name="Sunil Contractor", mobile="9876543220", role="employer")

    skills = client.get("/api/skills").json()["skills"]
    painting = next(skill for skill in skills if skill["slug"] == "painting")
    work_date = date.today() + timedelta(days=1)
    created = client.post(
        "/api/jobs",
        json={
            "skill_id": painting["id"],
            "title": "Painting at Hinjewadi",
            "workers_required": 3,
            "work_date": work_date.isoformat(),
            "start_time": "09:00",
            "end_time": "18:00",
            "offered_wage": 700,
            "wage_type": "per_day",
            "payment_basis": "per_worker",
            "lat": 18.5913,
            "lng": 73.7389,
            "area": "Hinjewadi",
            "city": "Pune",
        },
    )
    assert created.status_code == 201, created.text
    job_id = created.json()["id"]

    published = client.post(f"/api/jobs/{job_id}/publish")
    assert published.status_code == 200, published.text

    client.post("/api/auth/logout")
    worker = _signup(client, name="Ramesh Worker", mobile="9876543221", role="worker")
    skills_response = client.put(
        "/api/workers/skills",
        json=[{"skill_id": painting["id"], "years": 4, "is_primary": True}],
    )
    assert skills_response.status_code == 200, skills_response.text

    searched = client.get("/api/jobs/search").json()["jobs"]
    assert any(job["id"] == job_id for job in searched)

    applied = client.post(f"/api/jobs/{job_id}/applications", json={"message": "Available"})
    assert applied.status_code == 201, applied.text

    mine = client.get("/api/applications/mine").json()["applications"]
    assert any(item["job_id"] == job_id for item in mine)

    notifications = db_session.scalars(
        select(Notification).where(
            Notification.user_id == employer["id"],
            Notification.type == "application_received",
        )
    ).all()
    assert len(notifications) == 1

    audit = db_session.scalars(
        select(AuditLog).where(AuditLog.action == "application.submitted")
    ).all()
    assert len(audit) == 1


def test_phase2_withdraw_application_creates_audit_entry(client: TestClient, db_session: Session):
    worker = _signup(client, name="Amit Worker", mobile="9876543222", role="worker")
    skills = client.get("/api/skills").json()["skills"]
    painting = next(skill for skill in skills if skill["slug"] == "painting")
    client.put(
        "/api/workers/skills",
        json=[{"skill_id": painting["id"], "years": 3, "is_primary": True}],
    )

    client.post("/api/auth/logout")
    employer = _signup(client, name="Rajesh Employer", mobile="9876543223", role="employer")
    created = client.post(
        "/api/jobs",
        json={
            "skill_id": painting["id"],
            "workers_required": 1,
            "work_date": (date.today() + timedelta(days=2)).isoformat(),
            "offered_wage": 800,
            "wage_type": "per_day",
            "payment_basis": "per_worker",
            "lat": 18.559,
            "lng": 73.786,
            "area": "Baner",
        },
    )
    job_id = created.json()["id"]
    client.post(f"/api/jobs/{job_id}/publish")
    client.post("/api/auth/logout")

    login = client.post(
        "/api/auth/login",
        json={"mobile": "9876543222", "password": "mypassword9"},
    )
    assert login.status_code == 200, login.text
    applied = client.post(f"/api/jobs/{job_id}/applications", json={})
    application_id = applied.json()["id"]

    withdrawn = client.post(f"/api/applications/{application_id}/withdraw")
    assert withdrawn.status_code == 200, withdrawn.text

    logs = db_session.scalars(
        select(AuditLog).where(
            AuditLog.action == "application.withdrawn",
            AuditLog.actor_id == worker["id"],
        )
    ).all()
    assert len(logs) == 1


def test_phase2_demo_seed_is_complete(db_session: Session):
    skill_map = {
        skill.slug: skill.id
        for skill in db_session.scalars(select(Skill)).all()
    }
    seed_demo_users(db_session, skill_map)

    worker_count = db_session.scalar(
        select(func.count(User.id)).where(User.is_worker.is_(True))
    )
    employer_count = db_session.scalar(
        select(func.count(User.id)).where(User.is_employer.is_(True))
    )
    job_count = db_session.scalar(
        select(func.count(Job.id))
    )

    assert worker_count == 5
    assert employer_count == 2
    assert job_count == 3
