"""Assignment creation and team approval for Phase 3."""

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
    Job,
    JobApplication,
    Team,
    TeamMember,
    User,
)
from app.services import notification_service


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

    members = db.scalars(
        select(AssignmentMember).where(AssignmentMember.assignment_id == assignment.id)
    ).all()
    return {
        "id": str(assignment.id),
        "job_id": str(assignment.job_id),
        "employer_id": str(assignment.employer_id),
        "team_id": str(assignment.team_id) if assignment.team_id else None,
        "status": assignment.status,
        "member_ids": [str(member.worker_id) for member in members],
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
