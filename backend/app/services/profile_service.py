"""Profile and skill management business rules."""

from __future__ import annotations

from datetime import time as dt_time
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import (
    AuditLog,
    EmployerProfile,
    Skill,
    User,
    WorkerAvailability,
    WorkerProfile,
    WorkerSkill,
)


def list_skills(db: Session) -> list[Skill]:
    return list(db.scalars(select(Skill).order_by(Skill.id)).all())


def _worker_skills_snapshot(db: Session, worker_id: UUID) -> list[dict]:
    rows = db.execute(
        select(WorkerSkill, Skill)
        .join(Skill, WorkerSkill.skill_id == Skill.id)
        .where(WorkerSkill.worker_id == worker_id)
        .order_by(WorkerSkill.is_primary.desc(), WorkerSkill.added_at.asc())
    ).all()
    return [
        {
            "skill_id": ws.skill_id,
            "slug": s.slug,
            "name_en": s.name_en,
            "name_hi": s.name_hi,
            "name_mr": s.name_mr,
            "icon": s.icon,
            "custom_label": ws.custom_label,
            "years": float(ws.years or 0),
            "is_primary": ws.is_primary,
        }
        for ws, s in rows
    ]


def get_worker_profile(db: Session, user: User) -> dict:
    if not user.is_worker:
        raise AppError(403, "ROLE_NOT_ENABLED")
    profile = db.get(WorkerProfile, user.id)
    if not profile:
        profile = WorkerProfile(user_id=user.id, languages=[user.language])
        db.add(profile)
        db.commit()
        db.refresh(profile)

    avail = db.scalars(
        select(WorkerAvailability).where(WorkerAvailability.worker_id == user.id)
    ).all()

    return {
        "user_id": str(user.id),
        "full_name": user.full_name,
        "language": user.language,
        "experience_years": float(profile.experience_years or 0),
        "preferred_wage": float(profile.preferred_wage) if profile.preferred_wage is not None else None,
        "preferred_wage_type": profile.preferred_wage_type,
        "max_distance_km": profile.max_distance_km,
        "open_to_teams": profile.open_to_teams,
        "languages": profile.languages or [],
        "lat": profile.lat,
        "lng": profile.lng,
        "area": profile.area,
        "city": profile.city,
        "address_text": profile.address_text,
        "availability_status": profile.availability_status,
        "rating_avg": float(profile.rating_avg or 0),
        "rating_count": profile.rating_count or 0,
        "skills": _worker_skills_snapshot(db, user.id),
        "availability": [
            {
                "id": str(a.id),
                "weekday": a.weekday,
                "on_date": a.on_date.isoformat() if a.on_date else None,
                "start_time": a.start_time.strftime("%H:%M"),
                "end_time": a.end_time.strftime("%H:%M"),
            }
            for a in avail
        ],
    }


def update_worker_profile(db: Session, user: User, data: dict) -> dict:
    if not user.is_worker:
        raise AppError(403, "ROLE_NOT_ENABLED")
    profile = db.get(WorkerProfile, user.id)
    if not profile:
        profile = WorkerProfile(user_id=user.id)
        db.add(profile)

    if "full_name" in data and data["full_name"] is not None:
        user.full_name = data["full_name"].strip()
    if "language" in data and data["language"] in ("hi", "mr", "en"):
        user.language = data["language"]

    scalar_fields = [
        "experience_years",
        "preferred_wage",
        "preferred_wage_type",
        "max_distance_km",
        "open_to_teams",
        "languages",
        "lat",
        "lng",
        "area",
        "city",
        "address_text",
        "availability_status",
    ]
    for field in scalar_fields:
        if field in data and data[field] is not None:
            setattr(profile, field, data[field])

    if "availability" in data and data["availability"] is not None:
        db.execute(delete(WorkerAvailability).where(WorkerAvailability.worker_id == user.id))
        for slot in data["availability"]:
            st = dt_time.fromisoformat(slot["start_time"])
            et = dt_time.fromisoformat(slot["end_time"])
            db.add(
                WorkerAvailability(
                    worker_id=user.id,
                    weekday=slot.get("weekday"),
                    on_date=slot.get("on_date"),
                    start_time=st,
                    end_time=et,
                )
            )

    db.commit()
    return get_worker_profile(db, user)


def get_worker_skills(db: Session, user: User) -> list[dict]:
    if not user.is_worker:
        raise AppError(403, "ROLE_NOT_ENABLED")
    return _worker_skills_snapshot(db, user.id)


def replace_worker_skills(db: Session, user: User, items: list[dict]) -> list[dict]:
    if not user.is_worker:
        raise AppError(403, "ROLE_NOT_ENABLED")
    if not items:
        raise AppError(400, "LAST_SKILL_CANNOT_BE_REMOVED")

    valid_ids = {s.id for s in db.scalars(select(Skill)).all()}
    for item in items:
        if item["skill_id"] not in valid_ids:
            raise AppError(422, "INVALID_SKILL", details={"skill_id": item["skill_id"]})

    before = _worker_skills_snapshot(db, user.id)

    db.execute(delete(WorkerSkill).where(WorkerSkill.worker_id == user.id))
    db.flush()

    seen_primary = False
    for idx, item in enumerate(items):
        is_prim = bool(item.get("is_primary", False))
        if is_prim and seen_primary:
            is_prim = False
        if is_prim:
            seen_primary = True
        # If none explicitly primary, make the first one primary
        if idx == len(items) - 1 and not seen_primary:
            pass
        db.add(
            WorkerSkill(
                worker_id=user.id,
                skill_id=item["skill_id"],
                custom_label=item.get("custom_label"),
                years=item.get("years", 0),
                is_primary=is_prim,
            )
        )
    db.flush()
    after = _worker_skills_snapshot(db, user.id)

    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="worker_skills.replaced",
            entity_type="worker_profile",
            entity_id=user.id,
            before={"skills": before},
            after={"skills": after},
        )
    )
    from app.services.matching_service import rematch_worker_for_open_jobs
    rematch_worker_for_open_jobs(db, user)
    db.commit()
    return after


def update_worker_skill(db: Session, user: User, skill_id: int, data: dict) -> list[dict]:
    if not user.is_worker:
        raise AppError(403, "ROLE_NOT_ENABLED")
    ws = db.get(WorkerSkill, (user.id, skill_id))
    if not ws:
        raise AppError(404, "NOT_FOUND")

    before = _worker_skills_snapshot(db, user.id)

    if data.get("is_primary") is True:
        existing_prim = db.scalars(
            select(WorkerSkill).where(
                WorkerSkill.worker_id == user.id,
                WorkerSkill.is_primary.is_(True),
            )
        ).all()
        for other in existing_prim:
            if other.skill_id != skill_id:
                other.is_primary = False
        db.flush()
        ws.is_primary = True
    elif data.get("is_primary") is False:
        ws.is_primary = False

    if "years" in data and data["years"] is not None:
        ws.years = data["years"]
    if "custom_label" in data:
        ws.custom_label = data["custom_label"]

    db.flush()
    after = _worker_skills_snapshot(db, user.id)

    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="worker_skills.updated",
            entity_type="worker_profile",
            entity_id=user.id,
            before={"skills": before},
            after={"skills": after},
        )
    )
    from app.services.matching_service import rematch_worker_for_open_jobs
    rematch_worker_for_open_jobs(db, user)
    db.commit()
    return after


def delete_worker_skill(db: Session, user: User, skill_id: int) -> list[dict]:
    if not user.is_worker:
        raise AppError(403, "ROLE_NOT_ENABLED")
    current = db.scalars(
        select(WorkerSkill).where(WorkerSkill.worker_id == user.id)
    ).all()
    if not any(ws.skill_id == skill_id for ws in current):
        raise AppError(404, "NOT_FOUND")
    if len(current) <= 1:
        raise AppError(400, "LAST_SKILL_CANNOT_BE_REMOVED")

    before = _worker_skills_snapshot(db, user.id)
    db.execute(
        delete(WorkerSkill).where(
            WorkerSkill.worker_id == user.id,
            WorkerSkill.skill_id == skill_id,
        )
    )
    db.flush()
    after = _worker_skills_snapshot(db, user.id)

    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="worker_skills.deleted",
            entity_type="worker_profile",
            entity_id=user.id,
            before={"skills": before},
            after={"skills": after},
        )
    )
    from app.services.matching_service import rematch_worker_for_open_jobs
    rematch_worker_for_open_jobs(db, user)
    db.commit()
    return after


def get_public_worker(db: Session, worker_id: UUID) -> dict:
    user = db.get(User, worker_id)
    profile = db.get(WorkerProfile, worker_id)
    if not user or not profile or not user.is_worker or user.status != "active":
        raise AppError(404, "NOT_FOUND")
    # Never return mobile or address_text on public view
    return {
        "id": str(user.id),
        "full_name": user.full_name,
        "experience_years": float(profile.experience_years or 0),
        "preferred_wage": float(profile.preferred_wage) if profile.preferred_wage is not None else None,
        "preferred_wage_type": profile.preferred_wage_type,
        "area": profile.area,
        "city": profile.city,
        "availability_status": profile.availability_status,
        "rating_avg": float(profile.rating_avg or 0),
        "rating_count": profile.rating_count or 0,
        "skills": _worker_skills_snapshot(db, user.id),
    }


def get_employer_profile(db: Session, user: User) -> dict:
    if not user.is_employer:
        raise AppError(403, "ROLE_NOT_ENABLED")
    profile = db.get(EmployerProfile, user.id)
    if not profile:
        profile = EmployerProfile(user_id=user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)

    return {
        "user_id": str(user.id),
        "full_name": user.full_name,
        "language": user.language,
        "business_name": profile.business_name,
        "employer_type": profile.employer_type,
        "lat": profile.lat,
        "lng": profile.lng,
        "area": profile.area,
        "city": profile.city,
        "address_text": profile.address_text,
        "rating_avg": float(profile.rating_avg or 0),
        "rating_count": profile.rating_count or 0,
    }


def update_employer_profile(db: Session, user: User, data: dict) -> dict:
    if not user.is_employer:
        raise AppError(403, "ROLE_NOT_ENABLED")
    profile = db.get(EmployerProfile, user.id)
    if not profile:
        profile = EmployerProfile(user_id=user.id)
        db.add(profile)

    if "full_name" in data and data["full_name"] is not None:
        user.full_name = data["full_name"].strip()
    if "language" in data and data["language"] in ("hi", "mr", "en"):
        user.language = data["language"]

    for field in ("business_name", "employer_type", "lat", "lng", "area", "city", "address_text"):
        if field in data and data[field] is not None:
            setattr(profile, field, data[field])

    db.commit()
    return get_employer_profile(db, user)


def get_public_employer(db: Session, employer_id: UUID) -> dict:
    user = db.get(User, employer_id)
    profile = db.get(EmployerProfile, employer_id)
    if not user or not profile or not user.is_employer or user.status != "active":
        raise AppError(404, "NOT_FOUND")
    # Never return mobile or address_text on public view
    return {
        "id": str(user.id),
        "full_name": user.full_name,
        "business_name": profile.business_name,
        "employer_type": profile.employer_type,
        "area": profile.area,
        "city": profile.city,
        "rating_avg": float(profile.rating_avg or 0),
        "rating_count": profile.rating_count or 0,
    }
