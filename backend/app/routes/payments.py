"""Payment claims independent from agreement status."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import get_current_user
from app.services import payment_service

router = APIRouter(prefix="/api", tags=["payments"])


class PaymentCreateIn(BaseModel):
    payee_id: UUID
    amount: Decimal = Field(gt=0)
    note: str | None = Field(default=None, max_length=500)


class PaymentDisputeIn(BaseModel):
    note: str | None = Field(default=None, max_length=1000)


@router.get("/assignments/{assignment_id}/payments")
def list_payments(
    assignment_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return payment_service.list_payments(db, user, assignment_id)


@router.post("/assignments/{assignment_id}/payments", status_code=201)
def create_payment(
    assignment_id: UUID,
    body: PaymentCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return payment_service.create_payment(
        db,
        user,
        assignment_id,
        payee_id=body.payee_id,
        amount=body.amount,
        note=body.note,
    )


@router.post("/payments/{payment_id}/confirm")
def confirm_payment(
    payment_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return payment_service.confirm_payment(db, user, payment_id)


@router.post("/payments/{payment_id}/dispute")
def dispute_payment(
    payment_id: UUID,
    body: PaymentDisputeIn | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return payment_service.dispute_payment(db, user, payment_id, body.note if body else None)
