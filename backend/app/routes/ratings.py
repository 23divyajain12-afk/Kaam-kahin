"""Rating creation, editing, reporting, and public summaries."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.errors import AppError
from app.models import User
from app.security import get_current_user
from app.services import rating_service

router = APIRouter(prefix="/api", tags=["ratings"])


class RatingCreateIn(BaseModel):
    assignment_id: UUID
    reviewee_id: UUID
    overall: int = Field(ge=1, le=5)
    categories: dict[str, bool] = Field(default_factory=dict)
    comment: str | None = Field(default=None, max_length=1000)


class RatingPatchIn(BaseModel):
    overall: int | None = Field(default=None, ge=1, le=5)
    categories: dict[str, bool] | None = None
    comment: str | None = Field(default=None, max_length=1000)


class RatingReportIn(BaseModel):
    description: str | None = Field(default=None, max_length=1000)


@router.post("/ratings", status_code=201)
def create_rating(
    body: RatingCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return rating_service.create_rating(
        db,
        user,
        assignment_id=body.assignment_id,
        reviewee_id=body.reviewee_id,
        overall=body.overall,
        categories=body.categories,
        comment=body.comment,
    )


@router.patch("/ratings/{rating_id}")
def edit_rating(
    rating_id: UUID,
    body: RatingPatchIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    updates = body.model_dump(exclude_unset=True)
    if not updates:
        raise AppError(422, "INVALID_RATING")
    return rating_service.edit_rating(db, user, rating_id, updates)


@router.post("/ratings/{rating_id}/report", status_code=201)
def report_rating(
    rating_id: UUID,
    body: RatingReportIn | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return rating_service.report_rating(db, user, rating_id, body.description if body else None)


@router.get("/users/{user_id}/ratings")
def get_user_ratings(
    user_id: UUID,
    role: Literal["worker", "employer"] | None = None,
    db: Session = Depends(get_db),
):
    return rating_service.get_user_ratings(db, user_id, role)
