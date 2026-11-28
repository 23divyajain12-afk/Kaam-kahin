"""Thin HTTP routes for assignments and team approval."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import get_current_user
from app.services import assignment_service

router = APIRouter(prefix="/api", tags=["assignments"])


class AssignmentCreateIn(BaseModel):
    job_id: UUID
    application_ids: list[UUID] | None = None
    team_id: UUID | None = None


@router.post("/assignments", status_code=201)
def create_assignment(body: AssignmentCreateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return assignment_service.create_assignment(db, user, body.job_id, body.application_ids, body.team_id)


@router.get("/assignments/mine")
def list_my_assignments(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"assignments": assignment_service.list_my_assignments(db, user)}


@router.get("/assignments/{assignment_id}")
def get_assignment(assignment_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return assignment_service.get_assignment(db, user, assignment_id)


@router.post("/teams/{team_id}/submit")
def submit_team(team_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.services import team_service

    return team_service.submit_team(db, user, team_id)


@router.post("/teams/{team_id}/approve")
def approve_team(team_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return assignment_service.approve_team(db, user, team_id)


@router.post("/teams/{team_id}/reject")
def reject_team(team_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return assignment_service.reject_team(db, user, team_id)
