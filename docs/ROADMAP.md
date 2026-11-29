# Roadmap, Team Split and Demo Script

## Build order

The agent is built on top of stable APIs, so backend contracts come first.

| Phase | Scope | Exit check |
|---|---|---|
| 0. Skeleton | Repo, Docker Compose, health endpoint, landing page, migrations | `docker compose up` shows landing page with no `.env` |
| 1. Foundation | Signup/login (name, mobile, password), roles, profiles, editable skills, location | Sign up as worker and employer on a real phone |
| 2. Marketplace | Jobs, search, matching, applications, notifications (SSE) | Employer posts job, worker sees it ranked by distance |
| 3. Teams | Create team, invite, accept/reject, employer approval | 3-person team approved |
| 4. Contacts and price | Mutual confirmation, contact unlock, proposals, parchi, confirmations | Both confirm ₹800 per worker; history kept |
| 5. Ratings | Completion, two-sided ratings, reputation, report | Ratings appear on both profiles |
| 6. Agent and voice | Browser Web Speech API, Gemini tool calling, pending actions, conversation state | Whole flow by voice with confirmation cards on Android Chrome |
| 7. Polish | Hindi/Marathi copy review, offline shell, HTTPS deploy, demo seed | Rehearsed run on a phone |

Phases 1–5 can overlap with early agent work using mock tools.

## Team split

| Member | Owns | First deliverables |
|---|---|---|
| Frontend | PWA, design system, Bol button, parchi, forms, sheets, i18n, SSE client | Tokens + landing page, sign-in, worker home |
| Backend | Auth, schema, services, matching, agreements, ratings, Docker, health | Migrations, auth, jobs, assignments state machine |
| AI/Voice | Browser speech recognition and synthesis, Gemini loop, tools, pending actions, golden transcripts | Text agent endpoint with mock tools, then real tools |

Shared contract: `DATABASE_SCHEMA.md` and `API_SPEC.md`. Change them by pull request only. Generate the OpenAPI types for the frontend from FastAPI to avoid drift.

## Cut list if time runs short

Keep: auth, job post, matching, apply, team, consent, parchi, rating, voice for job post and price.
Cut first: payments tracking, complaints UI, review editing, team suggestions ranking, dark mode.

## Risks

| Risk | Mitigation |
|---|---|
| Fake or mistyped mobile numbers (no verification) | Unique number, India format check, "given by the user" label, report option, numbers shown only after mutual consent |
| Mic/GPS blocked on HTTP | Deploy on HTTPS or use a tunnel |
| Venue wifi | Phone hotspot; screen recording as fallback |
| Browser speech support | Target Android Chrome; feature-detect support, show live transcript, and keep typing/manual forms available; iOS Safari is unreliable and Firefox has no recognition |
| Gemini free-tier terms and rate limits | Check current terms and quotas; preserve manual flows and apply the agent rate limit |
| LLM wrong tool call | Gated actions, schema validation, golden tests |
| Brute-force or stuffed logins | argon2id, 5-attempt lockout, per-IP rate limits |
| Forgotten password | Operator CLI reset for the demo; no self-serve reset |

## Demo script (5 minutes)

1. Open the HTTPS landing page in Android Chrome; show language choice and browser speech support.
2. Employer signs up (name, mobile, password), **speaks** a job: five painters, Hinjewadi, ₹700. Show the live transcript; the draft sheet fills; confirm; published.
3. Worker (second phone) sees the job notification; applies by voice.
4. Worker forms a team; teammate accepts the invitation.
5. Employer approves the team; workers see the consent screen and agree to share numbers.
6. Contacts unlock. Worker says "800 rupees per day, each worker"; the parchi appears on both phones; employer confirms; stamp lands.
7. Mark complete; both rate each other; ratings appear on profiles.
8. Close with the architecture slide: the agent can never skip a confirmation because the backend enforces it.

Also demo once with no Gemini key configured to show the app still loads, manual flows work, and the agent reports as not configured.
