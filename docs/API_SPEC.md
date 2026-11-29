# API Specification

Base URL: `/api`. JSON in, JSON out. Interactive docs at `/docs` (FastAPI OpenAPI).

## Conventions

- **Auth:** httpOnly cookie `access_token` (JWT, 15 min) plus `refresh_token` (30 days). `Authorization: Bearer` is also accepted for tools.
- **IDs:** UUID strings.
- **Language:** `Accept-Language: hi|mr|en`; error `message` is localized, `code` is stable.
- **Errors:**

```json
{ "error": { "code": "AGREEMENT_ALREADY_CONFIRMED", "message": "...", "details": {} } }
```

- **Idempotency:** state-changing POSTs accept `Idempotency-Key` header.
- **Pagination:** `?limit=20&cursor=...`.

## Health and setup (works with zero env vars)

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/health` | GET | Liveness plus per-service status |

```json
{
  "status": "degraded",
  "services": {
    "database": "ok",
    "llm": "not_configured",
    "geocoding": "not_configured"
  }
}
```

The frontend reads this once on load and shows setup notices only for the missing services.

## Auth

| Endpoint | Method | Body | Notes |
|---|---|---|---|
| `/auth/signup` | POST | `{ "full_name", "mobile", "password", "role": "worker" \| "employer", "consent": true }` | Creates user + empty role profile, logs in. `409 MOBILE_ALREADY_REGISTERED` if number exists |
| `/auth/login` | POST | `{ "mobile", "password" }` | `401 INVALID_CREDENTIALS`; `429 TOO_MANY_ATTEMPTS` after 5 failures (15 min lock) |
| `/auth/role` | POST | `{ "role": "worker" \| "employer" }` | Adds the second role to an existing account |
| `/auth/change-password` | POST | `{ "current_password", "new_password" }` | Revokes other sessions |
| `/auth/refresh` | POST | | Rotates refresh token |
| `/auth/logout` | POST | | Revokes refresh token |
| `/auth/me` | GET | | Current user and roles |

Validation: mobile must match `^[6-9]\d{9}$` (stored as `+91…`); password at least 6 characters and not equal to the mobile number. Passwords are never returned, logged or accepted through `/agent/message`.

## Profiles

| Endpoint | Method | Purpose |
|---|---|---|
| `/workers/profile` | GET / PUT | Own worker profile (skills, availability inside) |
| `/workers/skills` | GET | Own skills |
| `/workers/skills` | PUT | Replace the full skill set `[{skill_id, custom_label?, years?, is_primary?}]`, any time |
| `/workers/skills/{skill_id}` | PATCH / DELETE | Edit years/primary, or remove one skill |
| `/workers/{id}` | GET | Public view: name, skills, rating. **No mobile number.** |
| `/employers/profile` | GET / PUT | Own employer profile |
| `/employers/{id}` | GET | Public view with rating |
| `/skills` | GET | Skill catalog |
| `/location/reverse` | POST | `{lat,lng}` → area, city, address |
| `/location/search` | GET | Text search for manual picker |

## Jobs and matching

| Endpoint | Method | Purpose |
|---|---|---|
| `/jobs` | POST | Create draft |
| `/jobs/{id}` | GET / PATCH | Read / edit draft |
| `/jobs/{id}/publish` | POST | Publish (agent route goes through pending action) |
| `/jobs/{id}/cancel` | POST | Cancel |
| `/jobs/search` | GET | Worker search: `skill, lat, lng, radius_km, date` |
| `/jobs/{id}/matches` | GET | Employer: ranked workers/teams |
| `/jobs/{id}/applications` | GET / POST | Employer lists; worker applies |
| `/applications/{id}/withdraw` | POST | Worker withdraws |

## Teams

| Endpoint | Method | Purpose |
|---|---|---|
| `/teams` | POST | Create team for a job `{job_id, target_size}` |
| `/teams/{id}` | GET | Team detail |
| `/teams/{id}/suggestions` | GET | Suggested workers to invite |
| `/teams/{id}/invite` | POST | `{worker_id}` |
| `/team-invitations/{id}/respond` | POST | `{ "decision": "accept" \| "reject" }` |
| `/teams/{id}/submit` | POST | Leader submits team to employer |
| `/teams/{id}/approve` | POST | Employer approves; creates assignment |
| `/teams/{id}/reject` | POST | Employer rejects |

## Assignments, contacts

| Endpoint | Method | Purpose |
|---|---|---|
| `/assignments` | POST | Employer selects worker/team `{job_id, application_ids or team_id}` |
| `/assignments/{id}` | GET | Status, members, agreement |
| `/assignments/{id}/accept` | POST | Worker accepts selection; consent to share number |
| `/assignments/{id}/decline` | POST | Worker declines |
| `/assignments/{id}/contacts` | GET | Numbers, only if permission is active, else `403 CONTACTS_LOCKED` |
| `/assignments/{id}/start` | POST | Employer starts an assigned job; syncs job to `in_progress` |
| `/assignments/{id}/complete` | POST | Employer or team leader completes an in-progress job; prompts ratings |
| `/assignments/{id}/cancel` | POST | Cancel with reason |

## Negotiation and agreements

| Endpoint | Method | Purpose |
|---|---|---|
| `/agreements/propose` | POST | `{assignment_id, amount, wage_type, payment_basis, unit_label?}` |
| `/agreements/{proposal_id}/confirm` | POST | Confirm exactly this proposal |
| `/agreements/{proposal_id}/reject` | POST | Reject, optionally with `counter` body |
| `/assignments/{id}/agreement` | GET | Current agreement + proposal history |

Validation: only assignment parties may call; proposal must be `pending`; amount/basis shown in the confirm request must match the stored proposal. Proposal creation records the submitter's assent; the submitter cannot use the confirm endpoint to act as the other side. A counterproposal records the counterproposer's assent and requires fresh confirmation from every other required party.

## Payments and complaints

| Endpoint | Method | Purpose |
|---|---|---|
| `/assignments/{id}/payments` | GET / POST | List, or payer records "paid" |
| `/payments/{id}/confirm` | POST | Payee confirms receipt |
| `/payments/{id}/dispute` | POST | Payer or payee marks a claimed/confirmed payment disputed |
| `/complaints` | POST | Report payment, behaviour, safety or other issues |

## Ratings

| Endpoint | Method | Purpose |
|---|---|---|
| `/ratings` | POST | `{assignment_id, reviewee_id, overall, categories, comment}` |
| `/ratings/{id}` | PATCH | Edit within 24 h |
| `/users/{id}/ratings` | GET | Published ratings and averages; use `?role=worker` or `?role=employer` to select a profile when the user has both roles |
| `/ratings/{id}/report` | POST | Report abusive review |

Ratings require a completed assignment. Only the employer and accepted workers may rate opposite-side parties; workers cannot rate one another. Each reviewer can rate each reviewee once per assignment. Categories are up to three yes/no answers selected from the reviewer-role category set. Published ratings alone contribute to overall and per-category profile averages. A rating report flags it as a fake review until operator moderation via `python -m app.cli moderate-rating <id> publish|remove`.

## Notifications and realtime

| Endpoint | Method | Purpose |
|---|---|---|
| `/notifications` | GET | List |
| `/notifications/{id}/read` | POST | Mark read |
| `/events` | GET (SSE) | Stream: `notification`, `assignment_update`, `proposal_update` |

## Agent and translation

| Endpoint | Method | Purpose |
|---|---|---|
| `/agent/message` | POST JSON | Send typed text or a browser-recognized transcript to the agent |
| `/translate` | POST JSON | Optional job-description translation; Gemini-backed with a small cache |
| `/actions/{token}` | GET | Fetch pending action readback |
| `/actions/{token}/confirm` | POST | Execute the pending action |
| `/actions/{token}/cancel` | POST | Cancel it |

Speech recognition and speech synthesis run in the browser. No audio is uploaded to or processed by the backend. Gemini handles Hindi, Marathi and English directly; there is no separate translation service. `/translate` is optional and intended for job descriptions.

Example `POST /api/agent/message` request:

```json
{
  "conversation_id": "…",
  "message": "हमारी बात हो गई है, आठ सौ रुपये रोज़",
  "assignment_id": "…"
}
```

`assignment_id` is optional trusted page context sent from an assignment detail view. The server verifies that the authenticated user is the employer or an assignment member before adding it to the conversation context.

Example response:

```json
{
  "conversation_id": "…",
  "reply_text": "₹800 प्रति दिन, प्रति कामगार। क्या मैं यह मालिक को भेज दूँ?",
  "pending_action": {
    "token": "…",
    "tool_name": "submit_price_proposal",
    "readback": "₹800 प्रति दिन — प्रति कामगार — का भाव प्रस्ताव भेजूँ?",
    "expires_at": "2026-11-29T10:05:00+00:00"
  },
  "ui_hints": {}
}
```

`pending_action` is `null` when the model did not request a gated action. A draft tool may populate `ui_hints.job_draft`.

Example `POST /api/translate` request and response:

```json
{ "text": "काम का विवरण", "target_language": "mr" }
```

```json
{ "translated_text": "कामाचे वर्णन", "target_language": "mr" }
```

## Permission matrix (enforced in services)

| Action | Who |
|---|---|
| View worker mobile | Employer of a confirmed assignment with active `contact_permissions` |
| View employer mobile | Confirmed worker on that assignment |
| Propose / confirm price | Assignment parties only |
| Rate | Assignment parties after `completed` |
| Approve team | Job's employer |
| Accept invitation | The invited worker only |
