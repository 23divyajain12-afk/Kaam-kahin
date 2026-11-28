"""Thin HTTP routes for agreement proposals and confirmations."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import get_current_user
from app.services import agreement_service

router = APIRouter(prefix="/api/agreements", tags=["agreements"])


class ProposalCreateIn(BaseModel):
    assignment_id: UUID
    amount: Decimal = Field(gt=0)
    wage_type: str
    payment_basis: str
    unit_label: str | None = None


class ProposalConfirmIn(BaseModel):
    amount: Decimal = Field(gt=0)
    payment_basis: str


class CounterIn(BaseModel):
    amount: Decimal = Field(gt=0)
    wage_type: str
    payment_basis: str
    unit_label: str | None = None


class ProposalRejectIn(BaseModel):
    counter: CounterIn | None = None


@router.post("/propose", status_code=201)
def propose(
    body: ProposalCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return agreement_service.propose(
        db,
        user,
        assignment_id=body.assignment_id,
        amount=body.amount,
        wage_type=body.wage_type,
        payment_basis=body.payment_basis,
        unit_label=body.unit_label,
    )


@router.post("/{proposal_id}/confirm")
def confirm(
    proposal_id: UUID,
    body: ProposalConfirmIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return agreement_service.confirm(
        db,
        user,
        proposal_id,
        amount=body.amount,
        payment_basis=body.payment_basis,
    )


@router.post("/{proposal_id}/reject")
def reject(
    proposal_id: UUID,
    body: ProposalRejectIn | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return agreement_service.reject(
        db,
        user,
        proposal_id,
        counter=body.counter.model_dump() if body and body.counter else None,
    )
