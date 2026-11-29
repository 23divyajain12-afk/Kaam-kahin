"""Text agent and pending-action endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import get_current_user
from app.services import agent_service

router = APIRouter(prefix="/api", tags=["agent"])


class AgentMessageIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=5000)
    conversation_id: UUID | None = None
    assignment_id: UUID | None = None


@router.post("/agent/message")
async def send_agent_message(
    body: AgentMessageIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response = await agent_service.process_message(
        db,
        user,
        body.message,
        conversation_id=body.conversation_id,
        assignment_id=body.assignment_id,
    )
    return response


@router.get("/actions/{token}")
def get_pending_action(
    token: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return agent_service.read_pending_action(db, user, token)


@router.post("/actions/{token}/confirm")
def confirm_pending_action(
    token: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return agent_service.confirm_pending_action(db, user, token)


@router.post("/actions/{token}/cancel")
def cancel_pending_action(
    token: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return agent_service.cancel_pending_action(db, user, token)
