"""Thin HTTP routes for assignments and team approval."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import get_current_user
from app.services import assignment_service, contact_service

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


@router.post("/assignments/{assignment_id}/accept")
def accept_assignment(assignment_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return assignment_service.accept_assignment(db, user, assignment_id)


@router.post("/assignments/{assignment_id}/decline")
def decline_assignment(assignment_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return assignment_service.decline_assignment(db, user, assignment_id)


@router.post("/assignments/{assignment_id}/cancel")
def cancel_assignment(assignment_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return assignment_service.cancel_assignment(db, user, assignment_id)


@router.post("/assignments/{assignment_id}/start")
def start_assignment(assignment_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return assignment_service.start_assignment(db, user, assignment_id)


@router.post("/assignments/{assignment_id}/complete")
def complete_assignment(assignment_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return assignment_service.complete_assignment(db, user, assignment_id)


@router.get("/assignments/{assignment_id}/contacts")
def get_contacts(assignment_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return contact_service.get_contacts(db, user, assignment_id)


@router.get("/assignments/{assignment_id}/agreement")
def get_agreement(assignment_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.services import agreement_service

    return agreement_service.get_agreement_history(db, user, assignment_id)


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
