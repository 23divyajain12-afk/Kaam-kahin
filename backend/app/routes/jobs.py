"""Jobs, search, matching, and applications routes."""

from __future__ import annotations

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import get_current_user
from app.services import job_service

router = APIRouter(prefix="/api", tags=["jobs"])


class JobCreateIn(BaseModel):
    skill_id: int
    title: str | None = None
    description: str | None = None
    workers_required: int
    work_date: date
    end_date: date | None = None
    start_time: str | None = None
    end_time: str | None = None
    offered_wage: float | None = None
    wage_type: str | None = "per_day"
    payment_basis: str | None = "per_worker"
    min_experience_years: float = 0
    lat: float
    lng: float
    area: str | None = None
    city: str | None = None
    address_text: str | None = None


class JobPatchIn(BaseModel):
    skill_id: int | None = None
    title: str | None = None
    description: str | None = None
    workers_required: int | None = None
    work_date: date | None = None
    end_date: date | None = None
    start_time: str | None = None
    end_time: str | None = None
    offered_wage: float | None = None
    wage_type: str | None = None
    payment_basis: str | None = None
    min_experience_years: float | None = None
    lat: float | None = None
    lng: float | None = None
    area: str | None = None
    city: str | None = None
    address_text: str | None = None


class ApplyIn(BaseModel):
    message: str | None = None


# Static / search routes before /{job_id}
@router.get("/jobs/search")
def search_jobs(
    skill: str | None = Query(default=None),
    lat: float | None = Query(default=None),
    lng: float | None = Query(default=None),
    radius_km: float | None = Query(default=None),
    date: date | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {
        "jobs": job_service.search_jobs(
            db,
            user,
            skill_param=skill,
            lat=lat,
            lng=lng,
            radius_km=radius_km,
            work_date=date,
        )
    }


@router.get("/jobs")
def list_my_jobs(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {"jobs": job_service.list_employer_jobs(db, user)}


@router.post("/jobs", status_code=201)
def create_job(
    body: JobCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return job_service.create_draft(db, user, body.model_dump())


@router.get("/jobs/{job_id}")
def get_job(
    job_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return job_service.get_job(db, user, job_id)


@router.patch("/jobs/{job_id}")
def patch_job(
    job_id: UUID,
    body: JobPatchIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return job_service.update_draft(db, user, job_id, body.model_dump(exclude_unset=True))


@router.post("/jobs/{job_id}/publish")
def publish_job(
    job_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return job_service.publish_job(db, user, job_id)


@router.post("/jobs/{job_id}/cancel")
def cancel_job(
    job_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return job_service.cancel_job(db, user, job_id)


@router.get("/jobs/{job_id}/matches")
def get_job_matches(
    job_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {"matches": job_service.get_job_matches(db, user, job_id)}


@router.post("/jobs/{job_id}/applications", status_code=201)
def apply_for_job(
    job_id: UUID,
    body: ApplyIn | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return job_service.apply_for_job(db, user, job_id, message=body.message if body else None)


@router.get("/jobs/{job_id}/applications")
def list_job_applications(
    job_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {"applications": job_service.list_job_applications(db, user, job_id)}


@router.get("/applications/mine")
def list_my_applications(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {"applications": job_service.list_my_applications(db, user)}


@router.post("/applications/{application_id}/withdraw")
def withdraw_application(
    application_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return job_service.withdraw_application(db, user, application_id)
