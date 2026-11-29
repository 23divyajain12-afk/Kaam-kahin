"""Assignment complaint routes."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import get_current_user
from app.services import complaint_service

router = APIRouter(prefix="/api/complaints", tags=["complaints"])


class ComplaintCreateIn(BaseModel):
    assignment_id: UUID
    category: str
    description: str = Field(min_length=1, max_length=1000)
    against_user: UUID | None = None


@router.post("", status_code=201)
def create_complaint(
    body: ComplaintCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return complaint_service.create_complaint(
        db,
        user,
        assignment_id=body.assignment_id,
        category=body.category,
        description=body.description,
        against_user=body.against_user,
    )
