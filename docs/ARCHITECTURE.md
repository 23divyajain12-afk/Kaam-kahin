# Architecture

> Last updated: 29 November 2026

## 1. Goals and constraints

- **Prod-level hackathon demo**: name + mobile + password accounts, browser speech, Gemini agent, real database, containerized.
- **Always shows a front page**, even with zero environment variables.
- **Database portability**: local PostgreSQL by default, Supabase by changing one env var.
- **Users**: low-literacy, low-end Android, patchy network, Hindi/Marathi first.
- **Trust**: consent and confirmation are enforced by the backend, never by the AI prompt.

## 2. System overview

```text
 Mobile browser (React PWA)
   |  Web Speech API / manual forms / SSE events
   v
 nginx (static PWA + /api reverse proxy)
   v
 FastAPI modular monolith
   |-- routes/     thin HTTP layer, auth + permission checks
   |-- services/   ALL business rules (matching, teams, agreements, ratings)
   |-- ai/         Gemini agent loop, tool registry
   |-- models/     SQLAlchemy
   v
 PostgreSQL (local container | Supabase)

 External (all optional at boot):
   Gemini (LLM) · Geocoding provider
```

**Key principle:** the agent and the REST routes call the *same* service functions. The agent is another client, not a second implementation.

## 3. Modules

| Module | Responsibility |
|---|---|
| Auth | Signup (name, mobile, password), login, JWT issue, role selection |
| Users/Profiles | Worker and employer profiles, skills, availability, location |
| Jobs | Draft → published → filled → closed |
| Matching | SQL filters + weighted ranking, individuals and teams |
| Applications | Worker applications to jobs |
| Teams | Team, members, invitations, leader, size tracking |
| Assignments | Selection, mutual confirmation, status machine |
| Contacts | Contact permissions unlocked after mutual consent |
| Agreements | Price proposals, confirmations, immutable history |
| Payments/Complaints | Tracked separately from agreements |
| Ratings | Two-sided, tied to completed assignments |
| Notifications | In-app, delivered over SSE with polling fallback |
| Agent | Conversation state, tool calling, pending actions |

## 3a. Accounts and skills

### Sign-up and login

```text
Sign up:  name + mobile + password → choose role (Worker / Employer) → profile (voice or manual) → location
Log in:   mobile + password → home for last-used role
```

- Mobile is normalized to `+91XXXXXXXXXX` and validated as an Indian mobile (`^[6-9]\d{9}$`). It is unique per account.
- One account can hold both roles; the second role is added later from the profile screen.
- A one-time consent checkbox records DPDP consent (`users.consent_at`).
- **Numbers are self-declared, not verified.** Without OTP the platform cannot prove a number belongs to the person. Mitigations: unique number, format check, numbers are shown only after mutual confirmation (§5), the UI labels numbers as "given by the user", and any user can report a wrong or abusive number.
- **Password reset:** no self-serve reset without a verified channel. For the demo, an operator CLI resets a password (`python -m app.cli reset-password <mobile>`). Revisit if the product ships.

### Skills are editable at any time

- A worker can add, remove or reorder skills at any time from the profile screen or by voice ("मुझे प्लंबिंग भी आती है").
- Matching always reads the **current** skills, so a change takes effect on the next search and on new job notifications immediately.
- Past records are not rewritten: each application stores the `skill_id` it was submitted with, and confirmed assignments keep the skill of the job. Removing a skill never cancels an existing application or assignment.
- A worker must keep at least one skill to be matchable; otherwise they stay visible only as "profile incomplete".
- Every change is written to `audit_log`, which gives a skill history.
- Skills outside the catalog can be added with the `other` skill plus a free-text label; unmatched labels are reviewed to extend the catalog.

## 4. State machines

### Job
`draft → published → partially_filled → filled → in_progress → completed | cancelled | expired`

### Application
`submitted → shortlisted → selected → confirmed | withdrawn | rejected`

### Assignment
```text
pending_confirmation → contacts_unlocked → negotiating → agreement_confirmed
        → assigned → in_progress → completed
                  \→ cancelled (from any pre-completed state)
```
Starting is employer-only from `assigned`; completion is allowed from `in_progress` by the employer or team leader. Assignment and job lifecycle changes are audited and notify assignment parties. Completion sends a rating prompt to each accepted member and the employer.

### Price proposal
`pending → accepted | rejected | countered | superseded | expired`

Only one proposal per assignment may be `pending` at a time. A counter creates version N+1 and marks N `countered`.

### Team
`forming → ready → submitted → approved | rejected | disbanded`

## 5. Mutual confirmation and contact unlock

1. Employer selects worker/team → assignment `pending_confirmation`.
2. Each selected worker sees a consent screen that **states their number will be shared**.
3. Contacts unlock only when the employer's selection and the worker's acceptance both exist.
4. `contact_permissions` rows are created per (viewer, target) pair. For teams: employer ↔ each confirmed member only. Members do not get each other's numbers through this module unless they are on the same team.
5. `GET /assignments/{id}/contacts` returns numbers only if a permission row is active. Revoked on cancellation.

## 6. Agreement design

- `price_proposals`: append-only history (never update amount in place).
- `agreement_confirmations`: one row per party per proposal.
- `agreements`: current finalized result, pointing at the accepted proposal.
- A proposal becomes an agreement when every required party confirmed **the same proposal id** (amount + payment basis + wage type are immutable on a proposal).
- Required parties: employer + each accepted assignment member. The proposal submitter's assent is recorded with the proposal; every other required party confirms it explicitly. A counterproposal records the counterproposer's assent in the same way. The submitter cannot use the confirm endpoint to act as the other side.
- Payment basis is a required enum: `per_worker`, `per_team`, `per_unit`, `fixed_project`.
- Any change after `agreed` creates a new proposal and requires fresh confirmation.

## 7. Matching

Deterministic SQL for eligibility, then a weighted score for ranking.

Hard filters: skill match, availability window overlaps job time, within worker's preferred distance, not already assigned that slot, active status.

Score (tunable weights in config):

```text
score = 0.35*skill_fit + 0.25*proximity + 0.15*experience_fit
      + 0.15*wage_fit + 0.10*reputation
```

Distance uses haversine in SQL (works on plain Postgres and Supabase). PostGIS is an optional upgrade, not required.

Team suggestions: when a worker applies and wants N more, rank other eligible workers by the same score plus a bonus for sharing area and overlapping availability.

## 8. Confirmation gating (pending actions)

Sensitive tools never execute straight from the model.

```text
Model calls tool  →  service creates pending_action (token, payload, expires 5 min)
                  →  returns readback text + token
User confirms     →  voice "haan" or button tap  →  POST /api/actions/{token}/confirm
                  →  backend verifies same user, not expired, executes once
```

Gated tools: `publish_job`, `unlock_contacts`, `submit_price_proposal`, `confirm_price`, `approve_team`, `confirm_assignment`, `complete_job`, `submit_rating`.

Because execution is only reachable through the authenticated confirm endpoint, a jailbroken prompt cannot skip consent.

## 9. Realtime and notifications

- Notifications stored in `notifications`.
- Server-Sent Events at `/api/events` push new items; client falls back to polling every 5 s if SSE drops.
- Push/WhatsApp/SMS notifications are out of scope for this build.

## 10. Location

- Browser geolocation with permission; reverse-geocode to area/city.
- Three distinct locations: worker preferred, employer current, job site.
- Permission denied → voice or manual picker. GPS never blocks a flow.

## 11. Security

- JWT access (15 min) + refresh (30 days), stored httpOnly cookies.
- Passwords hashed with **argon2id**; never logged, never sent to the LLM, never accepted by voice.
- Login throttling: 5 failed attempts per number locks login for 15 minutes; per-IP rate limit on signup and login.
- Minimum password length 6, must differ from the mobile number, checked against a small common-password list.
- Authorization in services (`can_view_contacts`, `is_assignment_party`), not in routes or prompts.
- All state changes written to `audit_log` (actor, action, entity, before/after, timestamp).
- UUID primary keys to prevent enumeration.
- Voice transcripts are the only voice data stored, in `conversation_messages`; audio is never uploaded to, stored, or processed by the server.
- Mobile numbers are personal data under India's DPDP Act: collect consent at signup, allow deletion.

## 12. Graceful degradation

| Missing | Behaviour |
|---|---|
| All env vars | Landing page loads; `/api/health` lists what is unconfigured; UI shows setup banner |
| Database | API returns 503 on data routes; health shows `db: down`; frontend shows offline state |
| Browser speech unsupported | Voice button is unavailable; typing and manual forms work |
| Gemini key | Agent disabled; manual forms work |
| Geocoding key | Manual area picker |

## 13. Key decisions

| Decision | Choice | Why |
|---|---|---|
| Agent framework | Gemini function calling + custom loop | Workflow is already a backend state machine |
| Auth | Own mobile + password + JWT, not Supabase Auth | Keeps DB swappable, no SMS cost |
| Realtime | SSE | Simpler than websockets, works through nginx |
| Distance | Haversine SQL | No extension needed |
| IDs | UUID | Safe to expose |
| Speech input and output | Browser Web Speech API | Keeps audio processing on the device; no server audio upload |
