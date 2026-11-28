"""Thin HTTP routes for teams and invitations."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import get_current_user
from app.services import team_service

router = APIRouter(prefix="/api", tags=["teams"])


class TeamCreateIn(BaseModel):
    job_id: UUID
    target_size: int


class InvitationCreateIn(BaseModel):
    worker_id: UUID


class InvitationRespondIn(BaseModel):
    decision: str


@router.post("/teams", status_code=201)
def create_team(body: TeamCreateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return team_service.create_team(db, user, body.job_id, body.target_size)


@router.get("/teams/mine")
def get_my_teams(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"teams": team_service.get_my_teams(db, user)}


@router.get("/team-invitations/mine")
def get_my_invitations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"invitations": team_service.get_my_invitations(db, user)}


@router.get("/jobs/{job_id}/teams")
def get_job_teams(job_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"teams": team_service.get_job_teams(db, user, job_id)}


@router.get("/teams/{team_id}")
def get_team(team_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return team_service.get_team(db, user, team_id)


@router.get("/teams/{team_id}/suggestions")
def get_team_suggestions(team_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"suggestions": team_service.get_suggestions(db, user, team_id)}


@router.post("/teams/{team_id}/invite", status_code=201)
def invite_worker(team_id: UUID, body: InvitationCreateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return team_service.invite_worker(db, user, team_id, body.worker_id)


@router.post("/team-invitations/{invitation_id}/respond")
def respond_to_invitation(invitation_id: UUID, body: InvitationRespondIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return team_service.respond_to_invitation(db, user, invitation_id, body.decision)


@router.post("/team-invitations/{invitation_id}/cancel")
def cancel_invitation(invitation_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return team_service.cancel_invitation(db, user, invitation_id)
