"""Consent-gated contact access for an assignment."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import (
    Assignment,
    AssignmentMember,
    AuditLog,
    ContactPermission,
    Job,
    User,
)


def create_assignment_permissions(db: Session, assignment: Assignment, worker_id: UUID) -> None:
    """Grant only the employer↔accepting-worker pair."""
    pairs = (
        (assignment.employer_id, worker_id),
        (worker_id, assignment.employer_id),
    )
    for viewer_id, target_id in pairs:
        existing = db.scalar(
            select(ContactPermission).where(
                ContactPermission.assignment_id == assignment.id,
                ContactPermission.viewer_id == viewer_id,
                ContactPermission.target_id == target_id,
            )
        )
        if existing:
            existing.revoked_at = None
        else:
            db.add(
                ContactPermission(
                    assignment_id=assignment.id,
                    viewer_id=viewer_id,
                    target_id=target_id,
                )
            )


def revoke_assignment_permissions(db: Session, assignment: Assignment, actor: User) -> None:
    now = datetime.now(timezone.utc)
    permissions = db.scalars(
        select(ContactPermission).where(
            ContactPermission.assignment_id == assignment.id,
            ContactPermission.revoked_at.is_(None),
        )
    ).all()
    for permission in permissions:
        permission.revoked_at = now
    db.add(
        AuditLog(
            actor_id=actor.id,
            actor_type="user",
            action="assignment.contacts_revoked",
            entity_type="assignment",
            entity_id=assignment.id,
            before={"active_permissions": len(permissions)},
            after={"revoked_at": now.isoformat()},
        )
    )


def get_contacts(db: Session, user: User, assignment_id: UUID) -> dict:
    assignment = db.get(Assignment, assignment_id)
    if not assignment:
        raise AppError(404, "NOT_FOUND")
    if assignment.status == "cancelled":
        raise AppError(403, "CONTACTS_LOCKED")

    permissions = db.scalars(
        select(ContactPermission).where(
            ContactPermission.assignment_id == assignment.id,
            ContactPermission.viewer_id == user.id,
            ContactPermission.revoked_at.is_(None),
        )
    ).all()
    if not permissions:
        raise AppError(403, "CONTACTS_LOCKED")

    job = db.get(Job, assignment.job_id)
    contacts = []
    for permission in permissions:
        target = db.get(User, permission.target_id)
        if target is None:
            continue
        contacts.append(
            {
                "user_id": str(target.id),
                "full_name": target.full_name,
                "mobile": target.mobile,
                "label": "given_by_user",
            }
        )

    return {
        "assignment_id": str(assignment.id),
        "job_title": job.title if job else None,
        "contacts": contacts,
    }


def has_active_permission(db: Session, assignment_id: UUID, viewer_id: UUID, target_id: UUID) -> bool:
    return db.scalar(
        select(ContactPermission.id).where(
            ContactPermission.assignment_id == assignment_id,
            ContactPermission.viewer_id == viewer_id,
            ContactPermission.target_id == target_id,
            ContactPermission.revoked_at.is_(None),
        )
    ) is not None
