"""Assignment creation and team approval for Phase 3."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import (
    Assignment,
    AssignmentMember,
    AuditLog,
    Agreement,
    Job,
    JobApplication,
    ContactPermission,
    Rating,
    Team,
    TeamMember,
    User,
)
from app.services import notification_service
from app.services import contact_service


def _require_employer(db: Session, user: User) -> None:
    if not user.is_employer:
        raise AppError(403, "ROLE_NOT_ENABLED")


def _assignment_audit(db: Session, user: User, action: str, assignment: Assignment, before: dict, after: dict) -> None:
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action=action,
            entity_type="assignment",
            entity_id=assignment.id,
            before=before,
            after=after,
        )
    )


def approve_team(db: Session, user: User, team_id: UUID) -> dict:
    _require_employer(db, user)
    team = db.get(Team, team_id)
    if not team:
        raise AppError(404, "NOT_FOUND")
    job = db.get(Job, team.job_id)
    if not job or job.employer_id != user.id:
        raise AppError(403, "FORBIDDEN")
    if team.status != "submitted":
        raise AppError(400, "TEAM_NOT_SUBMITTED")

    existing = db.scalar(select(Assignment.id).where(Assignment.team_id == team.id))
    if existing:
        raise AppError(409, "ASSIGNMENT_ALREADY_CREATED")

    members = db.scalars(
        select(TeamMember).where(TeamMember.team_id == team.id)
    ).all()
    if len(members) < 2:
        raise AppError(400, "TEAM_NOT_READY")

    previous_team_status = team.status
    team.status = "approved"
    assignment = Assignment(
        job_id=team.job_id,
        employer_id=user.id,
        team_id=team.id,
        status="pending_confirmation",
    )
    db.add(assignment)
    db.flush()

    member_ids = []
    for member in members:
        db.add(
            AssignmentMember(
                assignment_id=assignment.id,
                worker_id=member.worker_id,
                accepted_at=None,
            )
        )
        member_ids.append(str(member.worker_id))
        application = db.scalar(
            select(JobApplication).where(
                JobApplication.job_id == team.job_id,
                JobApplication.worker_id == member.worker_id,
            )
        )
        if application:
            application.status = "selected"

        notification_service.create_notification(
            db,
            user_id=member.worker_id,
            notif_type="selected_for_job",
            title="आपको काम के लिए चुना गया",
            body=job.title or job.area,
            entity_type="assignment",
            entity_id=assignment.id,
        )

    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="team.status.approved",
            entity_type="team",
            entity_id=team.id,
            before={"status": previous_team_status},
            after={"status": "approved"},
        )
    )
    _assignment_audit(
        db,
        user,
        "assignment.created",
        assignment,
        {},
        {"status": "pending_confirmation", "member_ids": member_ids, "team_id": str(team.id)},
    )
    db.commit()
    db.refresh(assignment)
    return get_assignment(db, user, assignment.id)


def reject_team(db: Session, user: User, team_id: UUID) -> dict:
    _require_employer(db, user)
    team = db.get(Team, team_id)
    if not team:
        raise AppError(404, "NOT_FOUND")
    job = db.get(Job, team.job_id)
    if not job or job.employer_id != user.id:
        raise AppError(403, "FORBIDDEN")
    if team.status != "submitted":
        raise AppError(400, "TEAM_NOT_SUBMITTED")

    previous = team.status
    team.status = "rejected"
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="team.status.rejected",
            entity_type="team",
            entity_id=team.id,
            before={"status": previous},
            after={"status": "rejected"},
        )
    )
    members = db.scalars(select(TeamMember).where(TeamMember.team_id == team.id)).all()
    for member in members:
        notification_service.create_notification(
            db,
            user_id=member.worker_id,
            notif_type="team_rejected",
            title="टीम अस्वीकृत",
            body=job.title or job.area,
            entity_type="team",
            entity_id=team.id,
        )
    db.commit()
    db.refresh(team)
    return {
        "id": str(team.id),
        "status": team.status,
        "job_id": str(team.job_id),
    }


def create_assignment(db: Session, user: User, job_id: UUID, application_ids: list[UUID] | None, team_id: UUID | None) -> dict:
    _require_employer(db, user)
    job = db.get(Job, job_id)
    if not job:
        raise AppError(404, "NOT_FOUND")
    if job.employer_id != user.id:
        raise AppError(403, "FORBIDDEN")

    if team_id:
        team = db.get(Team, team_id)
        if not team or team.job_id != job_id:
            raise AppError(404, "NOT_FOUND")
        if team.status != "approved":
            raise AppError(400, "TEAM_NOT_APPROVED")
        existing = db.scalar(select(Assignment.id).where(Assignment.team_id == team.id))
        if existing:
            raise AppError(409, "ASSIGNMENT_ALREADY_CREATED")
        member_ids = [
            member.worker_id
            for member in db.scalars(select(TeamMember).where(TeamMember.team_id == team.id)).all()
        ]
    else:
        if not application_ids:
            raise AppError(422, "APPLICATIONS_REQUIRED")
        member_ids = []
        for application_id in application_ids:
            application = db.get(JobApplication, application_id)
            if not application or application.job_id != job_id:
                raise AppError(404, "NOT_FOUND")
            if application.status not in ("submitted", "shortlisted", "selected"):
                raise AppError(400, "INVALID_APPLICATION_STATE")
            if application.worker_id in member_ids:
                continue
            member_ids.append(application.worker_id)
            application.status = "selected"

    assignment = Assignment(
        job_id=job_id,
        employer_id=user.id,
        team_id=team_id,
        status="pending_confirmation",
    )
    db.add(assignment)
    db.flush()

    for worker_id in member_ids:
        db.add(AssignmentMember(assignment_id=assignment.id, worker_id=worker_id, accepted_at=None))
        notification_service.create_notification(
            db,
            user_id=worker_id,
            notif_type="selected_for_job",
            title="आपको काम के लिए चुना गया",
            body=job.title or job.area,
            entity_type="assignment",
            entity_id=assignment.id,
        )

    _assignment_audit(
        db,
        user,
        "assignment.created",
        assignment,
        {},
        {"status": "pending_confirmation", "member_ids": [str(worker_id) for worker_id in member_ids]},
    )
    db.commit()
    db.refresh(assignment)
    return get_assignment(db, user, assignment.id)


def get_assignment(db: Session, user: User, assignment_id: UUID) -> dict:
    assignment = db.get(Assignment, assignment_id)
    if not assignment:
        raise AppError(404, "NOT_FOUND")
    is_employer = user.is_employer and assignment.employer_id == user.id
    member = db.get(AssignmentMember, (assignment_id, user.id))
    if not is_employer and member is None:
        raise AppError(403, "FORBIDDEN")

    members = db.execute(
        select(AssignmentMember, User)
        .join(User, User.id == AssignmentMember.worker_id)
        .where(AssignmentMember.assignment_id == assignment.id)
    ).all()
    job = db.get(Job, assignment.job_id)
    employer = db.get(User, assignment.employer_id)
    agreement = db.scalar(select(Agreement).where(Agreement.assignment_id == assignment.id))
    team = db.get(Team, assignment.team_id) if assignment.team_id else None
    rated_reviewee_ids = db.scalars(
        select(Rating.reviewee_id).where(
            Rating.assignment_id == assignment.id,
            Rating.reviewer_id == user.id,
        )
    ).all()
    return {
        "id": str(assignment.id),
        "job_id": str(assignment.job_id),
        "employer_id": str(assignment.employer_id),
        "team_id": str(assignment.team_id) if assignment.team_id else None,
        "status": assignment.status,
        "job_title": job.title if job else None,
        "job_area": job.area if job else None,
        "employer_name": employer.full_name if employer else None,
        "team_leader_id": str(team.leader_id) if team else None,
        "members": [
            {
                "worker_id": str(member.worker_id),
                "full_name": worker.full_name,
                "accepted_at": member.accepted_at.isoformat() if member.accepted_at else None,
                "declined": member.accepted_at is None and assignment.status != "pending_confirmation",
            }
            for member, worker in members
        ],
        "member_ids": [str(member.worker_id) for member, _ in members],
        "my_rating_reviewee_ids": [str(reviewee_id) for reviewee_id in rated_reviewee_ids],
        "agreement_id": str(agreement.id) if agreement else None,
        "created_at": assignment.created_at.isoformat() if assignment.created_at else None,
    }


def list_my_assignments(db: Session, user: User) -> list[dict]:
    if user.is_worker:
        assignments = db.execute(
            select(Assignment)
            .join(AssignmentMember, AssignmentMember.assignment_id == Assignment.id)
            .where(AssignmentMember.worker_id == user.id)
            .order_by(Assignment.created_at.desc())
        ).scalars().all()
    elif user.is_employer:
        assignments = db.scalars(
            select(Assignment).where(Assignment.employer_id == user.id).order_by(Assignment.created_at.desc())
        ).all()
    else:
        return []
    return [get_assignment(db, user, assignment.id) for assignment in assignments]


def _record_assignment_state(db: Session, user: User, assignment: Assignment, action: str, previous: str) -> None:
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action=action,
            entity_type="assignment",
            entity_id=assignment.id,
            before={"status": previous},
            after={"status": assignment.status},
        )
    )


def accept_assignment(db: Session, user: User, assignment_id: UUID) -> dict:
    assignment = db.get(Assignment, assignment_id)
    if not assignment:
        raise AppError(404, "NOT_FOUND")
    member = db.get(AssignmentMember, (assignment.id, user.id))
    if not user.is_worker or member is None:
        raise AppError(403, "FORBIDDEN")
    if assignment.status not in ("pending_confirmation", "contacts_unlocked"):
        raise AppError(400, "INVALID_ASSIGNMENT_STATE")
    if member.accepted_at is not None:
        return get_assignment(db, user, assignment.id)

    now = datetime.now(timezone.utc)
    member.accepted_at = now
    contact_service.create_assignment_permissions(db, assignment, user.id)
    notification_service.create_notification(
        db,
        user_id=assignment.employer_id,
        notif_type="assignment_contact_unlocked",
        title="कामगार ने सहमति दी",
        body=f"{user.full_name} ने काम स्वीकार किया। संपर्क खुल गया है।",
        entity_type="assignment",
        entity_id=assignment.id,
    )
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="assignment.member.accepted",
            entity_type="assignment",
            entity_id=assignment.id,
            before={"worker_id": str(user.id), "accepted_at": None},
            after={"worker_id": str(user.id), "accepted_at": now.isoformat()},
        )
    )
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="assignment.contacts_unlocked",
            entity_type="assignment",
            entity_id=assignment.id,
            before={"active": False, "worker_id": str(user.id)},
            after={
                "active": True,
                "permission_pairs": [
                    [str(assignment.employer_id), str(user.id)],
                    [str(user.id), str(assignment.employer_id)],
                ],
            },
        )
    )
    if assignment.status == "pending_confirmation":
        previous = assignment.status
        assignment.status = "contacts_unlocked"
        _record_assignment_state(db, user, assignment, "assignment.status.contacts_unlocked", previous)

    db.commit()
    db.refresh(assignment)
    return get_assignment(db, user, assignment.id)


def _cancel_assignment(db: Session, assignment: Assignment, user: User, reason: str) -> None:
    previous = assignment.status
    assignment.status = "cancelled"
    assignment.cancelled_by = user.id
    assignment.cancel_reason = reason
    _record_assignment_state(db, user, assignment, "assignment.status.cancelled", previous)
    contact_service.revoke_assignment_permissions(db, assignment, user)
    job = db.get(Job, assignment.job_id)
    if job and job.status in ("partially_filled", "filled"):
        previous_job_status = job.status
        job.status = "published"
        job.workers_filled = 0
        db.add(
            AuditLog(
                actor_id=user.id,
                actor_type="user",
                action="job.status.reopened",
                entity_type="job",
                entity_id=job.id,
                before={"status": previous_job_status},
                after={"status": "published"},
            )
        )


def decline_assignment(db: Session, user: User, assignment_id: UUID) -> dict:
    assignment = db.get(Assignment, assignment_id)
    if not assignment:
        raise AppError(404, "NOT_FOUND")
    member = db.get(AssignmentMember, (assignment.id, user.id))
    if not user.is_worker or member is None:
        raise AppError(403, "FORBIDDEN")
    if assignment.status not in ("pending_confirmation", "contacts_unlocked"):
        raise AppError(400, "INVALID_ASSIGNMENT_STATE")

    now = datetime.now(timezone.utc)
    was_accepted = member.accepted_at is not None
    member_accepted_at = member.accepted_at
    db.delete(member)
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="assignment.member.declined",
            entity_type="assignment",
            entity_id=assignment.id,
            before={"worker_id": str(user.id), "accepted_at": member_accepted_at.isoformat() if member_accepted_at else None},
            after={"worker_id": str(user.id), "removed_at": now.isoformat()},
        )
    )
    if was_accepted:
        permissions = db.scalars(
            select(ContactPermission).where(
                ContactPermission.assignment_id == assignment.id,
                ContactPermission.revoked_at.is_(None),
                (
                    (ContactPermission.viewer_id == user.id)
                    | (ContactPermission.target_id == user.id)
                ),
            )
        ).all()
        for permission in permissions:
            permission.revoked_at = now
        db.add(
            AuditLog(
                actor_id=user.id,
                actor_type="user",
                action="assignment.contacts_revoked",
                entity_type="assignment",
                entity_id=assignment.id,
                before={"worker_id": str(user.id), "active_permissions": len(permissions)},
                after={"revoked_at": now.isoformat()},
            )
        )

    application = db.scalar(
        select(JobApplication).where(
            JobApplication.job_id == assignment.job_id,
            JobApplication.worker_id == user.id,
        )
    )
    if application:
        application.status = "submitted"

    remaining = db.scalar(
        select(func.count()).select_from(AssignmentMember).where(AssignmentMember.assignment_id == assignment.id)
    ) or 0
    if remaining == 0:
        _cancel_assignment(db, assignment, user, "all_members_declined")

    job = db.get(Job, assignment.job_id)
    if job:
        notification_service.create_notification(
            db,
            user_id=assignment.employer_id,
            notif_type="assignment_member_declined",
            title="कामगार ने काम मना किया",
            body=job.title or job.area,
            entity_type="assignment",
            entity_id=assignment.id,
        )
    db.commit()
    db.refresh(assignment)
    return {
        "id": str(assignment.id),
        "status": assignment.status,
        "member_ids": [
            str(member.worker_id)
            for member in db.scalars(select(AssignmentMember).where(AssignmentMember.assignment_id == assignment.id)).all()
        ],
    }


def cancel_assignment(db: Session, user: User, assignment_id: UUID) -> dict:
    assignment = db.get(Assignment, assignment_id)
    if not assignment:
        raise AppError(404, "NOT_FOUND")
    if assignment.employer_id != user.id:
        raise AppError(403, "FORBIDDEN")
    if assignment.status in ("cancelled", "completed"):
        raise AppError(400, "INVALID_ASSIGNMENT_STATE")
    _cancel_assignment(db, assignment, user, "cancelled_by_employer")
    db.commit()
    db.refresh(assignment)
    return get_assignment(db, user, assignment.id)


def _assignment_party_ids(db: Session, assignment: Assignment) -> list[UUID]:
    worker_ids = db.scalars(
        select(AssignmentMember.worker_id).where(
            AssignmentMember.assignment_id == assignment.id,
            AssignmentMember.accepted_at.is_not(None),
        )
    ).all()
    return [assignment.employer_id, *worker_ids]


def start_assignment(db: Session, user: User, assignment_id: UUID) -> dict:
    assignment = db.scalar(
        select(Assignment).where(Assignment.id == assignment_id).with_for_update()
    )
    if not assignment:
        raise AppError(404, "NOT_FOUND")
    if not user.is_employer or assignment.employer_id != user.id:
        raise AppError(403, "FORBIDDEN")
    if assignment.status != "assigned":
        raise AppError(400, "INVALID_ASSIGNMENT_STATE")

    job = db.get(Job, assignment.job_id)
    if job is None:
        raise AppError(404, "NOT_FOUND")
    now = datetime.now(timezone.utc)
    previous_assignment_status = assignment.status
    previous_job_status = job.status
    assignment.status = "in_progress"
    assignment.started_at = now
    job.status = "in_progress"
    _assignment_audit(
        db,
        user,
        "assignment.status.in_progress",
        assignment,
        {"status": previous_assignment_status},
        {"status": assignment.status, "started_at": now.isoformat()},
    )
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="job.status.in_progress",
            entity_type="job",
            entity_id=job.id,
            before={"status": previous_job_status},
            after={"status": job.status},
        )
    )
    for party_id in _assignment_party_ids(db, assignment):
        notification_service.create_notification(
            db,
            user_id=party_id,
            notif_type="assignment_started",
            title="काम शुरू हुआ",
            body=job.title or job.area,
            entity_type="assignment",
            entity_id=assignment.id,
        )
    db.commit()
    db.refresh(assignment)
    return get_assignment(db, user, assignment.id)


def complete_assignment(db: Session, user: User, assignment_id: UUID) -> dict:
    assignment = db.scalar(
        select(Assignment).where(Assignment.id == assignment_id).with_for_update()
    )
    if not assignment:
        raise AppError(404, "NOT_FOUND")
    is_employer = user.is_employer and assignment.employer_id == user.id
    team = db.get(Team, assignment.team_id) if assignment.team_id else None
    is_team_leader = user.is_worker and team is not None and team.leader_id == user.id
    if not is_employer and not is_team_leader:
        raise AppError(403, "FORBIDDEN")
    if assignment.status != "in_progress":
        raise AppError(400, "INVALID_ASSIGNMENT_STATE")

    job = db.get(Job, assignment.job_id)
    if job is None:
        raise AppError(404, "NOT_FOUND")
    now = datetime.now(timezone.utc)
    previous_assignment_status = assignment.status
    previous_job_status = job.status
    assignment.status = "completed"
    assignment.completed_at = now
    job.status = "completed"
    _assignment_audit(
        db,
        user,
        "assignment.status.completed",
        assignment,
        {"status": previous_assignment_status},
        {"status": assignment.status, "completed_at": now.isoformat()},
    )
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action="job.status.completed",
            entity_type="job",
            entity_id=job.id,
            before={"status": previous_job_status},
            after={"status": job.status},
        )
    )
    for party_id in _assignment_party_ids(db, assignment):
        notification_service.create_notification(
            db,
            user_id=party_id,
            notif_type="assignment_completed",
            title="काम पूरा हुआ",
            body=job.title or job.area,
            entity_type="assignment",
            entity_id=assignment.id,
        )
        notification_service.create_notification(
            db,
            user_id=party_id,
            notif_type="rating_prompt",
            title="काम का अनुभव बताएं",
            body=job.title or job.area,
            entity_type="assignment",
            entity_id=assignment.id,
        )
    db.commit()
    db.refresh(assignment)
    return get_assignment(db, user, assignment.id)
