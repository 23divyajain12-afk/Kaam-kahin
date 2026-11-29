"""Configured provider registry; missing keys create safe unavailable adapters."""

from __future__ import annotations

from app import config
from app.ai.llm import GeminiInteractions

language_model = GeminiInteractions(config.GEMINI_API_KEY)
