"""Sanitize untrusted text before persistence or model prompts."""

from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any
from uuid import UUID

_MOBILE_PATTERN = re.compile(r"(?<!\d)(?:\+?91[ -]?)?[6-9]\d{9}(?!\d)")
_CREDENTIAL_PATTERN = re.compile(
    r"\b(?P<label>password(?:[ _-]?hash)?|passcode|pin|otp|one[- _]?time password|"
    r"api[ _-]?key|secret(?:[ _-]?key)?|access[_ -]?token|refresh[_ -]?token|"
    r"bearer[_ -]?token|token|credential|credentials)\b"
    r"(?:[\"']?\s*[:=]\s*[\"']?|[\"']?\s+(?:is|equals)\s+|[\"']?\s+)"
    r"(?P<value>[^,;.!?}\r\n]+)",
    re.IGNORECASE,
)
_SENSITIVE_KEYS = {
    "access_token",
    "api_key",
    "bearer_token",
    "contact_number",
    "mobile",
    "mobile_number",
    "otp",
    "password",
    "password_hash",
    "passcode",
    "phone",
    "phone_number",
    "pin",
    "refresh_token",
    "secret",
    "token",
}


def sanitize_prompt_text(value: str) -> str:
    value = _MOBILE_PATTERN.sub("[number hidden]", value)
    return _CREDENTIAL_PATTERN.sub(
        lambda match: f"{match.group('label')} [credential hidden]",
        value,
    )


def sanitize_prompt_value(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: sanitize_prompt_value(item)
            for key, item in value.items()
            if key.casefold() not in _SENSITIVE_KEYS
        }
    if isinstance(value, list):
        return [sanitize_prompt_value(item) for item in value]
    if isinstance(value, str):
        return sanitize_prompt_text(value)
    if isinstance(value, (UUID, datetime)):
        return str(value)
    return value


def quoted_data(value: Any) -> str:
    serialized = json.dumps(
        sanitize_prompt_value(value),
        ensure_ascii=False,
        default=str,
    )
    serialized = serialized.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    return f"<untrusted_data>{serialized}</untrusted_data>"
