"""FastAPI application — Phase 1 (Auth, Profiles, Skills, Location)."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import config
from app.errors import AppError, app_error_handler
from app.routes.agent import router as agent_router
from app.routes.auth import router as auth_router
from app.routes.health import router as health_router
from app.routes.jobs import router as jobs_router
from app.routes.notifications import router as notifications_router
from app.routes.profiles import router as profiles_router
from app.routes.teams import router as teams_router
from app.routes.assignments import router as assignments_router
from app.routes.agreements import router as agreements_router
from app.routes.ratings import router as ratings_router
from app.routes.complaints import router as complaints_router
from app.routes.payments import router as payments_router
from app.routes.translate import router as translate_router
from app.seed import run_seed

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if config._jwt_generated:
        logger.warning("JWT_SECRET not set — using random secret. Sessions will reset on restart.")
    run_seed()
    yield


app = FastAPI(
    title="Kaam Kahin API",
    description="Voice-first job marketplace for daily-wage workers",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Error handler
app.add_exception_handler(AppError, app_error_handler)

# CORS
origins = [o.strip() for o in config.CORS_ORIGINS.split(",") if o.strip()] if config.CORS_ORIGINS else []
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(health_router)
app.include_router(auth_router)
app.include_router(profiles_router)
app.include_router(jobs_router)
app.include_router(notifications_router)
app.include_router(teams_router)
app.include_router(assignments_router)
app.include_router(agreements_router)
app.include_router(ratings_router)
app.include_router(complaints_router)
app.include_router(payments_router)
app.include_router(agent_router)
app.include_router(translate_router)
