# Deployment, Docker and Environment

## 1. Hackathon requirement: front page must load with no env vars

The frontend is a static build served by nginx. It does not need the backend or any key to render. On load it calls `/api/health` and:

- If the API is unreachable: shows the landing page with a quiet "Server is starting" state.
- If services are `not_configured`: shows a small setup notice only for those features.
- Browser speech is capability-detected separately; unsupported browsers get a typing/manual-form fallback.
- Everything else (landing, language picker, how-it-works, demo job cards) renders normally.

The backend must also boot with zero env vars. Every provider is optional and registers as `not_configured`.

## 2. Containers

| Service | Image | Port | Notes |
|---|---|---|---|
| `frontend` | node build → nginx | 3000 | Serves PWA, proxies `/api` to backend |
| `backend` | python:3.12-slim | 8000 | FastAPI via uvicorn |
| `db` | postgres:16-alpine | 5432 | Local default. Skip when using Supabase |

### docker-compose.yml

```yaml
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: ${POSTGRES_USER:-kaam}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-kaam}
      POSTGRES_DB: ${POSTGRES_DB:-kaamkahin}
    volumes: [pgdata:/var/lib/postgresql/data]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-kaam}"]
      interval: 5s
      retries: 10
    profiles: ["", "local-db"]

  backend:
    build: ./backend
    env_file:
      - path: .env
        required: false          # boots without a .env file
    environment:
      DATABASE_URL: ${DATABASE_URL:-postgresql+psycopg://kaam:kaam@db:5432/kaamkahin}
    ports: ["8000:8000"]
    depends_on:
      db: { condition: service_healthy, required: false }
    command: >
      sh -c "alembic upgrade head || echo 'migrations skipped';
             uvicorn app.main:app --host 0.0.0.0 --port 8000"

  frontend:
    build: ./frontend
    ports: ["3000:80"]
    depends_on: [backend]

volumes:
  pgdata:
```

Compose `env_file` with `required: false` needs Docker Compose v2.24+. Fall back to documenting `cp .env.example .env` if older.

### Backend Dockerfile (outline)

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd -m app && chown -R app /app
USER app
HEALTHCHECK CMD python -c "import urllib.request;urllib.request.urlopen('http://localhost:8000/api/health')"
```

### Frontend Dockerfile (outline)

```dockerfile
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
```

### nginx.conf (key parts)

```nginx
server {
  listen 80;
  root /usr/share/nginx/html;
  index index.html;

  location /api/ {
    proxy_pass http://backend:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_buffering off;              # required for SSE
    proxy_read_timeout 1h;
  }
  location / { try_files $uri /index.html; }   # SPA fallback
  location = /sw.js { add_header Cache-Control "no-cache"; }
}
```

Important for the frontend build: never bake API keys into the bundle. The browser only talks to `/api`.

## 3. Environment variables

`.env.example` (all optional):

| Variable | Purpose | If missing |
|---|---|---|
| `DATABASE_URL` | SQLAlchemy URL. Default points at the `db` container | Local DB used |
| `DB_PGBOUNCER` | `true` when using Supabase pooler | Prepared statements stay on |
| `JWT_SECRET` | Token signing | Random per boot (sessions reset) with a warning |
| `COOKIE_SECURE` | `true` behind HTTPS | `false` |
| `SEED_DEMO_DATA` | Insert demo skills/users/jobs | `false` |
| `LOGIN_MAX_ATTEMPTS`, `LOGIN_LOCK_MINUTES` | Login throttling | 5 and 15 |
| `GEMINI_API_KEY` | LLM for the agent and optional job-description translation | Agent unavailable; manual forms work |
| `GEOCODING_PROVIDER`, `GEOCODING_API_KEY` | Reverse geocoding | Manual area picker |
| `CORS_ORIGINS` | Allowed origins | Same-origin only |

Never commit `.env`. Commit only `.env.example`.

## 4. Health model

`GET /api/health` returns `ok` / `degraded` / `down` plus per-service status (`ok`, `not_configured`, `error`). The container health check only requires the process to be up, not every service to be configured.

## 5. Switching to Supabase

1. Create project, copy **Session pooler** URI.
2. In `.env`:

```env
DATABASE_URL=postgresql+psycopg://postgres.<ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres
DB_PGBOUNCER=true
```

3. Run migrations: `docker compose run --rm backend alembic upgrade head`
4. Start without the local database: `docker compose up --build frontend backend` (the `db` service is skipped if you only name the others, and `depends_on.required: false` prevents blocking).
5. Do not enable Supabase Auth/RLS: the backend does authorization.

## 6. Running locally

```bash
cp .env.example .env
docker compose up --build            # everything
docker compose logs -f backend       # watch logs
docker compose down -v               # reset database
```

Dev mode with hot reload: `docker compose -f docker-compose.yml -f docker-compose.dev.yml up` (mounts source, runs `uvicorn --reload` and `vite --host`).

## 7. HTTPS and the microphone

Browser speech recognition and microphone access require a secure context: HTTPS in deployment or `localhost` for development. Geolocation also requires HTTPS or `localhost`. For a demo on a phone:

- Deploy to a host with HTTPS (Render, Railway, Fly.io, a VPS with Caddy), or
- Use a tunnel (Cloudflare Tunnel, ngrok) to expose `localhost:3000` with HTTPS.

A plain `http://<laptop-ip>:3000` will **not** allow the mic or GPS on a phone.

Use Android Chrome as the demo device: it is the target browser for Web Speech API recognition. Check microphone permission before the demo.

## 8. Accounts (no OTP, no SMS cost)

Sign-up is name + mobile + password, so there is no SMS provider, no DLT registration and no per-message cost. Trade-offs to remember:

- Mobile numbers are **not verified**. Duplicates and typos are possible; see `ARCHITECTURE.md` §3a for mitigations.
- No self-serve password reset. Use the operator CLI during the demo: `docker compose exec backend python -m app.cli reset-password <mobile>`.
- `JWT_SECRET` must be set to a stable value in any shared deployment, or sessions reset on every restart.
- Serve over HTTPS so passwords and cookies are protected (`COOKIE_SECURE=true`).

## 9. Pre-demo checklist

- [ ] `docker compose up` works on a clean machine with **no** `.env`: landing page visible
- [ ] Same with `.env` filled: sign-in, Gemini agent, browser speech (on a supported browser), and location work
- [ ] HTTPS URL tested on a real phone (mic and GPS)
- [ ] Seeded demo accounts and a pre-recorded fallback video
- [ ] Wifi fallback: phone hotspot
- [ ] Fresh signup, logout, login and wrong-password lockout tested on a phone
- [ ] Gemini free-tier terms and API quotas checked
- [ ] Database backup/dump of the demo state
