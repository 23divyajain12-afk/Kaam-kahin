"""SQLAlchemy ORM models — full schema from docs/DATABASE_SCHEMA.md."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    Time,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, INET, JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


# ========== Identity ==========

class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    mobile = Column(Text, nullable=False, unique=True)
    full_name = Column(Text, nullable=False)
    password_hash = Column(Text, nullable=False)
    failed_login_count = Column(Integer, nullable=False, default=0)
    locked_until = Column(DateTime(timezone=True))
    last_login_at = Column(DateTime(timezone=True))
    password_changed_at = Column(DateTime(timezone=True))
    language = Column(
        Text, nullable=False, default="hi",
    )
    is_worker = Column(Boolean, nullable=False, default=False)
    is_employer = Column(Boolean, nullable=False, default=False)
    consent_at = Column(DateTime(timezone=True))
    status = Column(
        Text, nullable=False, default="active",
    )
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        CheckConstraint("language IN ('hi','mr','en')", name="ck_users_language"),
        CheckConstraint("status IN ('active','suspended','deleted')", name="ck_users_status"),
    )


class LoginAttempt(Base):
    __tablename__ = "login_attempts"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    mobile = Column(Text)
    ip = Column(INET)
    success = Column(Boolean, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_login_attempts_mobile_created", "mobile", created_at.desc()),
        Index("ix_login_attempts_ip_created", "ip", created_at.desc()),
    )


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token_hash = Column(Text, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)


# ========== Profiles ==========

class WorkerProfile(Base):
    __tablename__ = "worker_profiles"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    experience_years = Column(Numeric(4, 1), default=0)
    preferred_wage = Column(Numeric(12, 2))
    preferred_wage_type = Column(Text, default="per_day")
    max_distance_km = Column(Integer, default=10)
    open_to_teams = Column(Boolean, nullable=False, default=True)
    languages = Column(ARRAY(Text), default=[])
    lat = Column(Float)
    lng = Column(Float)
    area = Column(Text)
    city = Column(Text)
    address_text = Column(Text)
    availability_status = Column(
        Text, nullable=False, default="available",
    )
    rating_avg = Column(Numeric(3, 2), default=0)
    rating_count = Column(Integer, default=0)
    rating_categories = Column(JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        CheckConstraint(
            "availability_status IN ('available','busy','offline')",
            name="ck_worker_profiles_availability",
        ),
    )


class EmployerProfile(Base):
    __tablename__ = "employer_profiles"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    business_name = Column(Text)
    employer_type = Column(Text)
    lat = Column(Float)
    lng = Column(Float)
    area = Column(Text)
    city = Column(Text)
    address_text = Column(Text)
    rating_avg = Column(Numeric(3, 2), default=0)
    rating_count = Column(Integer, default=0)
    rating_categories = Column(JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        CheckConstraint(
            "employer_type IN ('individual','contractor','company')",
            name="ck_employer_profiles_type",
        ),
    )


class Skill(Base):
    __tablename__ = "skills"

    id = Column(Integer, primary_key=True, autoincrement=True)
    slug = Column(Text, nullable=False, unique=True)
    name_en = Column(Text, nullable=False)
    name_hi = Column(Text, nullable=False)
    name_mr = Column(Text, nullable=False)
    icon = Column(Text)


class WorkerSkill(Base):
    __tablename__ = "worker_skills"

    worker_id = Column(UUID(as_uuid=True), ForeignKey("worker_profiles.user_id", ondelete="CASCADE"), primary_key=True)
    skill_id = Column(Integer, ForeignKey("skills.id"), primary_key=True)
    custom_label = Column(Text)
    years = Column(Numeric(4, 1), default=0)
    is_primary = Column(Boolean, nullable=False, default=False)
    added_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        Index(
            "one_primary_skill",
            "worker_id",
            unique=True,
            postgresql_where=text("is_primary"),
            sqlite_where=text("is_primary"),
        ),
    )


class WorkerAvailability(Base):
    __tablename__ = "worker_availability"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    worker_id = Column(UUID(as_uuid=True), ForeignKey("worker_profiles.user_id", ondelete="CASCADE"), nullable=False)
    weekday = Column(SmallInteger)
    on_date = Column(Date)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)

    __table_args__ = (
        CheckConstraint("weekday BETWEEN 0 AND 6", name="ck_worker_availability_weekday"),
    )


# ========== Jobs ==========

class Job(Base):
    __tablename__ = "jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employer_id = Column(UUID(as_uuid=True), ForeignKey("employer_profiles.user_id"), nullable=False)
    skill_id = Column(Integer, ForeignKey("skills.id"), nullable=False)
    title = Column(Text)
    description = Column(Text)
    workers_required = Column(Integer, nullable=False)
    workers_filled = Column(Integer, nullable=False, default=0)
    work_date = Column(Date, nullable=False)
    end_date = Column(Date)
    start_time = Column(Time)
    end_time = Column(Time)
    offered_wage = Column(Numeric(12, 2))
    wage_type = Column(Text)
    payment_basis = Column(Text)
    min_experience_years = Column(Numeric(4, 1), default=0)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    area = Column(Text)
    city = Column(Text)
    address_text = Column(Text)
    status = Column(
        Text, nullable=False, default="draft",
    )
    published_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        CheckConstraint("workers_required > 0", name="ck_jobs_workers_required"),
        CheckConstraint(
            "status IN ('draft','published','partially_filled','filled','in_progress','completed','cancelled','expired')",
            name="ck_jobs_status",
        ),
        CheckConstraint(
            "wage_type IN ('per_day','per_hour','per_unit','fixed_project')",
            name="ck_jobs_wage_type",
        ),
        CheckConstraint(
            "payment_basis IN ('per_worker','per_team','per_unit','fixed_project')",
            name="ck_jobs_payment_basis",
        ),
        Index("ix_jobs_status_work_date", "status", "work_date"),
        Index("ix_jobs_skill_status", "skill_id", "status"),
        Index("ix_jobs_lat_lng", "lat", "lng"),
    )


class JobApplication(Base):
    __tablename__ = "job_applications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id = Column(UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    worker_id = Column(UUID(as_uuid=True), ForeignKey("worker_profiles.user_id"), nullable=False)
    team_id = Column(UUID(as_uuid=True), ForeignKey("teams.id"))
    status = Column(
        Text, nullable=False, default="submitted",
    )
    skill_id = Column(Integer, ForeignKey("skills.id"))
    match_score = Column(Numeric(5, 2))
    message = Column(Text)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("job_id", "worker_id", name="uq_job_applications_job_worker"),
        CheckConstraint(
            "status IN ('submitted','shortlisted','selected','confirmed','withdrawn','rejected')",
            name="ck_job_applications_status",
        ),
    )


# ========== Teams ==========

class Team(Base):
    __tablename__ = "teams"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id = Column(UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    leader_id = Column(UUID(as_uuid=True), ForeignKey("worker_profiles.user_id"), nullable=False)
    name = Column(Text)
    target_size = Column(Integer, nullable=False)
    status = Column(
        Text, nullable=False, default="forming",
    )
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        CheckConstraint("target_size >= 2", name="ck_teams_target_size"),
        CheckConstraint(
            "status IN ('forming','ready','submitted','approved','rejected','disbanded')",
            name="ck_teams_status",
        ),
    )


class TeamMember(Base):
    __tablename__ = "team_members"

    team_id = Column(UUID(as_uuid=True), ForeignKey("teams.id", ondelete="CASCADE"), primary_key=True)
    worker_id = Column(UUID(as_uuid=True), ForeignKey("worker_profiles.user_id"), primary_key=True)
    role = Column(
        Text, nullable=False, default="member",
    )
    joined_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    __table_args__ = (
        CheckConstraint("role IN ('leader','member')", name="ck_team_members_role"),
    )


class TeamInvitation(Base):
    __tablename__ = "team_invitations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    team_id = Column(UUID(as_uuid=True), ForeignKey("teams.id", ondelete="CASCADE"), nullable=False)
    invited_worker_id = Column(UUID(as_uuid=True), ForeignKey("worker_profiles.user_id"), nullable=False)
    invited_by = Column(UUID(as_uuid=True), ForeignKey("worker_profiles.user_id"), nullable=False)
    status = Column(
        Text, nullable=False, default="pending",
    )
    expires_at = Column(DateTime(timezone=True))
    responded_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("team_id", "invited_worker_id", name="uq_team_invitations_team_worker"),
        CheckConstraint(
            "status IN ('pending','accepted','rejected','expired','cancelled')",
            name="ck_team_invitations_status",
        ),
    )


# ========== Assignments ==========

class Assignment(Base):
    __tablename__ = "assignments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id = Column(UUID(as_uuid=True), ForeignKey("jobs.id"), nullable=False)
    employer_id = Column(UUID(as_uuid=True), ForeignKey("employer_profiles.user_id"), nullable=False)
    team_id = Column(UUID(as_uuid=True), ForeignKey("teams.id"))
    status = Column(
        Text, nullable=False, default="pending_confirmation",
    )
    cancelled_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    cancel_reason = Column(Text)
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending_confirmation','contacts_unlocked','negotiating',"
            "'agreement_confirmed','assigned','in_progress','completed','cancelled')",
            name="ck_assignments_status",
        ),
    )


class AssignmentMember(Base):
    __tablename__ = "assignment_members"

    assignment_id = Column(UUID(as_uuid=True), ForeignKey("assignments.id", ondelete="CASCADE"), primary_key=True)
    worker_id = Column(UUID(as_uuid=True), ForeignKey("worker_profiles.user_id"), primary_key=True)
    accepted_at = Column(DateTime(timezone=True))
    agreed_amount = Column(Numeric(12, 2))


class ContactPermission(Base):
    __tablename__ = "contact_permissions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    assignment_id = Column(UUID(as_uuid=True), ForeignKey("assignments.id", ondelete="CASCADE"), nullable=False)
    viewer_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    target_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    granted_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    revoked_at = Column(DateTime(timezone=True))

    __table_args__ = (
        UniqueConstraint("assignment_id", "viewer_id", "target_id", name="uq_contact_permissions"),
    )


# ========== Negotiation & agreement ==========

class PriceProposal(Base):
    __tablename__ = "price_proposals"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    assignment_id = Column(UUID(as_uuid=True), ForeignKey("assignments.id", ondelete="CASCADE"), nullable=False)
    version = Column(Integer, nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    currency = Column(Text, nullable=False, default="INR")
    wage_type = Column(Text, nullable=False)
    payment_basis = Column(Text, nullable=False)
    unit_label = Column(Text)
    submitted_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    status = Column(
        Text, nullable=False, default="pending",
    )
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("assignment_id", "version", name="uq_price_proposals_assignment_version"),
        CheckConstraint("amount > 0", name="ck_price_proposals_amount"),
        CheckConstraint(
            "wage_type IN ('per_day','per_hour','per_unit','fixed_project')",
            name="ck_price_proposals_wage_type",
        ),
        CheckConstraint(
            "payment_basis IN ('per_worker','per_team','per_unit','fixed_project')",
            name="ck_price_proposals_payment_basis",
        ),
        CheckConstraint(
            "status IN ('pending','accepted','rejected','countered','superseded','expired')",
            name="ck_price_proposals_status",
        ),
        Index(
            "one_pending_proposal",
            "assignment_id",
            unique=True,
            postgresql_where=text("status = 'pending'"),
            sqlite_where=text("status = 'pending'"),
        ),
    )


class AgreementConfirmation(Base):
    __tablename__ = "agreement_confirmations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    proposal_id = Column(UUID(as_uuid=True), ForeignKey("price_proposals.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    decision = Column(Text, nullable=False)
    decided_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("proposal_id", "user_id", name="uq_agreement_confirmations_proposal_user"),
        CheckConstraint("decision IN ('confirmed','rejected')", name="ck_agreement_confirmations_decision"),
    )


class Agreement(Base):
    __tablename__ = "agreements"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    assignment_id = Column(UUID(as_uuid=True), ForeignKey("assignments.id"), nullable=False, unique=True)
    proposal_id = Column(UUID(as_uuid=True), ForeignKey("price_proposals.id"), nullable=False)
    final_amount = Column(Numeric(12, 2), nullable=False)
    currency = Column(Text, nullable=False, default="INR")
    wage_type = Column(Text, nullable=False)
    payment_basis = Column(Text, nullable=False)
    agreed_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)


# ========== Money & disputes ==========

class Payment(Base):
    __tablename__ = "payments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    assignment_id = Column(UUID(as_uuid=True), ForeignKey("assignments.id"), nullable=False)
    payer_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    payee_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    status = Column(
        Text, nullable=False, default="due",
    )
    claimed_at = Column(DateTime(timezone=True))
    confirmed_at = Column(DateTime(timezone=True))
    note = Column(Text)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    __table_args__ = (
        CheckConstraint(
            "status IN ('due','paid_claimed','paid_confirmed','disputed')",
            name="ck_payments_status",
        ),
    )


class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    assignment_id = Column(UUID(as_uuid=True), ForeignKey("assignments.id"))
    rating_id = Column(UUID(as_uuid=True), ForeignKey("ratings.id"))
    raised_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    against_user = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    category = Column(Text, nullable=False)
    description = Column(Text)
    status = Column(
        Text, nullable=False, default="open",
    )
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    __table_args__ = (
        CheckConstraint(
            "category IN ('payment','behaviour','fake_review','safety','other')",
            name="ck_complaints_category",
        ),
        CheckConstraint(
            "status IN ('open','reviewing','resolved','dismissed')",
            name="ck_complaints_status",
        ),
    )


# ========== Ratings ==========

class Rating(Base):
    __tablename__ = "ratings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    assignment_id = Column(UUID(as_uuid=True), ForeignKey("assignments.id"), nullable=False)
    reviewer_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    reviewee_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    reviewer_role = Column(Text, nullable=False)
    overall = Column(SmallInteger, nullable=False)
    categories = Column(JSONB, nullable=False, default={})
    comment = Column(Text)
    status = Column(
        Text, nullable=False, default="published",
    )
    edit_until = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("assignment_id", "reviewer_id", "reviewee_id", name="uq_ratings_assignment_reviewer_reviewee"),
        CheckConstraint("reviewer_role IN ('worker','employer')", name="ck_ratings_reviewer_role"),
        CheckConstraint("overall BETWEEN 1 AND 5", name="ck_ratings_overall"),
        CheckConstraint("status IN ('published','flagged','removed')", name="ck_ratings_status"),
    )


# ========== Agent, notifications, audit ==========

class Notification(Base):
    __tablename__ = "notifications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    type = Column(Text, nullable=False)
    title = Column(Text, nullable=False)
    body = Column(Text)
    entity_type = Column(Text)
    entity_id = Column(UUID(as_uuid=True))
    read_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_notifications_user_read_created", "user_id", "read_at", created_at.desc()),
    )


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    context = Column(JSONB, nullable=False, default={})
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)


class ConversationMessage(Base):
    __tablename__ = "conversation_messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    role = Column(Text, nullable=False)
    content = Column(Text)
    tool_name = Column(Text)
    tool_payload = Column(JSONB)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    __table_args__ = (
        CheckConstraint("role IN ('user','assistant','tool')", name="ck_conversation_messages_role"),
    )


class PendingAction(Base):
    __tablename__ = "pending_actions"

    token = Column(Text, primary_key=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    tool_name = Column(Text, nullable=False)
    payload = Column(JSONB, nullable=False)
    readback = Column(Text, nullable=False)
    status = Column(
        Text, nullable=False, default="pending",
    )
    expires_at = Column(DateTime(timezone=True), nullable=False)
    resolved_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending','confirmed','cancelled','expired')",
            name="ck_pending_actions_status",
        ),
    )


class TranslationCache(Base):
    __tablename__ = "translation_cache"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_hash = Column(String(64), nullable=False)
    target_language = Column(String(2), nullable=False)
    translated_text = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint(
            "source_hash",
            "target_language",
            name="uq_translation_cache_source_target",
        ),
        CheckConstraint(
            "target_language IN ('hi','mr','en')",
            name="ck_translation_cache_target_language",
        ),
        Index("ix_translation_cache_created", created_at.desc()),
    )


class AuditLog(Base):
    __tablename__ = "audit_log"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    actor_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    actor_type = Column(
        Text, nullable=False, default="user",
    )
    action = Column(Text, nullable=False)
    entity_type = Column(Text, nullable=False)
    entity_id = Column(UUID(as_uuid=True))
    before = Column(JSONB)
    after = Column(JSONB)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    __table_args__ = (
        CheckConstraint("actor_type IN ('user','agent','system')", name="ck_audit_log_actor_type"),
        Index("ix_audit_log_entity", "entity_type", "entity_id"),
    )
