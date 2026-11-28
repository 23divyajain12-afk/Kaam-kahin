"""Profile, skills, and location routes."""

from __future__ import annotations

from datetime import date
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import get_current_user
from app.services import location_service, profile_service

router = APIRouter(prefix="/api", tags=["profiles"])


class AvailabilitySlotIn(BaseModel):
    weekday: int | None = None
    on_date: date | None = None
    start_time: str
    end_time: str


class WorkerProfileUpdate(BaseModel):
    full_name: str | None = None
    language: str | None = None
    experience_years: float | None = None
    preferred_wage: float | None = None
    preferred_wage_type: str | None = None
    max_distance_km: int | None = None
    open_to_teams: bool | None = None
    languages: list[str] | None = None
    lat: float | None = None
    lng: float | None = None
    area: str | None = None
    city: str | None = None
    address_text: str | None = None
    availability_status: str | None = None
    availability: list[AvailabilitySlotIn] | None = None


class SkillItemIn(BaseModel):
    skill_id: int
    custom_label: str | None = None
    years: float = 0
    is_primary: bool = False


class SkillPatchIn(BaseModel):
    custom_label: str | None = None
    years: float | None = None
    is_primary: bool | None = None


class EmployerProfileUpdate(BaseModel):
    full_name: str | None = None
    language: str | None = None
    business_name: str | None = None
    employer_type: str | None = None
    lat: float | None = None
    lng: float | None = None
    area: str | None = None
    city: str | None = None
    address_text: str | None = None


class ReverseLocationIn(BaseModel):
    lat: float
    lng: float


# ========== Skills catalog ==========

@router.get("/skills")
def get_skills(db: Session = Depends(get_db)):
    skills = profile_service.list_skills(db)
    return {
        "skills": [
            {
                "id": s.id,
                "slug": s.slug,
                "name_en": s.name_en,
                "name_hi": s.name_hi,
                "name_mr": s.name_mr,
                "icon": s.icon,
            }
            for s in skills
        ]
    }


# ========== Worker profile & skills ==========

@router.get("/workers/profile")
def get_my_worker_profile(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return profile_service.get_worker_profile(db, user)


@router.put("/workers/profile")
def update_my_worker_profile(
    body: WorkerProfileUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return profile_service.update_worker_profile(db, user, body.model_dump(exclude_unset=True))


@router.get("/workers/skills")
def get_my_skills(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {"skills": profile_service.get_worker_skills(db, user)}


@router.put("/workers/skills")
def replace_my_skills(
    body: list[SkillItemIn],
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items = [item.model_dump() for item in body]
    return {"skills": profile_service.replace_worker_skills(db, user, items)}


@router.patch("/workers/skills/{skill_id}")
def patch_my_skill(
    skill_id: int,
    body: SkillPatchIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {"skills": profile_service.update_worker_skill(db, user, skill_id, body.model_dump(exclude_unset=True))}


@router.delete("/workers/skills/{skill_id}")
def delete_my_skill(
    skill_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {"skills": profile_service.delete_worker_skill(db, user, skill_id)}


@router.get("/workers/{worker_id}")
def get_public_worker(worker_id: UUID, db: Session = Depends(get_db)):
    return profile_service.get_public_worker(db, worker_id)


# ========== Employer profile ==========

@router.get("/employers/profile")
def get_my_employer_profile(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return profile_service.get_employer_profile(db, user)


@router.put("/employers/profile")
def update_my_employer_profile(
    body: EmployerProfileUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return profile_service.update_employer_profile(db, user, body.model_dump(exclude_unset=True))


@router.get("/employers/{employer_id}")
def get_public_employer(employer_id: UUID, db: Session = Depends(get_db)):
    return profile_service.get_public_employer(db, employer_id)


# ========== Location ==========

@router.post("/location/reverse")
async def reverse_location(body: ReverseLocationIn):
    return await location_service.reverse_geocode(body.lat, body.lng)


@router.get("/location/search")
async def search_location(q: str = Query(default="")):
    results = await location_service.search_locations(q)
    return {"results": results}
