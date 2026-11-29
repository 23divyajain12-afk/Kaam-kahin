"""Translate job descriptions into the authenticated user's chosen language."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import get_current_user
from app.services.translation_service import translate

router = APIRouter(prefix="/api", tags=["translation"])


class TranslateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=5000)
    target_language: Literal["hi", "mr", "en"]


@router.post("/translate")
async def translate_text(
    body: TranslateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _ = user
    return await translate(db, body.text, body.target_language)
