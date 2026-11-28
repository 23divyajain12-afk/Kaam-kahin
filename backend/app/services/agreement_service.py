"""Append-only proposals and multi-party agreement confirmation."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import (
    Agreement,
    AgreementConfirmation,
    Assignment,
    AssignmentMember,
    AuditLog,
    Job,
    PriceProposal,
    User,
)
from app.services import notification_service

WAGE_TYPES = {"per_day", "per_hour", "per_unit", "fixed_project"}
PAYMENT_BASES = {"per_worker", "per_team", "per_unit", "fixed_project"}


def _assignment_party_ids(db: Session, assignment: Assignment) -> set[UUID]:
    members = db.scalars(
        select(AssignmentMember).where(
            AssignmentMember.assignment_id == assignment.id,
            AssignmentMember.accepted_at.is_not(None),
        )
    ).all()
    return {assignment.employer_id, *(member.worker_id for member in members)}


def _require_party(db: Session, user: User, assignment: Assignment, *, accepted_worker: bool = True) -> None:
    is_employer = user.is_employer and assignment.employer_id == user.id
    member = db.get(AssignmentMember, (assignment.id, user.id))
    is_worker = member is not None and (not accepted_worker or member.accepted_at is not None)
    if not is_employer and not is_worker:
        raise AppError(403, "FORBIDDEN")


def _audit(
    db: Session,
    user: User,
    action: str,
    entity_type: str,
    entity_id: UUID,
    before: dict,
    after: dict,
) -> None:
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            before=before,
            after=after,
        )
    )


def _notify_parties(
    db: Session,
    assignment: Assignment,
    actor_id: UUID,
    *,
    notif_type: str,
    title: str,
    body: str,
    entity_type: str,
    entity_id: UUID,
) -> None:
    for party_id in _assignment_party_ids(db, assignment):
        if party_id == actor_id:
            continue
        notification_service.create_notification(
            db,
            user_id=party_id,
            notif_type=notif_type,
            title=title,
            body=body,
            entity_type=entity_type,
            entity_id=entity_id,
        )


def propose(
    db: Session,
    user: User,
    *,
    assignment_id: UUID,
    amount: Decimal,
    wage_type: str,
    payment_basis: str,
    unit_label: str | None = None,
) -> dict:
    if amount <= 0 or wage_type not in WAGE_TYPES or payment_basis not in PAYMENT_BASES:
        raise AppError(422, "INVALID_PROPOSAL")
    assignment = db.scalar(
        select(Assignment).where(Assignment.id == assignment_id).with_for_update()
    )
    if not assignment:
        raise AppError(404, "NOT_FOUND")
    _require_party(db, user, assignment)
    if assignment.status not in ("contacts_unlocked", "negotiating", "agreement_confirmed", "assigned"):
        raise AppError(400, "INVALID_ASSIGNMENT_STATE")

    pending = db.scalar(
        select(PriceProposal).where(
            PriceProposal.assignment_id == assignment.id,
            PriceProposal.status == "pending",
        )
    )
    if pending:
        raise AppError(409, "PENDING_PROPOSAL_EXISTS")

    version = (
        db.scalar(
            select(PriceProposal.version)
            .where(PriceProposal.assignment_id == assignment.id)
            .order_by(PriceProposal.version.desc())
            .limit(1)
        )
        or 0
    ) + 1
    proposal = PriceProposal(
        assignment_id=assignment.id,
        version=version,
        amount=amount,
        wage_type=wage_type,
        payment_basis=payment_basis,
        unit_label=unit_label,
        submitted_by=user.id,
        status="pending",
    )
    db.add(proposal)
    db.flush()
    db.add(
        AgreementConfirmation(
            proposal_id=proposal.id,
            user_id=user.id,
            decision="confirmed",
        )
    )
    db.flush()
    _audit(
        db,
        user,
        "agreement.proposal.created",
        "price_proposal",
        proposal.id,
        {},
        {
            "version": version,
            "amount": str(amount),
            "wage_type": wage_type,
            "payment_basis": payment_basis,
            "status": "pending",
        },
    )
    _audit(
        db,
        user,
        "agreement.confirmation.created",
        "price_proposal",
        proposal.id,
        {},
        {"user_id": str(user.id), "decision": "confirmed", "source": "proposal"},
    )
    if assignment.status != "negotiating":
        previous = assignment.status
        assignment.status = "negotiating"
        _audit(
            db,
            user,
            "assignment.status.negotiating",
            "assignment",
            assignment.id,
            {"status": previous},
            {"status": "negotiating"},
        )
    _notify_parties(
        db,
        assignment,
        user.id,
        notif_type="proposal_received",
        title="नया भाव प्रस्ताव",
        body=f"₹{amount} · {wage_type} · {payment_basis}",
        entity_type="price_proposal",
        entity_id=proposal.id,
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppError(409, "PENDING_PROPOSAL_EXISTS") from exc
    db.refresh(proposal)
    return _proposal_to_dict(proposal, [])


def _proposal_to_dict(proposal: PriceProposal, confirmations: list[AgreementConfirmation]) -> dict:
    return {
        "id": str(proposal.id),
        "assignment_id": str(proposal.assignment_id),
        "version": proposal.version,
        "amount": float(proposal.amount),
        "currency": proposal.currency,
        "wage_type": proposal.wage_type,
        "payment_basis": proposal.payment_basis,
        "unit_label": proposal.unit_label,
        "submitted_by": str(proposal.submitted_by),
        "status": proposal.status,
        "created_at": proposal.created_at.isoformat() if proposal.created_at else None,
        "confirmations": [
            {
                "user_id": str(item.user_id),
                "decision": item.decision,
                "decided_at": item.decided_at.isoformat() if item.decided_at else None,
            }
            for item in confirmations
        ],
    }


def _finalize_if_complete(db: Session, user: User, assignment: Assignment, proposal: PriceProposal) -> bool:
    required = _assignment_party_ids(db, assignment)
    confirmations = db.scalars(
        select(AgreementConfirmation).where(
            AgreementConfirmation.proposal_id == proposal.id,
            AgreementConfirmation.decision == "confirmed",
        )
    ).all()
    confirmed = {item.user_id for item in confirmations}
    if not required.issubset(confirmed):
        return False

    proposal.status = "accepted"
    agreement = db.scalar(select(Agreement).where(Agreement.assignment_id == assignment.id))
    before_agreement = (
        {
            "proposal_id": str(agreement.proposal_id),
            "amount": str(agreement.final_amount),
            "payment_basis": agreement.payment_basis,
        }
        if agreement
        else {}
    )
    if agreement is None:
        agreement = Agreement(
            assignment_id=assignment.id,
            proposal_id=proposal.id,
            final_amount=proposal.amount,
            currency=proposal.currency,
            wage_type=proposal.wage_type,
            payment_basis=proposal.payment_basis,
        )
        db.add(agreement)
    else:
        agreement.proposal_id = proposal.id
        agreement.final_amount = proposal.amount
        agreement.currency = proposal.currency
        agreement.wage_type = proposal.wage_type
        agreement.payment_basis = proposal.payment_basis
    db.flush()
    _audit(
        db,
        user,
        "agreement.finalized",
        "agreement",
        agreement.id if agreement.id else assignment.id,
        before_agreement,
        {
            "proposal_id": str(proposal.id),
            "amount": str(proposal.amount),
            "payment_basis": proposal.payment_basis,
        },
    )

    if assignment.status != "agreement_confirmed":
        previous = assignment.status
        assignment.status = "agreement_confirmed"
        _audit(
            db,
            user,
            "assignment.status.agreement_confirmed",
            "assignment",
            assignment.id,
            {"status": previous},
            {"status": "agreement_confirmed"},
        )
    previous = assignment.status
    assignment.status = "assigned"
    _audit(
        db,
        user,
        "assignment.status.assigned",
        "assignment",
        assignment.id,
        {"status": previous},
        {"status": "assigned"},
    )
    _notify_parties(
        db,
        assignment,
        user.id,
        notif_type="agreement_finalized",
        title="भाव पक्का हुआ",
        body=f"₹{proposal.amount} · {proposal.wage_type} · {proposal.payment_basis}",
        entity_type="agreement",
        entity_id=assignment.id,
    )
    return True


def confirm(
    db: Session,
    user: User,
    proposal_id: UUID,
    *,
    amount: Decimal,
    payment_basis: str,
) -> dict:
    proposal = db.get(PriceProposal, proposal_id)
    if not proposal:
        raise AppError(404, "NOT_FOUND")
    assignment = db.scalar(
        select(Assignment).where(Assignment.id == proposal.assignment_id).with_for_update()
    )
    if assignment is None:
        raise AppError(404, "NOT_FOUND")
    _require_party(db, user, assignment)
    if proposal.status != "pending":
        raise AppError(400, "INVALID_PROPOSAL_STATE")
    if proposal.submitted_by == user.id:
        raise AppError(403, "PROPOSER_CANNOT_CONFIRM")
    if amount != proposal.amount or payment_basis != proposal.payment_basis:
        raise AppError(422, "PROPOSAL_ECHO_MISMATCH")
    existing = db.scalar(
        select(AgreementConfirmation).where(
            AgreementConfirmation.proposal_id == proposal.id,
            AgreementConfirmation.user_id == user.id,
        )
    )
    if existing:
        raise AppError(409, "ALREADY_RESPONDED")
    confirmation = AgreementConfirmation(
        proposal_id=proposal.id,
        user_id=user.id,
        decision="confirmed",
    )
    db.add(confirmation)
    db.flush()
    _audit(
        db,
        user,
        "agreement.confirmation.created",
        "price_proposal",
        proposal.id,
        {},
        {"user_id": str(user.id), "decision": "confirmed"},
    )
    _notify_parties(
        db,
        assignment,
        user.id,
        notif_type="proposal_confirmed",
        title="भाव पर सहमति",
        body=f"{user.full_name} ने प्रस्ताव पक्का किया",
        entity_type="price_proposal",
        entity_id=proposal.id,
    )
    finalized = _finalize_if_complete(db, user, assignment, proposal)
    db.commit()
    db.refresh(proposal)
    return {
        **_proposal_to_dict(proposal, db.scalars(
            select(AgreementConfirmation).where(AgreementConfirmation.proposal_id == proposal.id)
        ).all()),
        "finalized": finalized,
        "assignment_status": assignment.status,
    }


def reject(
    db: Session,
    user: User,
    proposal_id: UUID,
    counter: dict | None = None,
) -> dict:
    proposal = db.get(PriceProposal, proposal_id)
    if not proposal:
        raise AppError(404, "NOT_FOUND")
    assignment = db.scalar(
        select(Assignment).where(Assignment.id == proposal.assignment_id).with_for_update()
    )
    if assignment is None:
        raise AppError(404, "NOT_FOUND")
    _require_party(db, user, assignment)
    if proposal.status != "pending":
        raise AppError(400, "INVALID_PROPOSAL_STATE")
    if counter:
        amount = Decimal(str(counter.get("amount", 0)))
        wage_type = counter.get("wage_type")
        payment_basis = counter.get("payment_basis")
        if amount <= 0 or wage_type not in WAGE_TYPES or payment_basis not in PAYMENT_BASES:
            raise AppError(422, "INVALID_PROPOSAL")
    existing = db.scalar(
        select(AgreementConfirmation).where(
            AgreementConfirmation.proposal_id == proposal.id,
            AgreementConfirmation.user_id == user.id,
        )
    )
    if existing:
        raise AppError(409, "ALREADY_RESPONDED")

    confirmation = AgreementConfirmation(
        proposal_id=proposal.id,
        user_id=user.id,
        decision="rejected",
    )
    db.add(confirmation)
    previous = proposal.status
    proposal.status = "countered" if counter else "rejected"
    _audit(
        db,
        user,
        f"agreement.proposal.{proposal.status}",
        "price_proposal",
        proposal.id,
        {"status": previous},
        {"status": proposal.status},
    )
    _audit(
        db,
        user,
        "agreement.confirmation.created",
        "price_proposal",
        proposal.id,
        {},
        {"user_id": str(user.id), "decision": "rejected"},
    )
    _notify_parties(
        db,
        assignment,
        user.id,
        notif_type="proposal_rejected",
        title="भाव प्रस्ताव अस्वीकार",
        body=f"{user.full_name} ने प्रस्ताव अस्वीकार किया",
        entity_type="price_proposal",
        entity_id=proposal.id,
    )

    new_proposal = None
    if counter:
        new_proposal = PriceProposal(
            assignment_id=assignment.id,
            version=proposal.version + 1,
            amount=amount,
            wage_type=wage_type,
            payment_basis=payment_basis,
            unit_label=counter.get("unit_label"),
            submitted_by=user.id,
            status="pending",
        )
        db.add(new_proposal)
        db.flush()
        db.add(
            AgreementConfirmation(
                proposal_id=new_proposal.id,
                user_id=user.id,
                decision="confirmed",
            )
        )
        db.flush()
        _audit(
            db,
            user,
            "agreement.proposal.created",
            "price_proposal",
            new_proposal.id,
            {},
            {
                "version": new_proposal.version,
                "amount": str(amount),
                "wage_type": wage_type,
                "payment_basis": payment_basis,
                "status": "pending",
            },
        )
        _audit(
            db,
            user,
            "agreement.confirmation.created",
            "price_proposal",
            new_proposal.id,
            {},
            {"user_id": str(user.id), "decision": "confirmed", "source": "counter"},
        )
        _notify_parties(
            db,
            assignment,
            user.id,
            notif_type="proposal_received",
            title="नया भाव प्रस्ताव",
            body=f"₹{amount} · {wage_type} · {payment_basis}",
            entity_type="price_proposal",
            entity_id=new_proposal.id,
        )

    db.commit()
    result = {"id": str(proposal.id), "status": proposal.status}
    if new_proposal:
        result["counter"] = _proposal_to_dict(new_proposal, [])
    return result


def get_agreement_history(db: Session, user: User, assignment_id: UUID) -> dict:
    assignment = db.get(Assignment, assignment_id)
    if not assignment:
        raise AppError(404, "NOT_FOUND")
    _require_party(db, user, assignment, accepted_worker=False)

    agreement = db.scalar(select(Agreement).where(Agreement.assignment_id == assignment.id))
    proposals = db.scalars(
        select(PriceProposal)
        .where(PriceProposal.assignment_id == assignment.id)
        .order_by(PriceProposal.version.asc())
    ).all()
    history = []
    for proposal in proposals:
        confirmations = db.scalars(
            select(AgreementConfirmation).where(AgreementConfirmation.proposal_id == proposal.id)
        ).all()
        history.append(_proposal_to_dict(proposal, confirmations))
    agreement_data = None
    if agreement:
        agreement_data = {
            "id": str(agreement.id),
            "assignment_id": str(agreement.assignment_id),
            "proposal_id": str(agreement.proposal_id),
            "amount": float(agreement.final_amount),
            "currency": agreement.currency,
            "wage_type": agreement.wage_type,
            "payment_basis": agreement.payment_basis,
            "agreed_at": agreement.agreed_at.isoformat() if agreement.agreed_at else None,
        }
    return {"agreement": agreement_data, "proposals": history}
