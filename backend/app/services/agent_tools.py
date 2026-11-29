"""Role- and state-filtered agent tools backed by existing business services."""

from __future__ import annotations

import hashlib
import re
import secrets
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.errors import AppError, localize
from app.models import (
    Assignment,
    AssignmentMember,
    AuditLog,
    EmployerProfile,
    Job,
    JobApplication,
    PendingAction,
    PriceProposal,
    Skill,
    Team,
    TeamInvitation,
    User,
)
from app.services import (
    agreement_service,
    assignment_service,
    job_service,
    location_service,
    profile_service,
    rating_service,
    team_service,
)

PENDING_ACTION_TTL = timedelta(minutes=5)
MOBILE_PATTERN = re.compile(r"(?<!\d)(?:\+?91[ -]?)?[6-9]\d{9}(?!\d)")
GATED_TOOLS = {
    "publish_job",
    "respond_to_invitation",
    "approve_team",
    "confirm_assignment",
    "submit_price_proposal",
    "confirm_price",
    "complete_job",
    "submit_rating",
}
AGENT_WRITE_TOOLS = {
    "update_profile",
    "update_skills",
    "create_job_draft",
    "apply_for_job",
    "create_team",
    "invite_worker",
    "publish_job",
    "respond_to_invitation",
    "approve_team",
    "confirm_assignment",
    "submit_price_proposal",
    "confirm_price",
    "complete_job",
    "submit_rating",
}


class StrictArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EmptyArgs(StrictArgs):
    pass


class WorkerProfileArgs(StrictArgs):
    full_name: str | None = None
    language: Literal["hi", "mr", "en"] | None = None
    experience_years: float | None = Field(default=None, ge=0, le=80)
    preferred_wage: float | None = Field(default=None, gt=0)
    preferred_wage_type: str | None = None
    max_distance_km: int | None = Field(default=None, ge=1, le=500)
    open_to_teams: bool | None = None
    languages: list[str] | None = None
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    area: str | None = None
    city: str | None = None
    address_text: str | None = None
    availability_status: Literal["available", "busy", "offline"] | None = None


class EmployerProfileArgs(StrictArgs):
    full_name: str | None = None
    language: Literal["hi", "mr", "en"] | None = None
    business_name: str | None = None
    employer_type: Literal["individual", "contractor", "company"] | None = None
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    area: str | None = None
    city: str | None = None
    address_text: str | None = None


class AvailabilityArgs(StrictArgs):
    weekday: int | None = Field(default=None, ge=0, le=6)
    on_date: date | None = None
    start_time: str
    end_time: str


class BothProfileArgs(StrictArgs):
    profile_role: Literal["worker", "employer"]
    full_name: str | None = None
    language: Literal["hi", "mr", "en"] | None = None
    experience_years: float | None = Field(default=None, ge=0, le=80)
    preferred_wage: float | None = Field(default=None, gt=0)
    preferred_wage_type: str | None = None
    max_distance_km: int | None = Field(default=None, ge=1, le=500)
    open_to_teams: bool | None = None
    languages: list[str] | None = None
    employer_type: Literal["individual", "contractor", "company"] | None = None
    business_name: str | None = None
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    area: str | None = None
    city: str | None = None
    address_text: str | None = None
    availability_status: Literal["available", "busy", "offline"] | None = None
    availability: list[AvailabilityArgs] | None = None


class WorkerProfileWithAvailabilityArgs(WorkerProfileArgs):
    availability: list[AvailabilityArgs] | None = None


class SkillItemArgs(StrictArgs):
    skill_id: int
    custom_label: str | None = None
    years: float = Field(default=0, ge=0, le=80)
    is_primary: bool = False


class UpdateSkillsArgs(StrictArgs):
    skills: list[SkillItemArgs] = Field(min_length=1)


class CreateJobDraftArgs(StrictArgs):
    job_id: UUID | None = None
    skill_id: int | None = None
    title: str | None = None
    description: str | None = None
    workers_required: int | None = Field(default=None, ge=1, le=10000)
    work_date: date | None = None
    end_date: date | None = None
    start_time: str | None = None
    end_time: str | None = None
    offered_wage: Decimal | None = Field(default=None, gt=0)
    wage_type: Literal["per_day", "per_hour", "per_unit", "fixed_project"] | None = None
    payment_basis: Literal["per_worker", "per_team", "per_unit", "fixed_project"] | None = None
    min_experience_years: float | None = Field(default=None, ge=0, le=80)
    area: str | None = None
    city: str | None = None
    address_text: str | None = None


class PublishJobArgs(StrictArgs):
    job_id: UUID


class SearchJobsArgs(StrictArgs):
    skill: str | None = None
    radius_km: float | None = Field(default=None, gt=0, le=500)
    work_date: date | None = None


class JobIdArgs(StrictArgs):
    job_id: UUID


class ApplyForJobArgs(JobIdArgs):
    message: str | None = Field(default=None, max_length=1000)


class CreateTeamArgs(JobIdArgs):
    target_size: int = Field(ge=2, le=100)


class InviteWorkerArgs(StrictArgs):
    team_id: UUID
    worker_id: UUID


class RespondInvitationArgs(StrictArgs):
    invitation_id: UUID
    decision: Literal["accept", "reject"]


class TeamIdArgs(StrictArgs):
    team_id: UUID


class AssignmentIdArgs(StrictArgs):
    assignment_id: UUID


class SubmitProposalArgs(AssignmentIdArgs):
    amount: Decimal = Field(gt=0)
    wage_type: Literal["per_day", "per_hour", "per_unit", "fixed_project"]
    payment_basis: Literal["per_worker", "per_team", "per_unit", "fixed_project"]
    unit_label: str | None = Field(default=None, max_length=80)


class ConfirmPriceArgs(StrictArgs):
    proposal_id: UUID
    amount: Decimal = Field(gt=0)
    payment_basis: Literal["per_worker", "per_team", "per_unit", "fixed_project"]


class RatingArgs(AssignmentIdArgs):
    reviewee_id: UUID
    overall: int = Field(ge=1, le=5)
    categories: dict[str, bool] = Field(default_factory=dict)
    comment: str | None = Field(default=None, max_length=2000)


class GetRatingsArgs(StrictArgs):
    profile_role: Literal["worker", "employer"] | None = None


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    args_model: type[BaseModel]


@dataclass
class ToolExecution:
    result: dict[str, Any]
    pending_action: dict[str, Any] | None = None
    ui_hints: dict[str, Any] | None = None


TOOL_SPECS: dict[str, ToolSpec] = {
    "get_user_profile": ToolSpec("get_user_profile", "Read the current user's own profile. Never returns mobile numbers.", EmptyArgs),
    "update_profile": ToolSpec("update_profile", "Update the current user's own profile only.", WorkerProfileWithAvailabilityArgs),
    "update_skills": ToolSpec("update_skills", "Replace the current worker's skill list.", UpdateSkillsArgs),
    "create_job_draft": ToolSpec("create_job_draft", "Create or update the current employer's job draft. Never invent missing fields.", CreateJobDraftArgs),
    "publish_job": ToolSpec("publish_job", "Request publication of an owned, complete draft. Requires user confirmation.", PublishJobArgs),
    "search_jobs": ToolSpec("search_jobs", "Search open jobs for the current worker.", SearchJobsArgs),
    "find_workers": ToolSpec("find_workers", "Find ranked workers for an employer-owned job.", JobIdArgs),
    "apply_for_job": ToolSpec("apply_for_job", "Apply the current worker to an open job.", ApplyForJobArgs),
    "create_team": ToolSpec("create_team", "Create a team for a job the current worker has applied to.", CreateTeamArgs),
    "invite_worker": ToolSpec("invite_worker", "Invite a worker to the current user's team.", InviteWorkerArgs),
    "respond_to_invitation": ToolSpec("respond_to_invitation", "Accept or reject an invitation addressed to the current user. Requires confirmation.", RespondInvitationArgs),
    "approve_team": ToolSpec("approve_team", "Approve a submitted team for an employer-owned job. Requires confirmation.", TeamIdArgs),
    "confirm_assignment": ToolSpec("confirm_assignment", "Accept the current worker's selected assignment. Requires confirmation.", AssignmentIdArgs),
    "submit_price_proposal": ToolSpec("submit_price_proposal", "Submit a price proposal. Payment basis is required and requires confirmation.", SubmitProposalArgs),
    "confirm_price": ToolSpec("confirm_price", "Confirm the other party's exact pending proposal. Requires confirmation.", ConfirmPriceArgs),
    "get_agreement_status": ToolSpec("get_agreement_status", "Read agreement and proposal history for an assignment the current user belongs to.", AssignmentIdArgs),
    "complete_job": ToolSpec("complete_job", "Mark an in-progress assignment complete. Requires confirmation.", AssignmentIdArgs),
    "submit_rating": ToolSpec("submit_rating", "Submit a rating for a completed assignment. Requires confirmation.", RatingArgs),
    "get_user_ratings": ToolSpec("get_user_ratings", "Read published ratings for the current user's own profile.", GetRatingsArgs),
}


def available_tool_names(db: Session, user: User) -> set[str]:
    available = {"get_user_profile", "get_user_ratings"}
    if user.is_worker:
        available.update({"update_profile", "update_skills"})
        if _exists(db, select(Job.id).where(Job.status.in_(("published", "partially_filled")))):
            available.update({"search_jobs", "apply_for_job"})
        if _exists(
            db,
            select(JobApplication.id).where(
                JobApplication.worker_id == user.id,
                JobApplication.status.in_(("submitted", "shortlisted")),
            ),
        ):
            available.add("create_team")
        if _exists(
            db,
            select(Team.id).where(
                Team.leader_id == user.id,
                Team.status.in_(("forming", "ready")),
            ),
        ):
            available.add("invite_worker")
        if _exists(
            db,
            select(TeamInvitation.id).where(
                TeamInvitation.invited_worker_id == user.id,
                TeamInvitation.status == "pending",
            ),
        ):
            available.add("respond_to_invitation")
        if _exists(
            db,
            select(Assignment.id)
            .join(AssignmentMember, AssignmentMember.assignment_id == Assignment.id)
            .where(
                AssignmentMember.worker_id == user.id,
                AssignmentMember.accepted_at.is_(None),
                Assignment.status == "pending_confirmation",
            ),
        ):
            available.add("confirm_assignment")
        worker_assignments = (
            select(Assignment.id)
            .join(AssignmentMember, AssignmentMember.assignment_id == Assignment.id)
            .where(
                AssignmentMember.worker_id == user.id,
                Assignment.status.in_(("contacts_unlocked", "negotiating", "agreement_confirmed", "assigned")),
            )
        )
        if _exists(db, worker_assignments):
            available.update({"submit_price_proposal", "get_agreement_status"})
        if _has_pending_proposal(db, worker=True, user_id=user.id):
            available.add("confirm_price")
        if _exists(
            db,
            select(Assignment.id)
            .join(AssignmentMember, AssignmentMember.assignment_id == Assignment.id)
            .join(Team, Team.id == Assignment.team_id)
            .where(
                Team.leader_id == user.id,
                Assignment.status == "in_progress",
            ),
        ):
            available.add("complete_job")
        if _exists(
            db,
            select(Assignment.id)
            .join(AssignmentMember, AssignmentMember.assignment_id == Assignment.id)
            .where(
                AssignmentMember.worker_id == user.id,
                AssignmentMember.accepted_at.is_not(None),
                Assignment.status == "completed",
            ),
        ):
            available.add("submit_rating")

    if user.is_employer:
        available.update({"update_profile", "create_job_draft"})
        if _exists(
            db,
            select(Job.id).where(Job.employer_id == user.id, Job.status == "draft"),
        ):
            available.add("publish_job")
        if _exists(
            db,
            select(Job.id).where(
                Job.employer_id == user.id,
                Job.status.in_(("published", "partially_filled")),
            ),
        ):
            available.add("find_workers")
        if _exists(
            db,
            select(Team.id)
            .join(Job, Job.id == Team.job_id)
            .where(Job.employer_id == user.id, Team.status == "submitted"),
        ):
            available.add("approve_team")
        employer_assignments = select(Assignment.id).where(
            Assignment.employer_id == user.id,
            Assignment.status.in_(("contacts_unlocked", "negotiating", "agreement_confirmed", "assigned")),
        )
        if _exists(db, employer_assignments):
            available.update({"submit_price_proposal", "get_agreement_status"})
        if _has_pending_proposal(db, worker=False, user_id=user.id):
            available.add("confirm_price")
        if _exists(
            db,
            select(Assignment.id).where(
                Assignment.employer_id == user.id,
                Assignment.status == "in_progress",
            ),
        ):
            available.add("complete_job")
        if _exists(
            db,
            select(Assignment.id)
            .join(AssignmentMember, AssignmentMember.assignment_id == Assignment.id)
            .where(
                Assignment.employer_id == user.id,
                AssignmentMember.accepted_at.is_not(None),
                Assignment.status == "completed",
            ),
        ):
            available.add("submit_rating")

    return available


def tool_declarations(db: Session, user: User) -> list[dict[str, Any]]:
    allowed = available_tool_names(db, user)
    skills = db.scalars(select(Skill).order_by(Skill.id)).all()
    declarations = []
    for name, spec in TOOL_SPECS.items():
        if name not in allowed:
            continue
        model = _args_model_for_user(name, user)
        schema = _gemini_schema(model.model_json_schema())
        if name in {"create_job_draft", "update_skills"}:
            _set_skill_enum(schema, skills)
        declarations.append(
            {
                "type": "function",
                "name": name,
                "description": spec.description,
                "parameters": schema,
            }
        )
    return declarations


def validate_tool_arguments(name: str, user: User, arguments: Any) -> BaseModel:
    if name not in TOOL_SPECS:
        raise AppError(422, "INVALID_AGENT_TOOL")
    if not isinstance(arguments, dict):
        raise AppError(422, "INVALID_AGENT_TOOL")
    return _args_model_for_user(name, user).model_validate(arguments)


async def execute_tool(
    db: Session,
    user: User,
    name: str,
    arguments: BaseModel,
    context: dict[str, Any],
) -> ToolExecution:
    if name not in available_tool_names(db, user):
        raise AppError(403, "AGENT_TOOL_NOT_ALLOWED")
    payload = arguments.model_dump(mode="json", exclude_unset=True)

    if name in GATED_TOOLS:
        readback = _confirmation_readback(db, user, name, payload)
        pending = create_pending_action(db, user, name, payload, readback)
        return ToolExecution(
            result={"pending_action": True, "readback": readback},
            pending_action=pending,
        )

    if name == "get_user_profile":
        result: dict[str, Any] = {}
        if user.is_worker:
            result["worker"] = profile_service.get_worker_profile(db, user)
        if user.is_employer:
            result["employer"] = profile_service.get_employer_profile(db, user)
        return ToolExecution(result=_safe_result(result))
    if name == "get_user_ratings":
        args = arguments
        assert isinstance(args, GetRatingsArgs)
        role = args.profile_role
        if role is None:
            role = "worker" if user.is_worker else "employer"
        result = rating_service.get_user_ratings(db, user.id, role)
        return ToolExecution(result=_safe_result(result))
    if name == "update_profile":
        _add_agent_audit(db, user, name, payload)
        result = _dispatch_profile_update(db, user, arguments)
        return ToolExecution(result=_safe_result(result))
    if name == "update_skills":
        args = arguments
        assert isinstance(args, UpdateSkillsArgs)
        _add_agent_audit(db, user, name, payload)
        result = profile_service.replace_worker_skills(
            db,
            user,
            [item.model_dump(mode="json") for item in args.skills],
        )
        return ToolExecution(result={"skills": _safe_result(result)})
    if name == "create_job_draft":
        args = arguments
        assert isinstance(args, CreateJobDraftArgs)
        draft = await _create_or_update_job_draft(db, user, args, context)
        if draft.get("job_draft"):
            context["active_draft_id"] = draft["job_draft"]["id"]
        return ToolExecution(result=_safe_result(draft), ui_hints={"job_draft": draft.get("job_draft")})
    if name == "search_jobs":
        args = arguments
        assert isinstance(args, SearchJobsArgs)
        skill_slug = _resolve_skill_slug(db, args.skill) if args.skill else None
        return ToolExecution(
            result={
                "jobs": _safe_result(
                    job_service.search_jobs(
                        db,
                        user,
                        skill_param=skill_slug,
                        radius_km=args.radius_km,
                        work_date=args.work_date,
                    )
                )
            }
        )
    if name == "find_workers":
        args = arguments
        assert isinstance(args, JobIdArgs)
        return ToolExecution(result={"workers": _safe_result(job_service.get_job_matches(db, user, args.job_id))})
    if name == "apply_for_job":
        args = arguments
        assert isinstance(args, ApplyForJobArgs)
        _add_agent_audit(db, user, name, payload)
        return ToolExecution(result=_safe_result(job_service.apply_for_job(db, user, args.job_id, args.message)))
    if name == "create_team":
        args = arguments
        assert isinstance(args, CreateTeamArgs)
        _add_agent_audit(db, user, name, payload)
        return ToolExecution(result=_safe_result(team_service.create_team(db, user, args.job_id, args.target_size)))
    if name == "invite_worker":
        args = arguments
        assert isinstance(args, InviteWorkerArgs)
        _add_agent_audit(db, user, name, payload)
        return ToolExecution(result=_safe_result(team_service.invite_worker(db, user, args.team_id, args.worker_id)))
    if name == "get_agreement_status":
        args = arguments
        assert isinstance(args, AssignmentIdArgs)
        return ToolExecution(result=_safe_result(agreement_service.get_agreement_history(db, user, args.assignment_id)))

    raise AppError(422, "INVALID_AGENT_TOOL")


def create_pending_action(
    db: Session,
    user: User,
    tool_name: str,
    payload: dict[str, Any],
    readback: str,
) -> dict[str, Any]:
    raw_token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + PENDING_ACTION_TTL
    action = PendingAction(
        token=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
        user_id=user.id,
        tool_name=tool_name,
        payload=payload,
        readback=readback,
        status="pending",
        expires_at=expires_at,
    )
    db.add(action)
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="agent",
            action="agent.pending_action.created",
            entity_type="agent_action",
            before={},
            after={"tool_name": tool_name, "expires_at": expires_at.isoformat()},
        )
    )
    db.commit()
    return {
        "token": raw_token,
        "tool_name": tool_name,
        "readback": readback,
        "expires_at": expires_at.isoformat(),
    }


def get_pending_action(db: Session, user: User, raw_token: str) -> PendingAction:
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    action = db.scalar(
        select(PendingAction).where(PendingAction.token == token_hash).with_for_update()
    )
    if action is None or action.user_id != user.id:
        raise AppError(404, "PENDING_ACTION_NOT_FOUND")
    if action.status != "pending":
        raise AppError(409, "ACTION_ALREADY_RESOLVED")
    if action.expires_at <= datetime.now(timezone.utc):
        action.status = "expired"
        action.resolved_at = datetime.now(timezone.utc)
        db.commit()
        raise AppError(410, "ACTION_EXPIRED")
    return action


def execute_pending_action(db: Session, user: User, action: PendingAction) -> dict[str, Any]:
    tool_name = action.tool_name
    payload = action.payload or {}
    args = validate_tool_arguments(tool_name, user, payload)
    _add_agent_audit(db, user, tool_name, payload, action="confirmed")
    result: dict[str, Any]

    if tool_name == "publish_job":
        parsed = args
        assert isinstance(parsed, PublishJobArgs)
        job = db.get(Job, parsed.job_id)
        if not job or job.employer_id != user.id:
            raise AppError(403, "FORBIDDEN")
        if not job.offered_wage or not job.wage_type or not job.payment_basis:
            raise AppError(422, "JOB_DETAILS_REQUIRED", details={"missing_fields": _missing_publication_fields(job)})
        result = job_service.publish_job(db, user, parsed.job_id)
    elif tool_name == "respond_to_invitation":
        parsed = args
        assert isinstance(parsed, RespondInvitationArgs)
        result = team_service.respond_to_invitation(db, user, parsed.invitation_id, parsed.decision)
    elif tool_name == "approve_team":
        parsed = args
        assert isinstance(parsed, TeamIdArgs)
        result = assignment_service.approve_team(db, user, parsed.team_id)
    elif tool_name == "confirm_assignment":
        parsed = args
        assert isinstance(parsed, AssignmentIdArgs)
        result = assignment_service.accept_assignment(db, user, parsed.assignment_id)
    elif tool_name == "submit_price_proposal":
        parsed = args
        assert isinstance(parsed, SubmitProposalArgs)
        result = agreement_service.propose(
            db,
            user,
            assignment_id=parsed.assignment_id,
            amount=parsed.amount,
            wage_type=parsed.wage_type,
            payment_basis=parsed.payment_basis,
            unit_label=parsed.unit_label,
        )
    elif tool_name == "confirm_price":
        parsed = args
        assert isinstance(parsed, ConfirmPriceArgs)
        result = agreement_service.confirm(
            db,
            user,
            parsed.proposal_id,
            amount=parsed.amount,
            payment_basis=parsed.payment_basis,
        )
    elif tool_name == "complete_job":
        parsed = args
        assert isinstance(parsed, AssignmentIdArgs)
        result = assignment_service.complete_assignment(db, user, parsed.assignment_id)
    elif tool_name == "submit_rating":
        parsed = args
        assert isinstance(parsed, RatingArgs)
        result = rating_service.create_rating(
            db,
            user,
            assignment_id=parsed.assignment_id,
            reviewee_id=parsed.reviewee_id,
            overall=parsed.overall,
            categories=parsed.categories,
            comment=parsed.comment,
        )
    else:
        raise AppError(422, "INVALID_AGENT_TOOL")

    return _safe_result(result)


def _dispatch_profile_update(db: Session, user: User, arguments: BaseModel) -> dict[str, Any]:
    if user.is_worker and user.is_employer:
        if not isinstance(arguments, BothProfileArgs):
            raise AppError(422, "INVALID_PROFILE_ROLE")
        fields = arguments.model_dump(mode="python", exclude_unset=True, exclude={"profile_role"})
        worker_fields = set(WorkerProfileWithAvailabilityArgs.model_fields)
        employer_fields = set(EmployerProfileArgs.model_fields)
        allowed = worker_fields if arguments.profile_role == "worker" else employer_fields
        if set(fields) - allowed:
            raise AppError(422, "INVALID_PROFILE_ROLE")
        if arguments.profile_role == "worker":
            return profile_service.update_worker_profile(db, user, fields)
        return profile_service.update_employer_profile(db, user, fields)
    if user.is_worker:
        if not isinstance(arguments, WorkerProfileWithAvailabilityArgs):
            raise AppError(422, "INVALID_PROFILE_ROLE")
        return profile_service.update_worker_profile(
            db,
            user,
            arguments.model_dump(mode="python", exclude_unset=True),
        )
    if user.is_employer:
        if not isinstance(arguments, EmployerProfileArgs):
            raise AppError(422, "INVALID_PROFILE_ROLE")
        return profile_service.update_employer_profile(
            db,
            user,
            arguments.model_dump(mode="python", exclude_unset=True),
        )
    raise AppError(403, "ROLE_NOT_ENABLED")


async def _create_or_update_job_draft(
    db: Session,
    user: User,
    args: CreateJobDraftArgs,
    context: dict[str, Any],
) -> dict[str, Any]:
    existing_id = args.job_id or _context_uuid(context.get("active_draft_id"))
    updates = args.model_dump(mode="python", exclude_unset=True, exclude={"job_id"})
    location = None
    if args.area:
        locations = await location_service.search_locations(args.area)
        location = next(
            (item for item in locations if item["area"].casefold() == args.area.strip().casefold()),
            next(
                (item for item in locations if args.area.strip().casefold() in item["area"].casefold()),
                None,
            ),
        )
        if location is None:
            return {"missing_fields": ["work_location"], "area_requested": args.area}
        updates.update(
            {
                "area": location["area"],
                "city": args.city or location["city"],
                "lat": location["lat"],
                "lng": location["lng"],
            }
        )

    if existing_id:
        job = db.get(Job, existing_id)
        if job is None or job.employer_id != user.id:
            raise AppError(404, "NOT_FOUND")
        if job.status != "draft":
            raise AppError(400, "INVALID_JOB_STATE")
        if not updates:
            updates = {
                "skill_id": job.skill_id,
                "workers_required": job.workers_required,
                "work_date": job.work_date,
                "area": job.area,
                "city": job.city,
                "lat": job.lat,
                "lng": job.lng,
            }
        _add_agent_audit(db, user, "create_job_draft", {"job_id": str(existing_id), **args.model_dump(mode="json", exclude_unset=True)})
        draft = job_service.update_draft(db, user, existing_id, updates)
    else:
        employer_profile = db.get(EmployerProfile, user.id)
        area = args.area or (employer_profile.area if employer_profile else None)
        if area and location is None:
            locations = await location_service.search_locations(area)
            location = next(
                (item for item in locations if item["area"].casefold() == area.strip().casefold()),
                next(
                    (item for item in locations if area.strip().casefold() in item["area"].casefold()),
                    None,
                ),
            )
        missing = []
        if args.skill_id is None:
            missing.append("skill")
        if args.workers_required is None:
            missing.append("workers_required")
        if args.work_date is None:
            missing.append("work_date")
        if location is None:
            missing.append("work_location")
        if missing:
            return {"missing_fields": missing, "job_draft": None}

        updates.update(
            {
                "skill_id": args.skill_id,
                "workers_required": args.workers_required,
                "work_date": args.work_date,
                "lat": location["lat"],
                "lng": location["lng"],
                "area": location["area"],
                "city": args.city or location["city"],
            }
        )
        _add_agent_audit(db, user, "create_job_draft", args.model_dump(mode="json", exclude_unset=True))
        draft = job_service.create_draft(db, user, updates)

    missing_publication_fields = []
    if draft.get("offered_wage") is None:
        missing_publication_fields.append("offered_wage")
    if draft.get("wage_type") is None:
        missing_publication_fields.append("wage_type")
    if draft.get("payment_basis") is None:
        missing_publication_fields.append("payment_basis")
    return {"job_draft": draft, "missing_fields": missing_publication_fields}


def _confirmation_readback(db: Session, user: User, name: str, payload: dict[str, Any]) -> str:
    lang = user.language
    if name == "publish_job":
        job = db.get(Job, UUID(payload["job_id"]))
        if not job or job.employer_id != user.id:
            raise AppError(404, "NOT_FOUND")
        skill = db.get(Skill, job.skill_id)
        skill_name = (skill.name_hi if lang == "hi" else skill.name_mr if lang == "mr" else skill.name_en) if skill else ""
        basis = _basis_label(job.payment_basis, lang)
        date_text = job.work_date.isoformat()
        time_text = job.start_time.strftime("%H:%M") if job.start_time else ""
        if lang == "mr":
            return f"{job.workers_required} {skill_name} साठी {job.area}, {date_text} {time_text} येथे ₹{job.offered_wage} {job.wage_type}, {basis} दराने काम पोस्ट करू?"
        if lang == "en":
            return f"Post a job for {job.workers_required} {skill_name} in {job.area} on {date_text} at {time_text} for ₹{job.offered_wage} {job.wage_type}, {basis}?"
        return f"{date_text} को {job.area} में {job.workers_required} {skill_name} के लिए ₹{job.offered_wage} {job.wage_type}, {basis} पर काम पोस्ट करूँ?"
    if name == "respond_to_invitation":
        invitation = db.get(TeamInvitation, UUID(payload["invitation_id"]))
        team = db.get(Team, invitation.team_id) if invitation else None
        job = db.get(Job, team.job_id) if team else None
        decision = payload["decision"]
        if lang == "mr":
            action = "आमंत्रण स्वीकार" if decision == "accept" else "आमंत्रण नाकार"
            return f"{job.title or job.area if job else ''} या कामासाठी टीमचे आमंत्रण {action} करू?"
        if lang == "en":
            action = "accept" if decision == "accept" else "decline"
            return f"Do you want to {action} the team invitation for {job.title or job.area if job else 'this job'}?"
        action = "स्वीकार" if decision == "accept" else "मना"
        return f"{job.title or job.area if job else 'इस काम'} के लिए टीम का आमंत्रण {action} करूँ?"
    if name == "approve_team":
        team = db.get(Team, UUID(payload["team_id"]))
        job = db.get(Job, team.job_id) if team else None
        name_text = job.title or job.area if job else ""
        if lang == "mr":
            return f"{name_text} या कामासाठी ही टीम मंजूर करू?"
        if lang == "en":
            return f"Approve this team for {name_text}?"
        return f"{name_text} के लिए इस टीम को मंज़ूरी दूँ?"
    if name == "confirm_assignment":
        assignment = db.get(Assignment, UUID(payload["assignment_id"]))
        job = db.get(Job, assignment.job_id) if assignment else None
        name_text = job.title or job.area if job else ""
        if lang == "mr":
            return f"{name_text} या कामाची निवड स्वीकारू?"
        if lang == "en":
            return f"Accept the selection for {name_text}?"
        return f"{name_text} काम के लिए चुने जाने की पुष्टि करूँ?"
    if name == "submit_price_proposal":
        basis = _basis_label(payload["payment_basis"], lang)
        amount = payload["amount"]
        if lang == "mr":
            return f"₹{amount} {payload['wage_type']} — {basis} — असा दराचा प्रस्ताव पाठवू?"
        if lang == "en":
            return f"Send a price proposal of ₹{amount} {payload['wage_type']} ({basis})?"
        return f"₹{amount} {payload['wage_type']} — {basis} — का भाव प्रस्ताव भेजूँ?"
    if name == "confirm_price":
        basis = _basis_label(payload["payment_basis"], lang)
        amount = payload["amount"]
        if lang == "mr":
            return f"₹{amount}, {basis} या रकमेचा प्रस्ताव मान्य करू?"
        if lang == "en":
            return f"Confirm the proposal for ₹{amount}, {basis}?"
        return f"₹{amount}, {basis} वाले प्रस्ताव की पुष्टि करूँ?"
    if name == "complete_job":
        if lang == "mr":
            return "हे काम पूर्ण झाले आहे असे नोंदवू?"
        if lang == "en":
            return "Mark this assignment as completed?"
        return "क्या इस काम को पूरा हुआ दर्ज करूँ?"
    if name == "submit_rating":
        if lang == "mr":
            return f"{payload['overall']} पैकी 5 गुणांची ही रेटिंग पाठवू?"
        if lang == "en":
            return f"Submit this {payload['overall']} out of 5 rating?"
        return f"{payload['overall']} में से 5 की यह रेटिंग भेजूँ?"
    raise AppError(422, "INVALID_AGENT_TOOL")


def _add_agent_audit(
    db: Session,
    user: User,
    tool_name: str,
    payload: dict[str, Any],
    *,
    action: str = "executed",
) -> None:
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_type="agent",
            action=f"agent.{tool_name}.{action}",
            entity_type="agent_action",
            before={},
            after={"tool_name": tool_name, "payload": _safe_result(payload)},
        )
    )


def _has_pending_proposal(db: Session, *, worker: bool, user_id: UUID) -> bool:
    query = select(PriceProposal.id).join(Assignment, Assignment.id == PriceProposal.assignment_id)
    if worker:
        query = query.join(AssignmentMember, AssignmentMember.assignment_id == Assignment.id).where(
            AssignmentMember.worker_id == user_id,
            AssignmentMember.accepted_at.is_not(None),
        )
    else:
        query = query.where(Assignment.employer_id == user_id)
    query = query.where(
        PriceProposal.status == "pending",
        PriceProposal.submitted_by != user_id,
    )
    return _exists(db, query)


def _exists(db: Session, query) -> bool:
    return db.scalar(query.limit(1)) is not None


def _args_model_for_user(name: str, user: User) -> type[BaseModel]:
    if name == "update_profile":
        if user.is_worker and user.is_employer:
            return BothProfileArgs
        if user.is_worker:
            return WorkerProfileWithAvailabilityArgs
        if user.is_employer:
            return EmployerProfileArgs
    return TOOL_SPECS[name].args_model


def _gemini_schema(schema: dict[str, Any]) -> dict[str, Any]:
    definitions = schema.get("$defs", {})

    def convert(value: Any) -> Any:
        if isinstance(value, list):
            return [convert(item) for item in value]
        if not isinstance(value, dict):
            return value
        if "$ref" in value:
            ref_name = value["$ref"].rsplit("/", 1)[-1]
            return convert(definitions[ref_name])
        branches = value.get("anyOf")
        if branches:
            non_null = [branch for branch in branches if branch.get("type") != "null"]
            if len(non_null) == 1:
                merged = dict(non_null[0])
                merged.update({key: item for key, item in value.items() if key != "anyOf"})
                return convert(merged)
        return {
            key: convert(item)
            for key, item in value.items()
            if key not in {"$defs", "title", "default"}
        }

    output = convert(schema)
    output["additionalProperties"] = False
    return output


def _set_skill_enum(schema: dict[str, Any], skills: list[Skill]) -> None:
    skill_ids = [skill.id for skill in skills]
    skill_descriptions = [
        f"{skill.id}: {skill.slug} / {skill.name_en} / {skill.name_hi} / {skill.name_mr}"
        for skill in skills
    ]
    properties = schema.get("properties", {})
    if "skill_id" in properties:
        properties["skill_id"]["enum"] = skill_ids
        properties["skill_id"]["description"] = "Choose one catalog skill id: " + "; ".join(skill_descriptions)
    if "skills" in properties:
        items = properties["skills"].get("items", {})
        nested = items.get("properties", {}).get("skill_id")
        if nested is not None:
            nested["enum"] = skill_ids
            nested["description"] = "Choose one catalog skill id: " + "; ".join(skill_descriptions)


def _resolve_skill_slug(db: Session, skill: str) -> str:
    normalized = skill.strip().casefold()
    match = db.scalar(
        select(Skill).where(
            or_(
                func.lower(Skill.slug) == normalized,
                func.lower(Skill.name_en) == normalized,
                func.lower(Skill.name_hi) == normalized,
                func.lower(Skill.name_mr) == normalized,
            )
        )
    )
    if match is None:
        raise AppError(422, "INVALID_SKILL")
    return match.slug


def _safe_result(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: _safe_result(item)
            for key, item in value.items()
            if key.casefold() not in {"mobile", "mobile_number", "phone", "phone_number", "contact_number"}
        }
    if isinstance(value, list):
        return [_safe_result(item) for item in value]
    if isinstance(value, str):
        return MOBILE_PATTERN.sub("[number hidden]", value)
    if isinstance(value, (UUID, date, datetime, Decimal)):
        return str(value)
    return value


def redact_mobile_numbers(text: str) -> str:
    return MOBILE_PATTERN.sub("[number hidden]", text)


def _context_uuid(value: Any) -> UUID | None:
    if not isinstance(value, str):
        return None
    try:
        return UUID(value)
    except ValueError:
        return None


def _basis_label(basis: str | None, lang: str) -> str:
    labels = {
        "per_worker": {
            "hi": "हर कामगार के लिए",
            "mr": "प्रत्येक कामगारासाठी",
            "en": "per worker",
        },
        "per_team": {
            "hi": "पूरी टीम के लिए",
            "mr": "संपूर्ण टीमसाठी",
            "en": "for the whole team",
        },
        "per_unit": {
            "hi": "हर इकाई के लिए",
            "mr": "प्रत्येक युनिटसाठी",
            "en": "per unit",
        },
        "fixed_project": {
            "hi": "पूरे प्रोजेक्ट के लिए",
            "mr": "संपूर्ण प्रकल्पासाठी",
            "en": "for the full project",
        },
    }
    return labels.get(basis or "", {}).get(lang, localize("INVALID_PROPOSAL", lang))


def _missing_publication_fields(job: Job) -> list[str]:
    missing = []
    if job.offered_wage is None:
        missing.append("offered_wage")
    if job.wage_type is None:
        missing.append("wage_type")
    if job.payment_basis is None:
        missing.append("payment_basis")
    return missing
