"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-11-29

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ========== Identity ==========
    op.create_table(
        'users',
        sa.Column('id', sa.UUID(), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('mobile', sa.Text(), nullable=False),
        sa.Column('full_name', sa.Text(), nullable=False),
        sa.Column('password_hash', sa.Text(), nullable=False),
        sa.Column('failed_login_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('locked_until', sa.DateTime(timezone=True)),
        sa.Column('last_login_at', sa.DateTime(timezone=True)),
        sa.Column('password_changed_at', sa.DateTime(timezone=True)),
        sa.Column('language', sa.Text(), nullable=False, server_default='hi'),
        sa.Column('is_worker', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('is_employer', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('consent_at', sa.DateTime(timezone=True)),
        sa.Column('status', sa.Text(), nullable=False, server_default='active'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('mobile'),
        sa.CheckConstraint("language IN ('hi','mr','en')", name='ck_users_language'),
        sa.CheckConstraint("status IN ('active','suspended','deleted')", name='ck_users_status'),
    )

    op.create_table(
        'login_attempts',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('mobile', sa.Text()),
        sa.Column('ip', postgresql.INET()),
        sa.Column('success', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_login_attempts_mobile_created', 'login_attempts', ['mobile', sa.text('created_at DESC')])
    op.create_index('ix_login_attempts_ip_created', 'login_attempts', ['ip', sa.text('created_at DESC')])

    op.create_table(
        'refresh_tokens',
        sa.Column('id', sa.UUID(), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', sa.UUID(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('token_hash', sa.Text(), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('revoked_at', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
    )

    # ========== Profiles ==========
    op.create_table(
        'worker_profiles',
        sa.Column('user_id', sa.UUID(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('experience_years', sa.Numeric(4, 1), server_default='0'),
        sa.Column('preferred_wage', sa.Numeric(12, 2)),
        sa.Column('preferred_wage_type', sa.Text(), server_default='per_day'),
        sa.Column('max_distance_km', sa.Integer(), server_default='10'),
        sa.Column('open_to_teams', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('languages', postgresql.ARRAY(sa.Text()), server_default='{}'),
        sa.Column('lat', sa.Float()),
        sa.Column('lng', sa.Float()),
        sa.Column('area', sa.Text()),
        sa.Column('city', sa.Text()),
        sa.Column('address_text', sa.Text()),
        sa.Column('availability_status', sa.Text(), nullable=False, server_default='available'),
        sa.Column('rating_avg', sa.Numeric(3, 2), server_default='0'),
        sa.Column('rating_count', sa.Integer(), server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('user_id'),
        sa.CheckConstraint("availability_status IN ('available','busy','offline')", name='ck_worker_profiles_availability'),
    )

    op.create_table(
        'employer_profiles',
        sa.Column('user_id', sa.UUID(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('business_name', sa.Text()),
        sa.Column('employer_type', sa.Text()),
        sa.Column('lat', sa.Float()),
        sa.Column('lng', sa.Float()),
        sa.Column('area', sa.Text()),
        sa.Column('city', sa.Text()),
        sa.Column('address_text', sa.Text()),
        sa.Column('rating_avg', sa.Numeric(3, 2), server_default='0'),
        sa.Column('rating_count', sa.Integer(), server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('user_id'),
        sa.CheckConstraint("employer_type IN ('individual','contractor','company')", name='ck_employer_profiles_type'),
    )

    op.create_table(
        'skills',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('slug', sa.Text(), nullable=False),
        sa.Column('name_en', sa.Text(), nullable=False),
        sa.Column('name_hi', sa.Text(), nullable=False),
        sa.Column('name_mr', sa.Text(), nullable=False),
        sa.Column('icon', sa.Text()),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('slug'),
    )

    op.create_table(
        'worker_skills',
        sa.Column('worker_id', sa.UUID(), sa.ForeignKey('worker_profiles.user_id', ondelete='CASCADE'), nullable=False),
        sa.Column('skill_id', sa.Integer(), sa.ForeignKey('skills.id'), nullable=False),
        sa.Column('custom_label', sa.Text()),
        sa.Column('years', sa.Numeric(4, 1), server_default='0'),
        sa.Column('is_primary', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('added_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('worker_id', 'skill_id'),
    )
    op.create_index('one_primary_skill', 'worker_skills', ['worker_id'], unique=True, postgresql_where=sa.text('is_primary'))

    op.create_table(
        'worker_availability',
        sa.Column('id', sa.UUID(), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('worker_id', sa.UUID(), sa.ForeignKey('worker_profiles.user_id', ondelete='CASCADE'), nullable=False),
        sa.Column('weekday', sa.SmallInteger()),
        sa.Column('on_date', sa.Date()),
        sa.Column('start_time', sa.Time(), nullable=False),
        sa.Column('end_time', sa.Time(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint('weekday BETWEEN 0 AND 6', name='ck_worker_availability_weekday'),
    )

    # ========== Jobs ==========
    op.create_table(
        'jobs',
        sa.Column('id', sa.UUID(), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('employer_id', sa.UUID(), sa.ForeignKey('employer_profiles.user_id'), nullable=False),
        sa.Column('skill_id', sa.Integer(), sa.ForeignKey('skills.id'), nullable=False),
        sa.Column('title', sa.Text()),
        sa.Column('description', sa.Text()),
        sa.Column('workers_required', sa.Integer(), nullable=False),
        sa.Column('workers_filled', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('work_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date()),
        sa.Column('start_time', sa.Time()),
        sa.Column('end_time', sa.Time()),
        sa.Column('offered_wage', sa.Numeric(12, 2)),
        sa.Column('wage_type', sa.Text()),
        sa.Column('payment_basis', sa.Text()),
        sa.Column('min_experience_years', sa.Numeric(4, 1), server_default='0'),
        sa.Column('lat', sa.Float(), nullable=False),
        sa.Column('lng', sa.Float(), nullable=False),
        sa.Column('area', sa.Text()),
        sa.Column('city', sa.Text()),
        sa.Column('address_text', sa.Text()),
        sa.Column('status', sa.Text(), nullable=False, server_default='draft'),
        sa.Column('published_at', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint('workers_required > 0', name='ck_jobs_workers_required'),
        sa.CheckConstraint("status IN ('draft','published','partially_filled','filled','in_progress','completed','cancelled','expired')", name='ck_jobs_status'),
        sa.CheckConstraint("wage_type IN ('per_day','per_hour','per_unit','fixed_project')", name='ck_jobs_wage_type'),
        sa.CheckConstraint("payment_basis IN ('per_worker','per_team','per_unit','fixed_project')", name='ck_jobs_payment_basis'),
    )
    op.create_index('ix_jobs_status_work_date', 'jobs', ['status', 'work_date'])
    op.create_index('ix_jobs_skill_status', 'jobs', ['skill_id', 'status'])
    op.create_index('ix_jobs_lat_lng', 'jobs', ['lat', 'lng'])

    # ========== Teams (before job_applications FK to teams) ==========
    op.create_table(
        'teams',
        sa.Column('id', sa.UUID(), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('job_id', sa.UUID(), sa.ForeignKey('jobs.id', ondelete='CASCADE'), nullable=False),
        sa.Column('leader_id', sa.UUID(), sa.ForeignKey('worker_profiles.user_id'), nullable=False),
        sa.Column('name', sa.Text()),
        sa.Column('target_size', sa.Integer(), nullable=False),
        sa.Column('status', sa.Text(), nullable=False, server_default='forming'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint('target_size >= 2', name='ck_teams_target_size'),
        sa.CheckConstraint("status IN ('forming','ready','submitted','approved','rejected','disbanded')", name='ck_teams_status'),
    )

    op.create_table(
        'job_applications',
        sa.Column('id', sa.UUID(), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('job_id', sa.UUID(), sa.ForeignKey('jobs.id', ondelete='CASCADE'), nullable=False),
        sa.Column('worker_id', sa.UUID(), sa.ForeignKey('worker_profiles.user_id'), nullable=False),
        sa.Column('team_id', sa.UUID(), sa.ForeignKey('teams.id')),
        sa.Column('status', sa.Text(), nullable=False, server_default='submitted'),
        sa.Column('skill_id', sa.Integer(), sa.ForeignKey('skills.id')),
        sa.Column('match_score', sa.Numeric(5, 2)),
        sa.Column('message', sa.Text()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('job_id', 'worker_id', name='uq_job_applications_job_worker'),
        sa.CheckConstraint("status IN ('submitted','shortlisted','selected','confirmed','withdrawn','rejected')", name='ck_job_applications_status'),
    )

    op.create_table(
        'team_members',
        sa.Column('team_id', sa.UUID(), sa.ForeignKey('teams.id', ondelete='CASCADE'), nullable=False),
        sa.Column('worker_id', sa.UUID(), sa.ForeignKey('worker_profiles.user_id'), nullable=False),
        sa.Column('role', sa.Text(), nullable=False, server_default='member'),
        sa.Column('joined_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('team_id', 'worker_id'),
        sa.CheckConstraint("role IN ('leader','member')", name='ck_team_members_role'),
    )

    op.create_table(
        'team_invitations',
        sa.Column('id', sa.UUID(), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('team_id', sa.UUID(), sa.ForeignKey('teams.id', ondelete='CASCADE'), nullable=False),
        sa.Column('invited_worker_id', sa.UUID(), sa.ForeignKey('worker_profiles.user_id'), nullable=False),
        sa.Column('invited_by', sa.UUID(), sa.ForeignKey('worker_profiles.user_id'), nullable=False),
        sa.Column('status', sa.Text(), nullable=False, server_default='pending'),
        sa.Column('expires_at', sa.DateTime(timezone=True)),
        sa.Column('responded_at', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('team_id', 'invited_worker_id', name='uq_team_invitations_team_worker'),
        sa.CheckConstraint("status IN ('pending','accepted','rejected','expired','cancelled')", name='ck_team_invitations_status'),
    )

    # ========== Assignments ==========
    op.create_table(
        'assignments',
        sa.Column('id', sa.UUID(), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('job_id', sa.UUID(), sa.ForeignKey('jobs.id'), nullable=False),
        sa.Column('employer_id', sa.UUID(), sa.ForeignKey('employer_profiles.user_id'), nullable=False),
        sa.Column('team_id', sa.UUID(), sa.ForeignKey('teams.id')),
        sa.Column('status', sa.Text(), nullable=False, server_default='pending_confirmation'),
        sa.Column('cancelled_by', sa.UUID(), sa.ForeignKey('users.id')),
        sa.Column('cancel_reason', sa.Text()),
        sa.Column('started_at', sa.DateTime(timezone=True)),
        sa.Column('completed_at', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint(
            "status IN ('pending_confirmation','contacts_unlocked','negotiating',"
            "'agreement_confirmed','assigned','in_progress','completed','cancelled')",
            name='ck_assignments_status',
        ),
    )

    op.create_table(
        'assignment_members',
        sa.Column('assignment_id', sa.UUID(), sa.ForeignKey('assignments.id', ondelete='CASCADE'), nullable=False),
        sa.Column('worker_id', sa.UUID(), sa.ForeignKey('worker_profiles.user_id'), nullable=False),
        sa.Column('accepted_at', sa.DateTime(timezone=True)),
        sa.Column('agreed_amount', sa.Numeric(12, 2)),
        sa.PrimaryKeyConstraint('assignment_id', 'worker_id'),
    )

    op.create_table(
        'contact_permissions',
        sa.Column('id', sa.UUID(), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('assignment_id', sa.UUID(), sa.ForeignKey('assignments.id', ondelete='CASCADE'), nullable=False),
        sa.Column('viewer_id', sa.UUID(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('target_id', sa.UUID(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('granted_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('revoked_at', sa.DateTime(timezone=True)),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('assignment_id', 'viewer_id', 'target_id', name='uq_contact_permissions'),
    )

    # ========== Negotiation & agreement ==========
    op.create_table(
        'price_proposals',
        sa.Column('id', sa.UUID(), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('assignment_id', sa.UUID(), sa.ForeignKey('assignments.id', ondelete='CASCADE'), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('amount', sa.Numeric(12, 2), nullable=False),
        sa.Column('currency', sa.Text(), nullable=False, server_default='INR'),
        sa.Column('wage_type', sa.Text(), nullable=False),
        sa.Column('payment_basis', sa.Text(), nullable=False),
        sa.Column('unit_label', sa.Text()),
        sa.Column('submitted_by', sa.UUID(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('status', sa.Text(), nullable=False, server_default='pending'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('assignment_id', 'version', name='uq_price_proposals_assignment_version'),
        sa.CheckConstraint('amount > 0', name='ck_price_proposals_amount'),
        sa.CheckConstraint("wage_type IN ('per_day','per_hour','per_unit','fixed_project')", name='ck_price_proposals_wage_type'),
        sa.CheckConstraint("payment_basis IN ('per_worker','per_team','per_unit','fixed_project')", name='ck_price_proposals_payment_basis'),
        sa.CheckConstraint("status IN ('pending','accepted','rejected','countered','superseded','expired')", name='ck_price_proposals_status'),
    )
    op.create_index('one_pending_proposal', 'price_proposals', ['assignment_id'], unique=True, postgresql_where=sa.text("status = 'pending'"))

    op.create_table(
        'agreement_confirmations',
        sa.Column('id', sa.UUID(), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('proposal_id', sa.UUID(), sa.ForeignKey('price_proposals.id', ondelete='CASCADE'), nullable=False),
        sa.Column('user_id', sa.UUID(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('decision', sa.Text(), nullable=False),
        sa.Column('decided_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('proposal_id', 'user_id', name='uq_agreement_confirmations_proposal_user'),
        sa.CheckConstraint("decision IN ('confirmed','rejected')", name='ck_agreement_confirmations_decision'),
    )

    op.create_table(
        'agreements',
        sa.Column('id', sa.UUID(), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('assignment_id', sa.UUID(), sa.ForeignKey('assignments.id'), nullable=False),
        sa.Column('proposal_id', sa.UUID(), sa.ForeignKey('price_proposals.id'), nullable=False),
        sa.Column('final_amount', sa.Numeric(12, 2), nullable=False),
        sa.Column('currency', sa.Text(), nullable=False, server_default='INR'),
        sa.Column('wage_type', sa.Text(), nullable=False),
        sa.Column('payment_basis', sa.Text(), nullable=False),
        sa.Column('agreed_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('assignment_id'),
    )

    # ========== Money & disputes ==========
    op.create_table(
        'payments',
        sa.Column('id', sa.UUID(), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('assignment_id', sa.UUID(), sa.ForeignKey('assignments.id'), nullable=False),
        sa.Column('payer_id', sa.UUID(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('payee_id', sa.UUID(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('amount', sa.Numeric(12, 2), nullable=False),
        sa.Column('status', sa.Text(), nullable=False, server_default='due'),
        sa.Column('claimed_at', sa.DateTime(timezone=True)),
        sa.Column('confirmed_at', sa.DateTime(timezone=True)),
        sa.Column('note', sa.Text()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("status IN ('due','paid_claimed','paid_confirmed','disputed')", name='ck_payments_status'),
    )

    # ========== Ratings ==========
    op.create_table(
        'ratings',
        sa.Column('id', sa.UUID(), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('assignment_id', sa.UUID(), sa.ForeignKey('assignments.id'), nullable=False),
        sa.Column('reviewer_id', sa.UUID(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('reviewee_id', sa.UUID(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('reviewer_role', sa.Text(), nullable=False),
        sa.Column('overall', sa.SmallInteger(), nullable=False),
        sa.Column('categories', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('comment', sa.Text()),
        sa.Column('status', sa.Text(), nullable=False, server_default='published'),
        sa.Column('edit_until', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('assignment_id', 'reviewer_id', 'reviewee_id', name='uq_ratings_assignment_reviewer_reviewee'),
        sa.CheckConstraint("reviewer_role IN ('worker','employer')", name='ck_ratings_reviewer_role'),
        sa.CheckConstraint('overall BETWEEN 1 AND 5', name='ck_ratings_overall'),
        sa.CheckConstraint("status IN ('published','flagged','removed')", name='ck_ratings_status'),
    )

    op.create_table(
        'complaints',
        sa.Column('id', sa.UUID(), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('assignment_id', sa.UUID(), sa.ForeignKey('assignments.id')),
        sa.Column('rating_id', sa.UUID(), sa.ForeignKey('ratings.id')),
        sa.Column('raised_by', sa.UUID(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('against_user', sa.UUID(), sa.ForeignKey('users.id')),
        sa.Column('category', sa.Text(), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('status', sa.Text(), nullable=False, server_default='open'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("category IN ('payment','behaviour','fake_review','safety','other')", name='ck_complaints_category'),
        sa.CheckConstraint("status IN ('open','reviewing','resolved','dismissed')", name='ck_complaints_status'),
    )

    # ========== Agent, notifications, audit ==========
    op.create_table(
        'notifications',
        sa.Column('id', sa.UUID(), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', sa.UUID(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('type', sa.Text(), nullable=False),
        sa.Column('title', sa.Text(), nullable=False),
        sa.Column('body', sa.Text()),
        sa.Column('entity_type', sa.Text()),
        sa.Column('entity_id', sa.UUID()),
        sa.Column('read_at', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_notifications_user_read_created', 'notifications', ['user_id', 'read_at', sa.text('created_at DESC')])

    op.create_table(
        'conversations',
        sa.Column('id', sa.UUID(), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', sa.UUID(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('context', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'conversation_messages',
        sa.Column('id', sa.UUID(), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('conversation_id', sa.UUID(), sa.ForeignKey('conversations.id', ondelete='CASCADE'), nullable=False),
        sa.Column('role', sa.Text(), nullable=False),
        sa.Column('content', sa.Text()),
        sa.Column('tool_name', sa.Text()),
        sa.Column('tool_payload', postgresql.JSONB()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("role IN ('user','assistant','tool')", name='ck_conversation_messages_role'),
    )

    op.create_table(
        'pending_actions',
        sa.Column('token', sa.Text(), nullable=False),
        sa.Column('user_id', sa.UUID(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('tool_name', sa.Text(), nullable=False),
        sa.Column('payload', postgresql.JSONB(), nullable=False),
        sa.Column('readback', sa.Text(), nullable=False),
        sa.Column('status', sa.Text(), nullable=False, server_default='pending'),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('resolved_at', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('token'),
        sa.CheckConstraint("status IN ('pending','confirmed','cancelled','expired')", name='ck_pending_actions_status'),
    )

    op.create_table(
        'audit_log',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('actor_id', sa.UUID(), sa.ForeignKey('users.id')),
        sa.Column('actor_type', sa.Text(), nullable=False, server_default='user'),
        sa.Column('action', sa.Text(), nullable=False),
        sa.Column('entity_type', sa.Text(), nullable=False),
        sa.Column('entity_id', sa.UUID()),
        sa.Column('before', postgresql.JSONB()),
        sa.Column('after', postgresql.JSONB()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_audit_log_entity', 'audit_log', ['entity_type', 'entity_id'])

    # ========== Haversine distance helper ==========
    op.execute("""
        CREATE OR REPLACE FUNCTION distance_km(lat1 float8, lng1 float8, lat2 float8, lng2 float8)
        RETURNS float8 LANGUAGE sql IMMUTABLE AS $$
          SELECT 6371 * 2 * asin(sqrt(
            power(sin(radians(lat2 - lat1) / 2), 2) +
            cos(radians(lat1)) * cos(radians(lat2)) * power(sin(radians(lng2 - lng1) / 2), 2)
          ));
        $$;
    """)


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS distance_km(float8, float8, float8, float8)")
    op.drop_table('audit_log')
    op.drop_table('pending_actions')
    op.drop_table('conversation_messages')
    op.drop_table('conversations')
    op.drop_index('ix_notifications_user_read_created', 'notifications')
    op.drop_table('notifications')
    op.drop_table('complaints')
    op.drop_table('ratings')
    op.drop_table('payments')
    op.drop_table('agreements')
    op.drop_table('agreement_confirmations')
    op.drop_index('one_pending_proposal', 'price_proposals')
    op.drop_table('price_proposals')
    op.drop_table('contact_permissions')
    op.drop_table('assignment_members')
    op.drop_table('assignments')
    op.drop_table('team_invitations')
    op.drop_table('team_members')
    op.drop_table('job_applications')
    op.drop_table('teams')
    op.drop_index('ix_jobs_lat_lng', 'jobs')
    op.drop_index('ix_jobs_skill_status', 'jobs')
    op.drop_index('ix_jobs_status_work_date', 'jobs')
    op.drop_table('jobs')
    op.drop_table('worker_availability')
    op.drop_index('one_primary_skill', 'worker_skills')
    op.drop_table('worker_skills')
    op.drop_table('skills')
    op.drop_table('employer_profiles')
    op.drop_table('worker_profiles')
    op.drop_table('refresh_tokens')
    op.drop_index('ix_login_attempts_ip_created', 'login_attempts')
    op.drop_index('ix_login_attempts_mobile_created', 'login_attempts')
    op.drop_table('login_attempts')
    op.drop_table('users')
