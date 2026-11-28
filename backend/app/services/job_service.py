"""Job lifecycle, worker search, and applications business rules."""

from __future__ import annotations

import math
from datetime import date, datetime, time as dt_time, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import (
    AuditLog,
    EmployerProfile,
    Job,
    JobApplication,
    Skill,
    User,
    WorkerProfile,
)
from app.services import matching_service, notification_service


def _job_to_dict(job: Job, skill: Skill | None = None, dist_km: float | None = None, employer_name: str | None = None) -> dict:
    return {
        "id": str(job.id),
        "employer_id": str(job.employer_id),
        "employer_name": employer_name,
        "skill_id": job.skill_id,
        "skill_slug": skill.slug if skill else None,
        "skill_name_en": skill.name_en if skill else None,
        "skill_name_hi": skill.name_hi if skill else None,
        "skill_name_mr": skill.name_mr if skill else None,
        "title": job.title,
        "description": job.description,
        "workers_required": job.workers_required,
        "workers_filled": job.workers_filled,
        "work_date": job.work_date.isoformat(),
        "end_date": job.end_date.isoformat() if job.end_date else None,
        "start_time": job.start_time.strftime("%H:%M") if job.start_time else None,
        "end_time": job.end_time.strftime("%H:%M") if job.end_time else None,
        "offered_wage": float(job.offered_wage) if job.offered_wage is not None else None,
        "wage_type": job.wage_type,
        "payment_basis": job.payment_basis,
        "min_experience_years": float(job.min_experience_years or 0),
        "lat": job.lat,
        "lng": job.lng,
        "area": job.area,
        "city": job.city,
        "address_text": job.address_text,
        "status": job.status,
        "distance_km": round(dist_km, 2) if dist_km is not None else None,
        "published_at": job.published_at.isoformat() if job.published_at else None,
        "created_at": job.created_at.isoformat() if job.created_at else None,
    }


def _require_employer(db: Session, user: User) -> EmployerProfile:
    if not user.is_employer:
        raise AppError(403, "ROLE_NOT_ENABLED")
    ep = db.get(EmployerProfile, user.id)
    if not ep:
        raise AppError(403, "ROLE_NOT_ENABLED")
    return ep


def create_draft(db: Session, user: User, data: dict) -> dict:
    _require_employer(db, user)
    skill = db.get(Skill, data["skill_id"])
    if not skill:
        raise AppError(422, "INVALID_SKILL")

    st = dt_time.fromisoformat(data["start_time"]) if data.get("start_time") else None
    et = dt_time.fromisoformat(data["end_time"]) if data.get("end_time") else None

    job = Job(
        employer_id=user.id,
        skill_id=skill.id,
        title=data.get("title"),
        description=data.get("description"),
        workers_required=data["workers_required"],
        work_date=data["work_date"],
        end_date=data.get("end_date"),
        start_time=st,
        end_time=et,
        offered_wage=data.get("offered_wage"),
        wage_type=data.get("wage_type"),
        payment_basis=data.get("payment_basis"),
        min_experience_years=data.get("min_experience_years", 0),
        lat=data["lat"],
        lng=data["lng"],
        area=data.get("area"),
        city=data.get("city"),
        address_text=data.get("address_text"),
        status="draft",
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return _job_to_dict(job, skill, employer_name=user.full_name)


def get_job(db: Session, user: User, job_id: UUID) -> dict:
    job = db.get(Job, job_id)
    if not job:
        raise AppError(404, "NOT_FOUND")
    # Draft jobs are only visible to the owning employer
    if job.status == "draft" and job.employer_id != user.id:
        raise AppError(403, "FORBIDDEN")
    skill = db.get(Skill, job.skill_id)
    emp = db.get(User, job.employer_id)
    return _job_to_dict(job, skill, employer_name=emp.full_name if emp else None)


def list_employer_jobs(db: Session, user: User) -> list[dict]:
    _require_employer(db, user)
    rows = db.execute(
        select(Job, Skill)
        .join(Skill, Skill.id == Job.skill_id)
        .where(Job.employer_id == user.id)
        .order_by(Job.created_at.desc())
    ).all()
    return [_job_to_dict(j, s, employer_name=user.full_name) for j, s in rows]


def update_draft(db: Session, user: User, job_id: UUID, data: dict) -> dict:
    _require_employer(db, user)
    job = db.get(Job, job_id)
    if not job:
        raise AppError(404, "NOT_FOUND")
    if job.employer_id != user.id:
        raise AppError(403, "FORBIDDEN")
    if job.status != "draft":
        raise AppError(400, "INVALID_JOB_STATE")

    if "skill_id" in data and data["skill_id"] is not None:
        if not db.get(Skill, data["skill_id"]):
            raise AppError(422, "INVALID_SKILL")
        job.skill_id = data["skill_id"]

    for field in (
        "title", "description", "workers_required", "work_date", "end_date",
        "offered_wage", "wage_type", "payment_basis", "min_experience_years",
        "lat", "lng", "area", "city", "address_text",
    ):
        if field in data and data[field] is not None:
            setattr(job, field, data[field])

    if "start_time" in data:
        job.start_time = dt_time.fromisoformat(data["start_time"]) if data["start_time"] else None
    if "end_time" in data:
        job.end_time = dt_time.fromisoformat(data["end_time"]) if data["end_time"] else None

    db.commit()
    db.refresh(job)
    skill = db.get(Skill, job.skill_id)
    return _job_to_dict(job, skill, employer_name=user.full_name)


def publish_job(db: Session, user: User, job_id: UUID) -> dict:
    _require_employer(db, user)
    job = db.get(Job, job_id)
    if not job:
        raise AppError(404, "NOT_FOUND")
    if job.employer_id != user.id:
        raise AppError(403, "FORBIDDEN")
    if job.status != "draft":
        raise AppError(400, "INVALID_JOB_STATE")

    job.status = "published"
    job.published_at = datetime.now(timezone.utc)
    db.flush()

    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="job.published",
            entity_type="job",
            entity_id=job.id,
            before={"status": "draft"},
            after={"status": "published"},
        )
    )
    matching_service.notify_matching_workers_for_job(db, job)
    db.commit()
    db.refresh(job)
    skill = db.get(Skill, job.skill_id)
    return _job_to_dict(job, skill, employer_name=user.full_name)


def cancel_job(db: Session, user: User, job_id: UUID) -> dict:
    _require_employer(db, user)
    job = db.get(Job, job_id)
    if not job:
        raise AppError(404, "NOT_FOUND")
    if job.employer_id != user.id:
        raise AppError(403, "FORBIDDEN")
    if job.status in ("completed", "cancelled", "expired"):
        raise AppError(400, "INVALID_JOB_STATE")

    prev = job.status
    job.status = "cancelled"
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="job.cancelled",
            entity_type="job",
            entity_id=job.id,
            before={"status": prev},
            after={"status": "cancelled"},
        )
    )
    db.commit()
    db.refresh(job)
    skill = db.get(Skill, job.skill_id)
    return _job_to_dict(job, skill, employer_name=user.full_name)


def search_jobs(
    db: Session,
    user: User,
    *,
    skill_param: str | None = None,
    lat: float | None = None,
    lng: float | None = None,
    radius_km: float | None = None,
    work_date: date | None = None,
) -> list[dict]:
    wp = db.get(WorkerProfile, user.id) if user.is_worker else None
    if lat is None and wp:
        lat = wp.lat
    if lng is None and wp:
        lng = wp.lng
    if radius_km is None:
        radius_km = float(wp.max_distance_km) if (wp and wp.max_distance_km) else 10.0

    dialect = db.bind.dialect.name if db.bind else "postgresql"
    has_coords = lat is not None and lng is not None

    if has_coords and dialect == "postgresql":
        dist_col = func.distance_km(lat, lng, Job.lat, Job.lng).label("dist_km")
    else:
        dist_col = None

    stmt = (
        select(Job, Skill, User, dist_col if dist_col is not None else Job.lat)
        .join(Skill, Skill.id == Job.skill_id)
        .join(User, User.id == Job.employer_id)
        .where(Job.status.in_(["published", "partially_filled"]))
    )

    if skill_param:
        if skill_param.isdigit():
            stmt = stmt.where(Job.skill_id == int(skill_param))
        else:
            stmt = stmt.where(Skill.slug == skill_param)

    if work_date:
        stmt = stmt.where(Job.work_date == work_date)

    if has_coords and dialect == "postgresql":
        stmt = stmt.where(func.distance_km(lat, lng, Job.lat, Job.lng) <= radius_km)
        stmt = stmt.order_by(dist_col.asc())
    else:
        stmt = stmt.order_by(Job.work_date.asc(), Job.created_at.desc())

    rows = db.execute(stmt).all()
    items: list[dict] = []
    for job, skill, emp, dist_val in rows:
        if has_coords:
            if dialect == "postgresql":
                d_km = float(dist_val)
            else:
                dlat = math.radians(job.lat - lat)
                dlng = math.radians(job.lng - lng)
                a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat)) * math.cos(math.radians(job.lat)) * math.sin(dlng / 2) ** 2
                d_km = 6371.0 * 2.0 * math.asin(math.sqrt(a))
                if d_km > radius_km:
                    continue
        else:
            d_km = None
        items.append(_job_to_dict(job, skill, dist_km=d_km, employer_name=emp.full_name))

    if has_coords and dialect != "postgresql":
        items.sort(key=lambda x: x["distance_km"] if x["distance_km"] is not None else 1e9)
    return items


def get_job_matches(db: Session, user: User, job_id: UUID) -> list[dict]:
    _require_employer(db, user)
    job = db.get(Job, job_id)
    if not job:
        raise AppError(404, "NOT_FOUND")
    if job.employer_id != user.id:
        raise AppError(403, "FORBIDDEN")
    return matching_service.find_matching_workers(db, job)


def apply_for_job(db: Session, user: User, job_id: UUID, message: str | None = None) -> dict:
    if not user.is_worker:
        raise AppError(403, "ROLE_NOT_ENABLED")
    job = db.get(Job, job_id)
    if not job:
        raise AppError(404, "NOT_FOUND")
    if job.status not in ("published", "partially_filled"):
        raise AppError(400, "INVALID_JOB_STATE")

    existing = db.scalar(
        select(JobApplication).where(
            JobApplication.job_id == job_id,
            JobApplication.worker_id == user.id,
        )
    )
    if existing:
        raise AppError(409, "ALREADY_APPLIED")

    matches = matching_service.find_matching_workers(db, job)
    matched_entry = next((m for m in matches if m["worker_id"] == str(user.id)), None)
    score = matched_entry["match_score"] if matched_entry else None

    app_row = JobApplication(
        job_id=job.id,
        worker_id=user.id,
        status="submitted",
        skill_id=job.skill_id,  # Snapshot skill used at apply time
        match_score=score,
        message=message,
    )
    db.add(app_row)
    db.flush()

    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="application.submitted",
            entity_type="job_application",
            entity_id=app_row.id,
            after={"job_id": str(job.id), "skill_id": job.skill_id, "status": "submitted"},
        )
    )

    notification_service.create_notification(
        db,
        user_id=job.employer_id,
        notif_type="application_received",
        title=f"{user.full_name} ने आवेदन किया",
        body=job.title or job.area,
        entity_type="job",
        entity_id=job.id,
    )

    db.commit()
    db.refresh(app_row)
    return {
        "id": str(app_row.id),
        "job_id": str(app_row.job_id),
        "worker_id": str(app_row.worker_id),
        "skill_id": app_row.skill_id,
        "status": app_row.status,
        "match_score": float(app_row.match_score) if app_row.match_score is not None else None,
        "message": app_row.message,
        "created_at": app_row.created_at.isoformat() if app_row.created_at else None,
    }


def list_job_applications(db: Session, user: User, job_id: UUID) -> list[dict]:
    _require_employer(db, user)
    job = db.get(Job, job_id)
    if not job:
        raise AppError(404, "NOT_FOUND")
    if job.employer_id != user.id:
        raise AppError(403, "FORBIDDEN")

    rows = db.execute(
        select(JobApplication, User, WorkerProfile)
        .join(User, User.id == JobApplication.worker_id)
        .join(WorkerProfile, WorkerProfile.user_id == JobApplication.worker_id)
        .where(JobApplication.job_id == job_id)
        .order_by(JobApplication.created_at.desc())
    ).all()

    return [
        {
            "id": str(app_row.id),
            "job_id": str(app_row.job_id),
            "worker_id": str(app_row.worker_id),
            "worker_name": w_user.full_name,
            "worker_area": wp.area,
            "worker_rating_avg": float(wp.rating_avg or 0),
            "skill_id": app_row.skill_id,
            "status": app_row.status,
            "match_score": float(app_row.match_score) if app_row.match_score is not None else None,
            "message": app_row.message,
            "created_at": app_row.created_at.isoformat() if app_row.created_at else None,
        }
        for app_row, w_user, wp in rows
    ]


def list_my_applications(db: Session, user: User) -> list[dict]:
    if not user.is_worker:
        raise AppError(403, "ROLE_NOT_ENABLED")
    rows = db.execute(
        select(JobApplication, Job, Skill)
        .join(Job, Job.id == JobApplication.job_id)
        .join(Skill, Skill.id == Job.skill_id)
        .where(JobApplication.worker_id == user.id)
        .order_by(JobApplication.created_at.desc())
    ).all()

    return [
        {
            "id": str(app_row.id),
            "job_id": str(job.id),
            "job_title": job.title,
            "job_area": job.area,
            "work_date": job.work_date.isoformat(),
            "offered_wage": float(job.offered_wage) if job.offered_wage is not None else None,
            "skill_name_en": skill.name_en,
            "skill_name_hi": skill.name_hi,
            "skill_name_mr": skill.name_mr,
            "status": app_row.status,
            "created_at": app_row.created_at.isoformat() if app_row.created_at else None,
        }
        for app_row, job, skill in rows
    ]


def withdraw_application(db: Session, user: User, application_id: UUID) -> dict:
    app_row = db.get(JobApplication, application_id)
    if not app_row:
        raise AppError(404, "NOT_FOUND")
    if app_row.worker_id != user.id:
        raise AppError(403, "FORBIDDEN")
    if app_row.status not in ("submitted", "shortlisted"):
        raise AppError(400, "INVALID_APPLICATION_STATE")

    previous_status = app_row.status
    app_row.status = "withdrawn"
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="application.withdrawn",
            entity_type="job_application",
            entity_id=app_row.id,
            before={"status": previous_status},
            after={"status": "withdrawn"},
        )
    )
    db.commit()
    db.refresh(app_row)
    return {"id": str(app_row.id), "status": app_row.status}
