"""Team lifecycle, invitations, suggestions, and audit rules."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import (
    AuditLog,
    Job,
    JobApplication,
    Team,
    TeamInvitation,
    TeamMember,
    User,
    WorkerAvailability,
    WorkerProfile,
)
from app.services import matching_service, notification_service


def _require_worker(db: Session, user: User) -> WorkerProfile:
    if not user.is_worker:
        raise AppError(403, "ROLE_NOT_ENABLED")
    profile = db.get(WorkerProfile, user.id)
    if not profile:
        raise AppError(403, "ROLE_NOT_ENABLED")
    return profile


def _audit(db: Session, user: User, action: str, team: Team, before: dict, after: dict) -> None:
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="user",
            action=action,
            entity_type="team",
            entity_id=team.id,
            before=before,
            after=after,
        )
    )


def _team_to_dict(db: Session, team: Team) -> dict:
    leader = db.get(User, team.leader_id)
    members = db.execute(
        select(TeamMember, User, WorkerProfile)
        .join(User, User.id == TeamMember.worker_id)
        .join(WorkerProfile, WorkerProfile.user_id == TeamMember.worker_id)
        .where(TeamMember.team_id == team.id)
    ).all()
    invitations = db.scalars(
        select(TeamInvitation).where(TeamInvitation.team_id == team.id)
    ).all()

    member_rows = []
    for member, member_user, profile in members:
        member_rows.append(
            {
                "worker_id": str(member.worker_id),
                "full_name": member_user.full_name,
                "area": profile.area,
                "rating_avg": float(profile.rating_avg or 0),
                "experience_years": float(profile.experience_years or 0),
                "role": member.role,
                "joined_at": member.joined_at.isoformat() if member.joined_at else None,
            }
        )

    invitation_rows = []
    for invite in invitations:
        invited = db.get(User, invite.invited_worker_id)
        invitation_rows.append(
            {
                "id": str(invite.id),
                "worker_id": str(invite.invited_worker_id),
                "worker_name": invited.full_name if invited else None,
                "status": invite.status,
                "expires_at": invite.expires_at.isoformat() if invite.expires_at else None,
                "responded_at": invite.responded_at.isoformat() if invite.responded_at else None,
            }
        )

    job = db.get(Job, team.job_id)
    return {
        "id": str(team.id),
        "job_id": str(team.job_id),
        "job_title": job.title if job else None,
        "job_area": job.area if job else None,
        "offered_wage": float(job.offered_wage) if job and job.offered_wage is not None else None,
        "leader_id": str(team.leader_id),
        "leader_name": leader.full_name if leader else None,
        "target_size": team.target_size,
        "status": team.status,
        "members": member_rows,
        "invitations": invitation_rows,
        "created_at": team.created_at.isoformat() if team.created_at else None,
    }


def create_team(db: Session, user: User, job_id: UUID, target_size: int) -> dict:
    _require_worker(db, user)
    if target_size < 2:
        raise AppError(422, "INVALID_TEAM_SIZE")

    application = db.scalar(
        select(JobApplication).where(
            JobApplication.job_id == job_id,
            JobApplication.worker_id == user.id,
            JobApplication.status.in_(["submitted", "shortlisted"]),
        )
    )
    if not application:
        raise AppError(409, "TEAM_LEADER_MUST_HAVE_APPLIED")

    existing = db.scalars(
        select(Team)
        .join(TeamMember, TeamMember.team_id == Team.id)
        .where(
            Team.job_id == job_id,
            TeamMember.worker_id == user.id,
            Team.status.in_(["forming", "ready", "submitted", "approved"]),
        )
    ).first()
    if existing:
        raise AppError(409, "WORKER_ALREADY_HAS_TEAM")

    job = db.get(Job, job_id)
    if not job:
        raise AppError(404, "NOT_FOUND")
    if job.status not in ("published", "partially_filled"):
        raise AppError(400, "INVALID_JOB_STATE")

    team = Team(job_id=job_id, leader_id=user.id, target_size=target_size, status="forming")
    db.add(team)
    db.flush()
    db.add(TeamMember(team_id=team.id, worker_id=user.id, role="leader"))
    application.team_id = team.id
    _audit(db, user, "team.created", team, {}, {"status": "forming", "target_size": target_size})
    db.commit()
    db.refresh(team)
    return _team_to_dict(db, team)


def get_team(db: Session, user: User, team_id: UUID) -> dict:
    team = db.get(Team, team_id)
    if not team:
        raise AppError(404, "NOT_FOUND")
    job = db.get(Job, team.job_id)
    is_member = db.get(TeamMember, (team_id, user.id)) is not None
    if not is_member and (not user.is_employer or not job or job.employer_id != user.id):
        raise AppError(403, "FORBIDDEN")
    return _team_to_dict(db, team)


def get_my_teams(db: Session, user: User) -> list[dict]:
    _require_worker(db, user)
    teams = db.scalars(
        select(Team)
        .join(TeamMember, TeamMember.team_id == Team.id)
        .where(TeamMember.worker_id == user.id)
        .order_by(Team.created_at.desc())
    ).unique().all()
    return [_team_to_dict(db, team) for team in teams]


def get_job_teams(db: Session, user: User, job_id: UUID) -> list[dict]:
    job = db.get(Job, job_id)
    if not job:
        raise AppError(404, "NOT_FOUND")
    if not user.is_employer or job.employer_id != user.id:
        raise AppError(403, "FORBIDDEN")
    teams = db.scalars(select(Team).where(Team.job_id == job_id).order_by(Team.created_at.desc())).all()
    return [_team_to_dict(db, team) for team in teams]


def get_my_invitations(db: Session, user: User) -> list[dict]:
    _require_worker(db, user)
    now = datetime.now(timezone.utc)
    invitations = db.scalars(
        select(TeamInvitation)
        .where(
            TeamInvitation.invited_worker_id == user.id,
            TeamInvitation.status == "pending",
        )
        .order_by(TeamInvitation.created_at.desc())
    ).all()
    rows = []
    for invite in invitations:
        team = db.get(Team, invite.team_id)
        inviter = db.get(User, invite.invited_by)
        job = db.get(Job, team.job_id) if team else None
        rows.append(
            {
                "id": str(invite.id),
                "team_id": str(invite.team_id),
                "inviter_name": inviter.full_name if inviter else None,
                "job_id": str(team.job_id) if team else None,
                "job_title": job.title if job else None,
                "job_area": job.area if job else None,
                "offered_wage": float(job.offered_wage) if job and job.offered_wage is not None else None,
                "status": "expired" if invite.expires_at and invite.expires_at <= now else invite.status,
                "expires_at": invite.expires_at.isoformat() if invite.expires_at else None,
            }
        )
    return rows


def get_suggestions(db: Session, user: User, team_id: UUID) -> list[dict]:
    team = db.get(Team, team_id)
    if not team:
        raise AppError(404, "NOT_FOUND")
    if team.leader_id != user.id:
        raise AppError(403, "FORBIDDEN")
    job = db.get(Job, team.job_id)
    if not job:
        raise AppError(404, "NOT_FOUND")

    ranked = matching_service.find_matching_workers(db, job)
    applied_ids = set(
        str(row.worker_id)
        for row in db.scalars(
            select(JobApplication).where(
                JobApplication.job_id == job.id,
                JobApplication.status.in_(["submitted", "shortlisted"]),
            )
        ).all()
    )
    # Exclude the leader, all current/pending team members, and workers already active on a team for this job.
    occupied_ids = set(
        str(row[0])
        for row in db.execute(
            select(TeamMember.worker_id)
            .join(Team, Team.id == TeamMember.team_id)
            .where(
                Team.job_id == job.id,
                Team.status.in_(["forming", "ready", "submitted", "approved"]),
            )
        ).all()
    )

    suggestions = []
    for ranked_worker in ranked:
        worker_id = ranked_worker["worker_id"]
        if worker_id not in applied_ids or worker_id in occupied_ids:
            continue
        profile = db.get(WorkerProfile, UUID(worker_id))
        bonus = 0.0
        if profile and job.area and profile.area and profile.area.strip().lower() == job.area.strip().lower():
            bonus += 15.0
        slots = db.scalars(select(WorkerAvailability).where(WorkerAvailability.worker_id == UUID(worker_id))).all()
        if job.start_time and job.end_time:
            for slot in slots:
                if slot.start_time <= job.start_time and slot.end_time >= job.end_time:
                    bonus += 10.0
                    break
        suggestions.append(
            {
                **ranked_worker,
                "team_bonus": round(bonus, 2),
                "suggestion_score": round(float(ranked_worker["match_score"]) + bonus, 2),
            }
        )
    suggestions.sort(key=lambda row: row["suggestion_score"], reverse=True)
    return suggestions


def invite_worker(db: Session, user: User, team_id: UUID, worker_id: UUID) -> dict:
    team = db.get(Team, team_id)
    if not team:
        raise AppError(404, "NOT_FOUND")
    if team.leader_id != user.id:
        raise AppError(403, "FORBIDDEN")
    if team.status not in ("forming", "ready"):
        raise AppError(400, "INVALID_TEAM_STATE")

    member_count = db.scalar(
        select(func.count())
        .select_from(TeamMember)
        .where(TeamMember.team_id == team.id)
    ) or 0
    if member_count >= team.target_size:
        raise AppError(409, "TEAM_SIZE_LIMIT")

    application = db.scalar(
        select(JobApplication).where(
            JobApplication.job_id == team.job_id,
            JobApplication.worker_id == worker_id,
            JobApplication.status.in_(["submitted", "shortlisted"]),
        )
    )
    if not application:
        raise AppError(409, "INVITED_WORKER_MUST_HAVE_APPLIED")

    if db.get(TeamMember, (team.id, worker_id)):
        raise AppError(409, "ALREADY_TEAM_MEMBER")

    active_team = db.scalar(
        select(Team.id)
        .join(TeamMember, TeamMember.team_id == Team.id)
        .where(
            Team.job_id == team.job_id,
            TeamMember.worker_id == worker_id,
            Team.status.in_(["forming", "ready", "submitted", "approved"]),
            Team.id != team.id,
        )
    )
    if active_team:
        raise AppError(409, "WORKER_ALREADY_HAS_TEAM")

    existing = db.scalar(
        select(TeamInvitation).where(
            TeamInvitation.team_id == team.id,
            TeamInvitation.invited_worker_id == worker_id,
        )
    )
    if existing:
        if existing.status == "pending":
            raise AppError(409, "INVITATION_ALREADY_PENDING")
        raise AppError(409, "INVITATION_ALREADY_RESPONDED")

    invite = TeamInvitation(
        team_id=team.id,
        invited_worker_id=worker_id,
        invited_by=user.id,
        status="pending",
        expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
    )
    db.add(invite)
    db.flush()
    _audit(db, user, "team.invitation.created", team, {}, {"invitation_id": str(invite.id), "worker_id": str(worker_id), "status": "pending"})
    notification_service.create_notification(
        db,
        user_id=worker_id,
        notif_type="team_invitation_received",
        title="टीम से आमंत्रण",
        body="एक टीम ने आपको इस काम के लिए आमंत्रित किया",
        entity_type="team_invitation",
        entity_id=invite.id,
    )
    db.commit()
    db.refresh(invite)
    return {
        "id": str(invite.id),
        "team_id": str(invite.team_id),
        "worker_id": str(invite.invited_worker_id),
        "status": invite.status,
        "expires_at": invite.expires_at.isoformat(),
    }


def respond_to_invitation(db: Session, user: User, invitation_id: UUID, decision: str) -> dict:
    invite = db.get(TeamInvitation, invitation_id)
    if not invite:
        raise AppError(404, "NOT_FOUND")
    if invite.invited_worker_id != user.id:
        raise AppError(403, "FORBIDDEN")
    if decision not in ("accept", "reject"):
        raise AppError(422, "INVALID_INVITATION_DECISION")
    if invite.status != "pending":
        raise AppError(400, "INVALID_INVITATION_STATE")
    if invite.expires_at and invite.expires_at <= datetime.now(timezone.utc):
        invite.status = "expired"
        invite.responded_at = datetime.now(timezone.utc)
        team = db.get(Team, invite.team_id)
        _audit(db, user, "team.invitation.expired", team, {"status": "pending"}, {"status": "expired"})
        db.commit()
        raise AppError(410, "INVITATION_EXPIRED")

    team = db.get(Team, invite.team_id)
    if team.status not in ("forming", "ready"):
        raise AppError(400, "INVALID_TEAM_STATE")

    before = {"status": invite.status}
    now = datetime.now(timezone.utc)
    if decision == "accept":
        active_team = db.scalar(
            select(Team.id)
            .join(TeamMember, TeamMember.team_id == Team.id)
            .where(
                Team.job_id == team.job_id,
                TeamMember.worker_id == user.id,
                Team.status.in_(["forming", "ready", "submitted", "approved"]),
                Team.id != team.id,
            )
        )
        if active_team:
            raise AppError(409, "WORKER_ALREADY_HAS_TEAM")
        member_count = db.scalar(
            select(func.count())
            .select_from(TeamMember)
            .where(TeamMember.team_id == team.id)
        ) or 0
        if member_count >= team.target_size:
            raise AppError(409, "TEAM_SIZE_LIMIT")

        db.add(TeamMember(team_id=team.id, worker_id=user.id, role="member"))
        invite.status = "accepted"
        invite.responded_at = now
        application = db.scalar(
            select(JobApplication).where(
                JobApplication.job_id == team.job_id,
                JobApplication.worker_id == user.id,
            )
        )
        if application:
            application.team_id = team.id

        member_count += 1
        previous_team_status = team.status
        if member_count >= team.target_size:
            team.status = "ready"
        _audit(db, user, "team.invitation.accepted", team, before, {"status": "accepted"})
        if team.status != previous_team_status:
            _audit(db, user, "team.status.ready", team, {"status": previous_team_status}, {"status": "ready"})

        notification_service.create_notification(
            db,
            user_id=team.leader_id,
            notif_type="team_invitation_answered",
            title="टीम आमंत्रण का जवाब",
            body=f"{user.full_name} टीम में शामिल हुए",
            entity_type="team_invitation",
            entity_id=invite.id,
        )
        result_status = "accepted"
    else:
        invite.status = "rejected"
        invite.responded_at = now
        _audit(db, user, "team.invitation.rejected", team, before, {"status": "rejected"})
        notification_service.create_notification(
            db,
            user_id=team.leader_id,
            notif_type="team_invitation_answered",
            title="टीम आमंत्रण का जवाब",
            body=f"{user.full_name} ने टीम आमंत्रण अस्वीकार किया",
            entity_type="team_invitation",
            entity_id=invite.id,
        )
        result_status = "rejected"

    db.commit()
    db.refresh(invite)
    return {"id": str(invite.id), "status": result_status}


def cancel_invitation(db: Session, user: User, invitation_id: UUID) -> dict:
    invite = db.get(TeamInvitation, invitation_id)
    if not invite:
        raise AppError(404, "NOT_FOUND")
    team = db.get(Team, invite.team_id)
    if team.leader_id != user.id:
        raise AppError(403, "FORBIDDEN")
    if invite.status != "pending":
        raise AppError(400, "INVALID_INVITATION_STATE")
    invite.status = "cancelled"
    invite.responded_at = datetime.now(timezone.utc)
    _audit(db, user, "team.invitation.cancelled", team, {"status": "pending"}, {"status": "cancelled"})
    db.commit()
    db.refresh(invite)
    return {"id": str(invite.id), "status": invite.status}


def submit_team(db: Session, user: User, team_id: UUID) -> dict:
    team = db.get(Team, team_id)
    if not team:
        raise AppError(404, "NOT_FOUND")
    if team.leader_id != user.id:
        raise AppError(403, "FORBIDDEN")
    if team.status != "ready":
        raise AppError(400, "TEAM_NOT_READY")
    previous = team.status
    team.status = "submitted"
    _audit(db, user, "team.status.submitted", team, {"status": previous}, {"status": "submitted"})
    job = db.get(Job, team.job_id)
    notification_service.create_notification(
        db,
        user_id=job.employer_id,
        notif_type="team_submitted",
        title="टीम जमा की गई",
        body="एक टीम ने आपके काम के लिए आवेदन जमा किया",
        entity_type="team",
        entity_id=team.id,
    )
    db.commit()
    db.refresh(team)
    return _team_to_dict(db, team)

