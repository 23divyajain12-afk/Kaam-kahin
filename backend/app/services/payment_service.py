"""Minimal payment claims, separate from price agreements."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import Assignment, AssignmentMember, AuditLog, Job, Payment, User
from app.services import notification_service


def _is_accepted_worker(db: Session, assignment_id: UUID, user_id: UUID) -> bool:
    member = db.get(AssignmentMember, (assignment_id, user_id))
    return member is not None and member.accepted_at is not None


def _is_party(db: Session, assignment: Assignment, user: User) -> bool:
    return (
        (user.is_employer and assignment.employer_id == user.id)
        or (user.is_worker and _is_accepted_worker(db, assignment.id, user.id))
    )


def _payment_to_dict(db: Session, payment: Payment) -> dict:
    payer = db.get(User, payment.payer_id)
    payee = db.get(User, payment.payee_id)
    return {
        "id": str(payment.id),
        "assignment_id": str(payment.assignment_id),
        "payer_id": str(payment.payer_id),
        "payer_name": payer.full_name if payer else None,
        "payee_id": str(payment.payee_id),
        "payee_name": payee.full_name if payee else None,
        "amount": float(payment.amount),
        "status": payment.status,
        "claimed_at": payment.claimed_at.isoformat() if payment.claimed_at else None,
        "confirmed_at": payment.confirmed_at.isoformat() if payment.confirmed_at else None,
        "note": payment.note,
        "created_at": payment.created_at.isoformat() if payment.created_at else None,
    }


def list_payments(db: Session, user: User, assignment_id: UUID) -> dict:
    assignment = db.get(Assignment, assignment_id)
    if assignment is None:
        raise AppError(404, "NOT_FOUND")
    if not _is_party(db, assignment, user):
        raise AppError(403, "FORBIDDEN")
    payments = db.scalars(
        select(Payment)
        .where(Payment.assignment_id == assignment.id)
        .order_by(Payment.created_at.desc())
    ).all()
    return {"payments": [_payment_to_dict(db, payment) for payment in payments]}


def create_payment(
    db: Session,
    user: User,
    assignment_id: UUID,
    *,
    payee_id: UUID,
    amount: Decimal,
    note: str | None,
) -> dict:
    assignment = db.scalar(
        select(Assignment).where(Assignment.id == assignment_id).with_for_update()
    )
    if assignment is None:
        raise AppError(404, "NOT_FOUND")
    if assignment.status not in ("assigned", "in_progress", "completed"):
        raise AppError(400, "INVALID_ASSIGNMENT_STATE")
    if not _is_party(db, assignment, user):
        raise AppError(403, "FORBIDDEN")
    payee = db.get(User, payee_id)
    if user.id == payee_id or payee is None or not _is_party(db, assignment, payee):
        raise AppError(422, "INVALID_PAYMENT_PARTY")
    if user.is_employer and assignment.employer_id == user.id:
        if not _is_accepted_worker(db, assignment.id, payee_id):
            raise AppError(422, "INVALID_PAYMENT_PARTY")
    elif not user.is_worker or not _is_accepted_worker(db, assignment.id, user.id) or payee_id != assignment.employer_id:
        raise AppError(422, "INVALID_PAYMENT_PARTY")
    if amount <= 0:
        raise AppError(422, "INVALID_PAYMENT")

    payment = Payment(
        assignment_id=assignment.id,
        payer_id=user.id,
        payee_id=payee_id,
        amount=amount,
        status="paid_claimed",
        claimed_at=datetime.now(timezone.utc),
        note=note.strip() or None if note else None,
    )
    db.add(payment)
    db.flush()
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="payment.status.paid_claimed",
            entity_type="payment",
            entity_id=payment.id,
            before={"status": "due"},
            after={"status": payment.status, "amount": str(amount), "payee_id": str(payee_id)},
        )
    )
    job = db.get(Job, assignment.job_id)
    notification_service.create_notification(
        db,
        user_id=payee_id,
        notif_type="payment_claimed",
        title="भुगतान दर्ज किया गया",
        body=f"{job.title if job else 'काम'} · ₹{amount}",
        entity_type="payment",
        entity_id=payment.id,
    )
    db.commit()
    db.refresh(payment)
    return _payment_to_dict(db, payment)


def confirm_payment(db: Session, user: User, payment_id: UUID) -> dict:
    payment = db.scalar(select(Payment).where(Payment.id == payment_id).with_for_update())
    if payment is None:
        raise AppError(404, "NOT_FOUND")
    if payment.payee_id != user.id:
        raise AppError(403, "FORBIDDEN")
    if payment.status != "paid_claimed":
        raise AppError(400, "INVALID_PAYMENT_STATE")
    previous = payment.status
    payment.status = "paid_confirmed"
    payment.confirmed_at = datetime.now(timezone.utc)
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="payment.status.paid_confirmed",
            entity_type="payment",
            entity_id=payment.id,
            before={"status": previous},
            after={"status": payment.status, "confirmed_at": payment.confirmed_at.isoformat()},
        )
    )
    notification_service.create_notification(
        db,
        user_id=payment.payer_id,
        notif_type="payment_confirmed",
        title="भुगतान मिलने की पुष्टि",
        body=f"₹{payment.amount}",
        entity_type="payment",
        entity_id=payment.id,
    )
    db.commit()
    db.refresh(payment)
    return _payment_to_dict(db, payment)


def dispute_payment(db: Session, user: User, payment_id: UUID, note: str | None) -> dict:
    payment = db.scalar(select(Payment).where(Payment.id == payment_id).with_for_update())
    if payment is None:
        raise AppError(404, "NOT_FOUND")
    if user.id not in (payment.payer_id, payment.payee_id):
        raise AppError(403, "FORBIDDEN")
    if payment.status not in ("paid_claimed", "paid_confirmed"):
        raise AppError(400, "INVALID_PAYMENT_STATE")
    previous = payment.status
    payment.status = "disputed"
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="payment.status.disputed",
            entity_type="payment",
            entity_id=payment.id,
            before={"status": previous},
            after={"status": payment.status, "reason": note},
        )
    )
    notification_service.create_notification(
        db,
        user_id=payment.payer_id if payment.payee_id == user.id else payment.payee_id,
        notif_type="payment_disputed",
        title="भुगतान पर विवाद",
        body=note,
        entity_type="payment",
        entity_id=payment.id,
    )
    db.commit()
    db.refresh(payment)
    return _payment_to_dict(db, payment)
