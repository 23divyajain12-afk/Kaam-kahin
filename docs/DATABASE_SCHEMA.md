# Database Schema

PostgreSQL 15+. Compatible with local Postgres and Supabase. No Supabase-specific features (no RLS, no Supabase Auth, no Realtime) are used, so switching is only a `DATABASE_URL` change.

Conventions:
- UUID primary keys (`gen_random_uuid()`, built in since PG13).
- `created_at` / `updated_at` on every table, `timestamptz`.
- Enums are `TEXT` with `CHECK` constraints, which makes Alembic migrations easy.
- Money is `NUMERIC(12,2)` with currency `INR`.
- Migrations are managed by Alembic. The SQL below is the reference design.

## Relationship overview

```text
users ─┬─ worker_profiles ─┬─ worker_skills ── skills
       │                   └─ worker_availability
       ├─ employer_profiles
       └─ jobs ─┬─ job_applications
                ├─ teams ─┬─ team_members
                │         └─ team_invitations
                └─ assignments ─┬─ assignment_members
                                ├─ contact_permissions
                                ├─ price_proposals ── agreement_confirmations
                                ├─ agreements
                                ├─ payments
                                ├─ complaints
                                └─ ratings
users ── notifications, conversations ── conversation_messages, pending_actions
translation_cache (source hash, target language, translated result)
audit_log (all entities)
```

## Core DDL

```sql
-- ========== Identity ==========
CREATE TABLE users (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  mobile        TEXT NOT NULL UNIQUE,              -- E.164, e.g. +919876543210 (self-declared, not verified)
  full_name     TEXT NOT NULL,
  password_hash TEXT NOT NULL,                     -- argon2id, never plaintext
  failed_login_count INT NOT NULL DEFAULT 0,
  locked_until  TIMESTAMPTZ,
  last_login_at TIMESTAMPTZ,
  password_changed_at TIMESTAMPTZ,
  language      TEXT NOT NULL DEFAULT 'hi' CHECK (language IN ('hi','mr','en')),
  is_worker     BOOLEAN NOT NULL DEFAULT FALSE,
  is_employer   BOOLEAN NOT NULL DEFAULT FALSE,
  consent_at    TIMESTAMPTZ,                       -- DPDP consent
  status        TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','suspended','deleted')),
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE login_attempts (               -- per-IP / per-number throttling
  id         BIGSERIAL PRIMARY KEY,
  mobile     TEXT,
  ip         INET,
  success    BOOLEAN NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ON login_attempts (mobile, created_at DESC);
CREATE INDEX ON login_attempts (ip, created_at DESC);

CREATE TABLE refresh_tokens (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  token_hash TEXT NOT NULL,
  expires_at TIMESTAMPTZ NOT NULL,
  revoked_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ========== Profiles ==========
CREATE TABLE worker_profiles (
  user_id        UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  experience_years NUMERIC(4,1) DEFAULT 0,
  preferred_wage NUMERIC(12,2),
  preferred_wage_type TEXT DEFAULT 'per_day',
  max_distance_km INT DEFAULT 10,
  open_to_teams  BOOLEAN NOT NULL DEFAULT TRUE,
  languages      TEXT[] DEFAULT '{}',
  lat            DOUBLE PRECISION,
  lng            DOUBLE PRECISION,
  area           TEXT,
  city           TEXT,
  address_text   TEXT,
  availability_status TEXT NOT NULL DEFAULT 'available'
                 CHECK (availability_status IN ('available','busy','offline')),
  rating_avg     NUMERIC(3,2) DEFAULT 0,
  rating_count   INT DEFAULT 0,
  rating_categories JSONB NOT NULL DEFAULT '{}',
  created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE employer_profiles (
  user_id      UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  business_name TEXT,
  employer_type TEXT CHECK (employer_type IN ('individual','contractor','company')),
  lat DOUBLE PRECISION, lng DOUBLE PRECISION,
  area TEXT, city TEXT, address_text TEXT,
  rating_avg   NUMERIC(3,2) DEFAULT 0,
  rating_count INT DEFAULT 0,
  rating_categories JSONB NOT NULL DEFAULT '{}',
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE skills (
  id      SERIAL PRIMARY KEY,
  slug    TEXT NOT NULL UNIQUE,         -- 'painting'
  name_en TEXT NOT NULL,
  name_hi TEXT NOT NULL,
  name_mr TEXT NOT NULL,
  icon    TEXT
);

-- Editable at any time. Rows are added/removed freely; history lives in audit_log.
CREATE TABLE worker_skills (
  worker_id    UUID NOT NULL REFERENCES worker_profiles(user_id) ON DELETE CASCADE,
  skill_id     INT  NOT NULL REFERENCES skills(id),
  custom_label TEXT,                              -- used when skill is 'other'
  years        NUMERIC(4,1) DEFAULT 0,
  is_primary   BOOLEAN NOT NULL DEFAULT FALSE,
  added_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (worker_id, skill_id)
);
-- At most one primary skill per worker
CREATE UNIQUE INDEX one_primary_skill ON worker_skills (worker_id) WHERE is_primary;

CREATE TABLE worker_availability (
  id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  worker_id UUID NOT NULL REFERENCES worker_profiles(user_id) ON DELETE CASCADE,
  weekday   SMALLINT CHECK (weekday BETWEEN 0 AND 6),   -- NULL = specific date
  on_date   DATE,
  start_time TIME NOT NULL,
  end_time   TIME NOT NULL
);

-- ========== Jobs ==========
CREATE TABLE jobs (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  employer_id   UUID NOT NULL REFERENCES employer_profiles(user_id),
  skill_id      INT  NOT NULL REFERENCES skills(id),
  title         TEXT,
  description   TEXT,
  workers_required INT NOT NULL CHECK (workers_required > 0),
  workers_filled   INT NOT NULL DEFAULT 0,
  work_date     DATE NOT NULL,
  end_date      DATE,
  start_time    TIME,
  end_time      TIME,
  offered_wage  NUMERIC(12,2),
  wage_type     TEXT CHECK (wage_type IN ('per_day','per_hour','per_unit','fixed_project')),
  payment_basis TEXT CHECK (payment_basis IN ('per_worker','per_team','per_unit','fixed_project')),
  min_experience_years NUMERIC(4,1) DEFAULT 0,
  lat DOUBLE PRECISION NOT NULL, lng DOUBLE PRECISION NOT NULL,
  area TEXT, city TEXT, address_text TEXT,
  status        TEXT NOT NULL DEFAULT 'draft'
                CHECK (status IN ('draft','published','partially_filled','filled','in_progress','completed','cancelled','expired')),
  published_at  TIMESTAMPTZ,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ON jobs (status, work_date);
CREATE INDEX ON jobs (skill_id, status);
CREATE INDEX ON jobs (lat, lng);

CREATE TABLE job_applications (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  job_id     UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
  worker_id  UUID NOT NULL REFERENCES worker_profiles(user_id),
  team_id    UUID,                                 -- FK added after teams
  status     TEXT NOT NULL DEFAULT 'submitted'
             CHECK (status IN ('submitted','shortlisted','selected','confirmed','withdrawn','rejected')),
  skill_id   INT REFERENCES skills(id),            -- skill used when applying (snapshot; unaffected by later skill edits)
  match_score NUMERIC(5,2),
  message    TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (job_id, worker_id)
);

-- ========== Teams ==========
CREATE TABLE teams (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  job_id      UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
  leader_id   UUID NOT NULL REFERENCES worker_profiles(user_id),
  name        TEXT,
  target_size INT NOT NULL CHECK (target_size >= 2),
  status      TEXT NOT NULL DEFAULT 'forming'
              CHECK (status IN ('forming','ready','submitted','approved','rejected','disbanded')),
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE job_applications ADD FOREIGN KEY (team_id) REFERENCES teams(id);

CREATE TABLE team_members (
  team_id    UUID NOT NULL REFERENCES teams(id) ON DELETE CASCADE,
  worker_id  UUID NOT NULL REFERENCES worker_profiles(user_id),
  role       TEXT NOT NULL DEFAULT 'member' CHECK (role IN ('leader','member')),
  joined_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (team_id, worker_id)
);

CREATE TABLE team_invitations (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  team_id     UUID NOT NULL REFERENCES teams(id) ON DELETE CASCADE,
  invited_worker_id UUID NOT NULL REFERENCES worker_profiles(user_id),
  invited_by  UUID NOT NULL REFERENCES worker_profiles(user_id),
  status      TEXT NOT NULL DEFAULT 'pending'
              CHECK (status IN ('pending','accepted','rejected','expired','cancelled')),
  expires_at  TIMESTAMPTZ,
  responded_at TIMESTAMPTZ,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (team_id, invited_worker_id)
);

-- ========== Assignments ==========
CREATE TABLE assignments (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  job_id      UUID NOT NULL REFERENCES jobs(id),
  employer_id UUID NOT NULL REFERENCES employer_profiles(user_id),
  team_id     UUID REFERENCES teams(id),
  status      TEXT NOT NULL DEFAULT 'pending_confirmation'
              CHECK (status IN ('pending_confirmation','contacts_unlocked','negotiating',
                                'agreement_confirmed','assigned','in_progress','completed','cancelled')),
  cancelled_by UUID REFERENCES users(id),
  cancel_reason TEXT,
  started_at  TIMESTAMPTZ,
  completed_at TIMESTAMPTZ,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE assignment_members (
  assignment_id UUID NOT NULL REFERENCES assignments(id) ON DELETE CASCADE,
  worker_id     UUID NOT NULL REFERENCES worker_profiles(user_id),
  accepted_at   TIMESTAMPTZ,                -- worker's consent to selection + number sharing
  agreed_amount NUMERIC(12,2),              -- individual amount if different
  PRIMARY KEY (assignment_id, worker_id)
);

CREATE TABLE contact_permissions (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  assignment_id UUID NOT NULL REFERENCES assignments(id) ON DELETE CASCADE,
  viewer_id     UUID NOT NULL REFERENCES users(id),
  target_id     UUID NOT NULL REFERENCES users(id),
  granted_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  revoked_at    TIMESTAMPTZ,
  UNIQUE (assignment_id, viewer_id, target_id)
);

-- ========== Negotiation & agreement ==========
CREATE TABLE price_proposals (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  assignment_id UUID NOT NULL REFERENCES assignments(id) ON DELETE CASCADE,
  version       INT  NOT NULL,
  amount        NUMERIC(12,2) NOT NULL CHECK (amount > 0),
  currency      TEXT NOT NULL DEFAULT 'INR',
  wage_type     TEXT NOT NULL CHECK (wage_type IN ('per_day','per_hour','per_unit','fixed_project')),
  payment_basis TEXT NOT NULL CHECK (payment_basis IN ('per_worker','per_team','per_unit','fixed_project')),
  unit_label    TEXT,                       -- e.g. 'sq ft'
  submitted_by  UUID NOT NULL REFERENCES users(id),
  status        TEXT NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending','accepted','rejected','countered','superseded','expired')),
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (assignment_id, version)
);
-- At most one pending proposal per assignment
CREATE UNIQUE INDEX one_pending_proposal ON price_proposals (assignment_id) WHERE status = 'pending';

CREATE TABLE agreement_confirmations (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  proposal_id UUID NOT NULL REFERENCES price_proposals(id) ON DELETE CASCADE,
  user_id     UUID NOT NULL REFERENCES users(id),
  decision    TEXT NOT NULL CHECK (decision IN ('confirmed','rejected')),
  decided_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (proposal_id, user_id)
);

CREATE TABLE agreements (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  assignment_id UUID NOT NULL UNIQUE REFERENCES assignments(id),
  proposal_id   UUID NOT NULL REFERENCES price_proposals(id),
  final_amount  NUMERIC(12,2) NOT NULL,
  currency      TEXT NOT NULL DEFAULT 'INR',
  wage_type     TEXT NOT NULL,
  payment_basis TEXT NOT NULL,
  agreed_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ========== Money & disputes (separate from agreement) ==========
CREATE TABLE payments (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  assignment_id UUID NOT NULL REFERENCES assignments(id),
  payer_id      UUID NOT NULL REFERENCES users(id),
  payee_id      UUID NOT NULL REFERENCES users(id),
  amount        NUMERIC(12,2) NOT NULL,
  status        TEXT NOT NULL DEFAULT 'due'
                CHECK (status IN ('due','paid_claimed','paid_confirmed','disputed')),
  claimed_at    TIMESTAMPTZ,
  confirmed_at  TIMESTAMPTZ,
  note          TEXT,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE complaints (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  assignment_id UUID REFERENCES assignments(id),
  rating_id     UUID,
  raised_by     UUID NOT NULL REFERENCES users(id),
  against_user  UUID REFERENCES users(id),
  category      TEXT NOT NULL CHECK (category IN ('payment','behaviour','fake_review','safety','other')),
  description   TEXT,
  status        TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','reviewing','resolved','dismissed')),
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ========== Ratings ==========
CREATE TABLE ratings (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  assignment_id UUID NOT NULL REFERENCES assignments(id),
  reviewer_id   UUID NOT NULL REFERENCES users(id),
  reviewee_id   UUID NOT NULL REFERENCES users(id),
  reviewer_role TEXT NOT NULL CHECK (reviewer_role IN ('worker','employer')),
  overall       SMALLINT NOT NULL CHECK (overall BETWEEN 1 AND 5),
  categories    JSONB NOT NULL DEFAULT '{}',   -- Up to three category answers, each true/false
  comment       TEXT,
  status        TEXT NOT NULL DEFAULT 'published' CHECK (status IN ('published','flagged','removed')),
  edit_until    TIMESTAMPTZ,                   -- edit window: 24h after submission
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (assignment_id, reviewer_id, reviewee_id)
);
ALTER TABLE complaints ADD FOREIGN KEY (rating_id) REFERENCES ratings(id);

-- ========== Agent, notifications, audit ==========
CREATE TABLE notifications (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  type       TEXT NOT NULL,
  title      TEXT NOT NULL,
  body       TEXT,
  entity_type TEXT, entity_id UUID,
  read_at    TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ON notifications (user_id, read_at, created_at DESC);

CREATE TABLE conversations (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  context    JSONB NOT NULL DEFAULT '{}',     -- active job_id, assignment_id, draft, language
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE conversation_messages (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
  role            TEXT NOT NULL CHECK (role IN ('user','assistant','tool')),
  content         TEXT,
  tool_name       TEXT,
  tool_payload    JSONB,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE pending_actions (
  token       TEXT PRIMARY KEY,                -- random, unguessable
  user_id     UUID NOT NULL REFERENCES users(id),
  tool_name   TEXT NOT NULL,
  payload     JSONB NOT NULL,
  readback    TEXT NOT NULL,                   -- what the user is shown/hears
  status      TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','confirmed','cancelled','expired')),
  expires_at  TIMESTAMPTZ NOT NULL,
  resolved_at TIMESTAMPTZ,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE translation_cache (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  source_hash     VARCHAR(64) NOT NULL,         -- SHA-256; original source text is not cached
  target_language TEXT NOT NULL CHECK (target_language IN ('hi','mr','en')),
  translated_text TEXT NOT NULL,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (source_hash, target_language)
);
CREATE INDEX ON translation_cache (created_at DESC);

CREATE TABLE audit_log (
  id          BIGSERIAL PRIMARY KEY,
  actor_id    UUID REFERENCES users(id),
  actor_type  TEXT NOT NULL DEFAULT 'user' CHECK (actor_type IN ('user','agent','system')),
  action      TEXT NOT NULL,
  entity_type TEXT NOT NULL,
  entity_id   UUID,
  before      JSONB,
  after       JSONB,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ON audit_log (entity_type, entity_id);
```

## Haversine distance helper

```sql
CREATE OR REPLACE FUNCTION distance_km(lat1 float8, lng1 float8, lat2 float8, lng2 float8)
RETURNS float8 LANGUAGE sql IMMUTABLE AS $$
  SELECT 6371 * 2 * asin(sqrt(
    power(sin(radians(lat2 - lat1) / 2), 2) +
    cos(radians(lat1)) * cos(radians(lat2)) * power(sin(radians(lng2 - lng1) / 2), 2)
  ));
$$;
```

## Seed data

`backend/app/seed.py` inserts: skill catalog (painting, masonry, plumbing, electrical, carpentry, tiling, helper, loading, welding, driving), 5 demo workers, 2 demo employers, 3 open jobs around Hinjewadi, Pune. Seeding is idempotent and runs only when `SEED_DEMO_DATA=true`.

## Switching to Supabase

1. Create a Supabase project and copy the **Session pooler** connection string.
2. Set `DATABASE_URL=postgresql+psycopg://...` and `DB_PGBOUNCER=true`.
3. Run `docker compose run --rm backend alembic upgrade head`.
4. Disable the local `db` service: `docker compose up --no-deps backend frontend`.

If using the transaction pooler (port 6543), disable prepared statements (`DB_PGBOUNCER=true` does this in the engine config).

## Rules enforced in the database

- `users.mobile` is unique; passwords exist only as argon2id hashes.
- Skill edits never touch `job_applications.skill_id` or existing assignments.
- One pending proposal per assignment (partial unique index).
- One rating per reviewer per assignment.
- Profile aggregates include published ratings only; `rating_categories` stores per-category yes ratios.
- Flagged and removed ratings are excluded from profile aggregates.
- One application per worker per job.
- Proposals are append-only: the service layer never updates `amount`, `wage_type` or `payment_basis`.
