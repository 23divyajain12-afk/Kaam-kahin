"""Assignment complaints and rating reports."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import Assignment, AssignmentMember, AuditLog, Complaint, Rating, User

COMPLAINT_CATEGORIES = {"payment", "behaviour", "safety", "other"}


def _require_assignment_party(db: Session, user: User, assignment: Assignment) -> None:
    if user.is_employer and assignment.employer_id == user.id:
        return
    member = db.get(AssignmentMember, (assignment.id, user.id))
    if user.is_worker and member is not None and member.accepted_at is not None:
        return
    raise AppError(403, "FORBIDDEN")


def _create_complaint(
    db: Session,
    user: User,
    *,
    assignment_id: UUID,
    category: str,
    description: str | None,
    against_user: UUID | None,
    rating_id: UUID | None = None,
) -> Complaint:
    complaint = Complaint(
        assignment_id=assignment_id,
        rating_id=rating_id,
        raised_by=user.id,
        against_user=against_user,
        category=category,
        description=description.strip() if description and description.strip() else None,
        status="open",
    )
    db.add(complaint)
    db.flush()
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="complaint.created",
            entity_type="complaint",
            entity_id=complaint.id,
            before={},
            after={
                "assignment_id": str(assignment_id),
                "rating_id": str(rating_id) if rating_id else None,
                "category": category,
                "status": complaint.status,
            },
        )
    )
    return complaint


def create_complaint(
    db: Session,
    user: User,
    *,
    assignment_id: UUID,
    category: str,
    description: str | None,
    against_user: UUID | None,
) -> dict:
    if category not in COMPLAINT_CATEGORIES:
        raise AppError(422, "INVALID_COMPLAINT_CATEGORY")
    assignment = db.get(Assignment, assignment_id)
    if assignment is None:
        raise AppError(404, "NOT_FOUND")
    _require_assignment_party(db, user, assignment)
    participants = {assignment.employer_id}
    participants.update(
        db.scalars(
            select(AssignmentMember.worker_id).where(
                AssignmentMember.assignment_id == assignment.id,
                AssignmentMember.accepted_at.is_not(None),
            )
        ).all()
    )
    if against_user is not None and (against_user not in participants or against_user == user.id):
        raise AppError(422, "INVALID_COMPLAINT_TARGET")
    complaint = _create_complaint(
        db,
        user,
        assignment_id=assignment.id,
        category=category,
        description=description,
        against_user=against_user,
    )
    db.commit()
    return {"id": str(complaint.id), "assignment_id": str(assignment.id), "status": complaint.status}


def report_rating(db: Session, user: User, rating_id: UUID, description: str | None) -> dict:
    rating = db.scalar(select(Rating).where(Rating.id == rating_id).with_for_update())
    if rating is None:
        raise AppError(404, "NOT_FOUND")
    assignment = db.get(Assignment, rating.assignment_id)
    if assignment is None:
        raise AppError(404, "NOT_FOUND")
    _require_assignment_party(db, user, assignment)
    if rating.reviewer_id == user.id:
        raise AppError(403, "CANNOT_REPORT_OWN_RATING")
    if rating.status == "removed":
        raise AppError(400, "RATING_NOT_PUBLISHED")

    previous_status = rating.status
    rating.status = "flagged"
    complaint = _create_complaint(
        db,
        user,
        assignment_id=assignment.id,
        category="fake_review",
        description=description,
        against_user=rating.reviewer_id,
        rating_id=rating.id,
    )
    if previous_status != "flagged":
        db.add(
            AuditLog(
                actor_id=user.id,
                actor_type="user",
                action="rating.status.flagged",
                entity_type="rating",
                entity_id=rating.id,
                before={"status": previous_status},
                after={"status": "flagged", "complaint_id": str(complaint.id)},
            )
        )
    from app.services.rating_service import recompute_reputation

    reviewee_role = "employer" if rating.reviewer_role == "worker" else "worker"
    aggregate = recompute_reputation(db, rating.reviewee_id, reviewee_role)
    db.commit()
    return {
        "id": str(complaint.id),
        "rating_id": str(rating.id),
        "status": complaint.status,
        "rating_status": rating.status,
        **aggregate,
    }
