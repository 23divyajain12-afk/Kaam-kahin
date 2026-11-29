"""Completed-assignment ratings and published reputation aggregates."""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import (
    Assignment,
    AssignmentMember,
    AuditLog,
    Complaint,
    EmployerProfile,
    Notification,
    Rating,
    User,
    WorkerProfile,
)
from app.services import notification_service

WORKER_CATEGORIES = {"payment", "fair_wage", "behaviour", "accurate_description", "safety"}
EMPLOYER_CATEGORIES = {"quality", "punctuality", "skill", "behaviour", "reliability"}
EDIT_WINDOW = timedelta(hours=24)
MOBILE_PATTERN = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)")


def _assignment_role(db: Session, user: User, assignment: Assignment) -> str:
    if user.is_employer and assignment.employer_id == user.id:
        return "employer"
    member = db.get(AssignmentMember, (assignment.id, user.id))
    if user.is_worker and member is not None and member.accepted_at is not None:
        return "worker"
    raise AppError(403, "FORBIDDEN")


def _rating_to_dict(rating: Rating) -> dict:
    return {
        "id": str(rating.id),
        "assignment_id": str(rating.assignment_id),
        "reviewer_id": str(rating.reviewer_id),
        "reviewee_id": str(rating.reviewee_id),
        "reviewer_role": rating.reviewer_role,
        "overall": rating.overall,
        "categories": rating.categories or {},
        "comment": rating.comment,
        "status": rating.status,
        "edit_until": rating.edit_until.isoformat() if rating.edit_until else None,
        "created_at": rating.created_at.isoformat() if rating.created_at else None,
    }


def _public_comment(comment: str | None) -> str | None:
    if comment is None:
        return None
    return MOBILE_PATTERN.sub("[hidden number]", comment)


def recompute_reputation(db: Session, reviewee_id: UUID, profile_role: str) -> dict:
    if profile_role == "worker":
        profile = db.scalar(
            select(WorkerProfile).where(WorkerProfile.user_id == reviewee_id).with_for_update()
        )
        reviewer_role = "employer"
    elif profile_role == "employer":
        profile = db.scalar(
            select(EmployerProfile).where(EmployerProfile.user_id == reviewee_id).with_for_update()
        )
        reviewer_role = "worker"
    else:
        raise AppError(422, "INVALID_RATING")
    if profile is None:
        raise AppError(404, "NOT_FOUND")

    ratings = db.scalars(
        select(Rating).where(
            Rating.reviewee_id == reviewee_id,
            Rating.reviewer_role == reviewer_role,
            Rating.status == "published",
        )
    ).all()
    count = len(ratings)
    average = (
        (sum(rating.overall for rating in ratings) / count)
        if count
        else 0
    )
    category_totals: dict[str, list[int]] = {}
    for rating in ratings:
        for category, answer in (rating.categories or {}).items():
            if isinstance(answer, bool):
                category_totals.setdefault(category, []).append(int(answer))
    category_averages = {
        category: float(
            (Decimal(sum(answers)) / Decimal(len(answers))).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
        )
        for category, answers in category_totals.items()
    }
    profile.rating_avg = Decimal(str(average)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    profile.rating_count = count
    profile.rating_categories = category_averages
    db.flush()
    return {
        "rating_avg": float(profile.rating_avg),
        "rating_count": count,
        "category_averages": category_averages,
    }


def create_rating(
    db: Session,
    user: User,
    *,
    assignment_id: UUID,
    reviewee_id: UUID,
    overall: int,
    categories: dict[str, bool],
    comment: str | None,
) -> dict:
    assignment = db.get(Assignment, assignment_id)
    if assignment is None:
        raise AppError(404, "NOT_FOUND")
    if assignment.status != "completed":
        raise AppError(400, "RATING_REQUIRES_COMPLETED")
    reviewer_role = _assignment_role(db, user, assignment)
    if reviewer_role == "worker":
        if reviewee_id != assignment.employer_id:
            raise AppError(403, "WORKERS_CANNOT_RATE_WORKERS")
        allowed_categories = WORKER_CATEGORIES
    else:
        member = db.get(AssignmentMember, (assignment.id, reviewee_id))
        if member is None or member.accepted_at is None:
            raise AppError(403, "INVALID_REVIEWEE")
        allowed_categories = EMPLOYER_CATEGORIES
    if len(categories) > 3 or not set(categories).issubset(allowed_categories):
        raise AppError(422, "INVALID_RATING_CATEGORIES")
    if any(not isinstance(value, bool) for value in categories.values()):
        raise AppError(422, "INVALID_RATING_CATEGORIES")
    if not 1 <= overall <= 5:
        raise AppError(422, "INVALID_RATING")
    if comment is not None:
        comment = comment.strip() or None

    duplicate = db.scalar(
        select(Rating.id).where(
            Rating.assignment_id == assignment.id,
            Rating.reviewer_id == user.id,
            Rating.reviewee_id == reviewee_id,
        )
    )
    if duplicate:
        raise AppError(409, "DUPLICATE_RATING")

    now = datetime.now(timezone.utc)
    rating = Rating(
        assignment_id=assignment.id,
        reviewer_id=user.id,
        reviewee_id=reviewee_id,
        reviewer_role=reviewer_role,
        overall=overall,
        categories=categories,
        comment=comment,
        status="published",
        edit_until=now + EDIT_WINDOW,
    )
    db.add(rating)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise AppError(409, "DUPLICATE_RATING") from exc

    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="rating.created",
            entity_type="rating",
            entity_id=rating.id,
            before={},
            after={
                "reviewer_id": str(user.id),
                "reviewee_id": str(reviewee_id),
                "overall": overall,
                "status": rating.status,
            },
        )
    )
    reviewee_role = "employer" if reviewer_role == "worker" else "worker"
    aggregate = recompute_reputation(db, reviewee_id, reviewee_role)
    notification_service.create_notification(
        db,
        user_id=reviewee_id,
        notif_type="rating_received",
        title="नई रेटिंग मिली",
        body=f"{overall}/5",
        entity_type="rating",
        entity_id=rating.id,
    )
    db.commit()
    db.refresh(rating)
    return {**_rating_to_dict(rating), **aggregate}


def edit_rating(db: Session, user: User, rating_id: UUID, updates: dict) -> dict:
    rating = db.scalar(select(Rating).where(Rating.id == rating_id).with_for_update())
    if rating is None:
        raise AppError(404, "NOT_FOUND")
    if rating.reviewer_id != user.id:
        raise AppError(403, "FORBIDDEN")
    now = datetime.now(timezone.utc)
    if rating.edit_until is None or now > rating.edit_until:
        raise AppError(403, "RATING_EDIT_WINDOW_CLOSED")

    before = {
        "overall": rating.overall,
        "categories": rating.categories or {},
        "comment": _public_comment(rating.comment),
    }
    assignment = db.get(Assignment, rating.assignment_id)
    if assignment is None:
        raise AppError(404, "NOT_FOUND")
    allowed_categories = WORKER_CATEGORIES if rating.reviewer_role == "worker" else EMPLOYER_CATEGORIES
    if "overall" in updates:
        if updates["overall"] is None or not 1 <= updates["overall"] <= 5:
            raise AppError(422, "INVALID_RATING")
        rating.overall = updates["overall"]
    if "categories" in updates:
        categories = updates["categories"]
        if (
            categories is None
            or len(categories) > 3
            or not set(categories).issubset(allowed_categories)
            or any(not isinstance(value, bool) for value in categories.values())
        ):
            raise AppError(422, "INVALID_RATING_CATEGORIES")
        rating.categories = categories
    if "comment" in updates:
        comment = updates["comment"]
        rating.comment = comment.strip() or None if comment is not None else None
    after = {
        "overall": rating.overall,
        "categories": rating.categories or {},
        "comment": _public_comment(rating.comment),
    }
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="rating.updated",
            entity_type="rating",
            entity_id=rating.id,
            before=before,
            after=after,
        )
    )
    reviewee_role = "employer" if rating.reviewer_role == "worker" else "worker"
    aggregate = recompute_reputation(db, rating.reviewee_id, reviewee_role)
    db.commit()
    db.refresh(rating)
    return {**_rating_to_dict(rating), **aggregate}


def get_user_ratings(db: Session, user_id: UUID, profile_role: str | None = None) -> dict:
    user = db.get(User, user_id)
    if user is None:
        raise AppError(404, "NOT_FOUND")
    if profile_role is None:
        profile_role = "worker" if user.is_worker else "employer" if user.is_employer else None
    if profile_role not in ("worker", "employer"):
        raise AppError(422, "INVALID_PROFILE_ROLE")
    profile = db.get(WorkerProfile, user_id) if profile_role == "worker" else None
    if profile_role == "employer":
        profile = db.get(EmployerProfile, user_id)
    if profile is None:
        raise AppError(404, "NOT_FOUND")
    reviewer_role = "employer" if profile_role == "worker" else "worker"
    published_ratings = db.scalars(
        select(Rating)
        .where(
            Rating.reviewee_id == user_id,
            Rating.reviewer_role == reviewer_role,
            Rating.status == "published",
        )
        .order_by(Rating.created_at.desc())
        .limit(100)
    ).all()
    return {
        "user_id": str(user_id),
        "profile_role": profile_role,
        "rating_avg": float(profile.rating_avg or 0),
        "rating_count": profile.rating_count or 0,
        "category_averages": profile.rating_categories or {},
        "ratings": [
            {
                "id": str(rating.id),
                "reviewer_id": str(rating.reviewer_id),
                "overall": rating.overall,
                "categories": rating.categories or {},
                "comment": _public_comment(rating.comment),
                "created_at": rating.created_at.isoformat() if rating.created_at else None,
            }
            for rating in published_ratings
        ],
        "latest_comments": [
            {
                "id": str(rating.id),
                "reviewer_id": str(rating.reviewer_id),
                "overall": rating.overall,
                "comment": _public_comment(rating.comment),
                "created_at": rating.created_at.isoformat() if rating.created_at else None,
            }
            for rating in published_ratings
            if rating.comment and rating.comment.strip()
        ][:5],
    }


def report_rating(db: Session, user: User, rating_id: UUID, description: str | None) -> dict:
    from app.services import complaint_service

    return complaint_service.report_rating(db, user, rating_id, description)


def moderate_rating(db: Session, rating_id: UUID, action: str) -> dict:
    if action not in ("publish", "remove"):
        raise AppError(422, "INVALID_MODERATION_ACTION")
    rating = db.scalar(select(Rating).where(Rating.id == rating_id).with_for_update())
    if rating is None:
        raise AppError(404, "NOT_FOUND")
    previous = rating.status
    rating.status = "published" if action == "publish" else "removed"
    complaint_status = "dismissed" if action == "publish" else "resolved"
    complaints = db.scalars(
        select(Complaint).where(
            Complaint.rating_id == rating.id,
            Complaint.category == "fake_review",
            Complaint.status.in_(("open", "reviewing")),
        )
    ).all()
    for complaint in complaints:
        complaint.status = complaint_status
    db.add(
        AuditLog(
            actor_type="system",
            action=f"rating.moderated.{action}",
            entity_type="rating",
            entity_id=rating.id,
            before={"status": previous},
            after={"status": rating.status},
        )
    )
    reviewee_role = "employer" if rating.reviewer_role == "worker" else "worker"
    aggregate = recompute_reputation(db, rating.reviewee_id, reviewee_role)
    db.commit()
    return {"id": str(rating.id), "status": rating.status, **aggregate}
