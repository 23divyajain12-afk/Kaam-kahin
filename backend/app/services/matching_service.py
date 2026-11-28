"""Deterministic SQL hard filters + weighted ranking using distance_km."""

from __future__ import annotations

import math
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Assignment,
    AssignmentMember,
    Job,
    Notification,
    Skill,
    User,
    WorkerAvailability,
    WorkerProfile,
    WorkerSkill,
)
from app.services import notification_service


def _compute_score(
    *,
    is_primary: bool,
    dist_km: float | None,
    max_dist_km: int,
    worker_years: float,
    min_exp: float,
    preferred_wage: float | None,
    offered_wage: float | None,
    rating_avg: float,
    rating_count: int,
) -> float:
    skill_fit = 1.0 if is_primary else 0.8
    if dist_km is None:
        proximity = 0.7
    else:
        proximity = max(0.0, 1.0 - dist_km / max(float(max_dist_km or 10), 1.0))

    if min_exp > 0:
        experience_fit = min(1.0, worker_years / min_exp)
    else:
        experience_fit = min(1.0, 0.5 + worker_years / 10.0)

    if preferred_wage is None or offered_wage is None or offered_wage >= preferred_wage:
        wage_fit = 1.0
    elif preferred_wage > 0:
        wage_fit = max(0.0, offered_wage / preferred_wage)
    else:
        wage_fit = 1.0

    reputation = (rating_avg / 5.0) if rating_count > 0 else 0.7

    score = (
        0.35 * skill_fit
        + 0.25 * proximity
        + 0.15 * experience_fit
        + 0.15 * wage_fit
        + 0.10 * reputation
    )
    return round(score * 100.0, 2)


def _worker_is_available_for_job(db: Session, worker_id: UUID, job: Job) -> bool:
    # Check existing active assignments on the same work_date
    busy_assignment = db.scalar(
        select(Assignment.id)
        .join(AssignmentMember, AssignmentMember.assignment_id == Assignment.id)
        .join(Job, Job.id == Assignment.job_id)
        .where(
            AssignmentMember.worker_id == worker_id,
            Job.work_date == job.work_date,
            Assignment.status.notin_(["completed", "cancelled"]),
        )
    )
    if busy_assignment:
        return False

    # Check worker_availability if rows exist
    slots = db.scalars(
        select(WorkerAvailability).where(WorkerAvailability.worker_id == worker_id)
    ).all()
    if not slots or not job.start_time or not job.end_time:
        return True

    job_weekday = job.work_date.weekday()
    for slot in slots:
        day_match = (slot.on_date == job.work_date) or (slot.on_date is None and slot.weekday == job_weekday)
        if day_match and slot.start_time <= job.start_time and slot.end_time >= job.end_time:
            return True
    return False


def find_matching_workers(db: Session, job: Job) -> list[dict]:
    """Find eligible workers for a job, scored and sorted descending."""
    dialect = db.bind.dialect.name if db.bind else "postgresql"

    if dialect == "postgresql":
        dist_expr = func.distance_km(
            WorkerProfile.lat, WorkerProfile.lng, job.lat, job.lng
        ).label("dist_km")
    else:
        dist_expr = None

    stmt = (
        select(User, WorkerProfile, WorkerSkill, dist_expr if dist_expr is not None else WorkerProfile.lat)
        .join(WorkerProfile, WorkerProfile.user_id == User.id)
        .join(WorkerSkill, WorkerSkill.worker_id == WorkerProfile.user_id)
        .where(
            User.status == "active",
            User.is_worker.is_(True),
            WorkerProfile.availability_status == "available",
            WorkerSkill.skill_id == job.skill_id,
        )
    )

    if dialect == "postgresql":
        stmt = stmt.where(
            (WorkerProfile.lat.is_(None))
            | (func.distance_km(WorkerProfile.lat, WorkerProfile.lng, job.lat, job.lng) <= func.coalesce(WorkerProfile.max_distance_km, 10))
        )

    rows = db.execute(stmt).all()
    results: list[dict] = []

    for user, wp, ws, dist_val in rows:
        if dialect == "postgresql":
            dist_km = float(dist_val) if (wp.lat is not None and wp.lng is not None and dist_val is not None) else None
        else:
            if wp.lat is not None and wp.lng is not None:
                dlat = math.radians(job.lat - wp.lat)
                dlng = math.radians(job.lng - wp.lng)
                a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(wp.lat)) * math.cos(math.radians(job.lat)) * math.sin(dlng / 2) ** 2
                dist_km = 6371.0 * 2.0 * math.asin(math.sqrt(a))
                if dist_km > (wp.max_distance_km or 10):
                    continue
            else:
                dist_km = None

        if not _worker_is_available_for_job(db, user.id, job):
            continue

        score = _compute_score(
            is_primary=ws.is_primary,
            dist_km=dist_km,
            max_dist_km=wp.max_distance_km or 10,
            worker_years=float(ws.years or wp.experience_years or 0),
            min_exp=float(job.min_experience_years or 0),
            preferred_wage=float(wp.preferred_wage) if wp.preferred_wage is not None else None,
            offered_wage=float(job.offered_wage) if job.offered_wage is not None else None,
            rating_avg=float(wp.rating_avg or 0),
            rating_count=wp.rating_count or 0,
        )

        results.append(
            {
                "worker_id": str(user.id),
                "full_name": user.full_name,
                "area": wp.area,
                "city": wp.city,
                "experience_years": float(ws.years or wp.experience_years or 0),
                "preferred_wage": float(wp.preferred_wage) if wp.preferred_wage is not None else None,
                "distance_km": round(dist_km, 2) if dist_km is not None else None,
                "rating_avg": float(wp.rating_avg or 0),
                "rating_count": wp.rating_count or 0,
                "match_score": score,
            }
        )

    results.sort(key=lambda r: r["match_score"], reverse=True)
    return results


def notify_matching_workers_for_job(db: Session, job: Job) -> int:
    skill = db.get(Skill, job.skill_id)
    skill_name = skill.name_hi if skill else ""
    matches = find_matching_workers(db, job)
    count = 0
    for m in matches:
        wid = UUID(m["worker_id"])
        already = db.scalar(
            select(Notification.id).where(
                Notification.user_id == wid,
                Notification.entity_type == "job",
                Notification.entity_id == job.id,
            )
        )
        if already:
            continue
        notification_service.create_notification(
            db,
            user_id=wid,
            notif_type="job_match",
            title=f"नया काम: {job.title or skill_name}",
            body=f"{job.area or ''} · ₹{int(job.offered_wage or 0)}" if job.offered_wage else job.area,
            entity_type="job",
            entity_id=job.id,
        )
        count += 1
    return count


def rematch_worker_for_open_jobs(db: Session, user: User) -> int:
    """Re-run matching when a worker changes skills and notify on new matches."""
    open_jobs = db.scalars(
        select(Job).where(Job.status.in_(["published", "partially_filled"]))
    ).all()
    notified = 0
    for job in open_jobs:
        matches = find_matching_workers(db, job)
        if any(m["worker_id"] == str(user.id) for m in matches):
            already = db.scalar(
                select(Notification.id).where(
                    Notification.user_id == user.id,
                    Notification.entity_type == "job",
                    Notification.entity_id == job.id,
                )
            )
            if not already:
                skill = db.get(Skill, job.skill_id)
                skill_name = skill.name_hi if skill else ""
                notification_service.create_notification(
                    db,
                    user_id=user.id,
                    notif_type="job_match",
                    title=f"नया काम: {job.title or skill_name}",
                    body=f"{job.area or ''} · ₹{int(job.offered_wage or 0)}" if job.offered_wage else job.area,
                    entity_type="job",
                    entity_id=job.id,
                )
                notified += 1
    return notified
