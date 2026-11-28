# Kaam Kahin

Voice-first job marketplace for daily-wage and migrant workers and the contractors who hire them.

**Speak → Understand → Match → Apply → Form Teams → Confirm → Connect → Negotiate → Agree → Work → Rate**

## Documentation map

| File | What it covers |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | System design, modules, state machines, decisions |
| [docs/DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md) | Full PostgreSQL schema (Supabase-compatible) |
| [docs/API_SPEC.md](docs/API_SPEC.md) | REST endpoints, auth, errors, realtime events |
| [docs/AI_AGENT.md](docs/AI_AGENT.md) | Agent loop, tools, confirmation gating, voice pipeline |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Docker, env vars, graceful degradation, Supabase switch |
| [docs/UI_UX_DESIGN.md](docs/UI_UX_DESIGN.md) | Visual identity, layout, components, copy, motion, accessibility |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Build order, team split, demo script |

## Quickstart

```bash
git clone <repo> && cd kaam-kahin
cp .env.example .env        # optional: the app boots without it
docker compose up --build
```

- App: http://localhost:3000
- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/api/health

With no `.env` at all, the landing page still loads. Features that need a missing key show a clear "not set up" state instead of failing. See `docs/DEPLOYMENT.md`.

## Stack

React + Vite (PWA) · FastAPI · SQLAlchemy + Alembic · PostgreSQL (local container, swappable to Supabase via `DATABASE_URL`) · Sarvam Saaras (STT) · Sarvam Bulbul (TTS) · Gemini (intent + tool calling) · Docker Compose.

## Accounts

Sign-up is three fields: **name, mobile number, password**. There is no OTP and no SMS cost. Login is mobile number + password. Workers can change their skills at any time.

## Non-negotiable rules

1. Contacts stay private until both sides confirm.
2. The AI never publishes, shares contacts, or finalizes a price without an explicit user confirmation enforced by the backend.
3. A price is an agreement only when both parties confirm the same amount and payment basis.
4. Payment status is separate from wage agreement.
5. Ratings only for completed assignments.
6. Every state change is stored with timestamp and actor.
