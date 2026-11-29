"""Provider contracts used by the agent service and voice routes."""

from __future__ import annotations

from typing import Any, Protocol


class LanguageModelProvider(Protocol):
    status: str

    async def generate(
        self,
        *,
        system_instruction: str,
        input_steps: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> dict[str, Any]: ...
