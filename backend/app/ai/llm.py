"""Gemini Interactions API function-calling adapter."""

from __future__ import annotations

from typing import Any

from google import genai
from google.genai import errors as genai_errors

from app.errors import AppError

GEMINI_MODEL = "gemini-4-hydrogen"


class GeminiInteractions:
    def __init__(self, api_key: str) -> None:
        self._api_key = api_key.strip()
        self.status = "ok" if self._api_key else "not_configured"

    async def generate(
        self,
        *,
        system_instruction: str,
        input_steps: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> dict[str, Any]:
        if not self._api_key:
            raise AppError(503, "AI_PROVIDER_NOT_CONFIGURED", details={"provider": "llm"})

        client = genai.Client(api_key=self._api_key)
        async_client = client.aio
        try:
            interaction = await async_client.interactions.create(
                model=GEMINI_MODEL,
                system_instruction=system_instruction,
                input=input_steps,
                tools=tools,
                store=False,
            )
        except TimeoutError as exc:
            raise AppError(504, "LLM_REQUEST_FAILED") from exc
        except genai_errors.APIError as exc:
            raise AppError(502, "LLM_REQUEST_FAILED") from exc
        finally:
            try:
                await async_client.aclose()
            finally:
                client.close()

        raw_steps = getattr(interaction, "steps", None)
        if not isinstance(raw_steps, list):
            raise AppError(502, "LLM_INVALID_RESPONSE")
        try:
            steps = [
                step
                if isinstance(step, dict)
                else step.model_dump(mode="json", by_alias=True, exclude_none=True)
                for step in raw_steps
            ]
        except (AttributeError, TypeError, ValueError) as exc:
            raise AppError(502, "LLM_INVALID_RESPONSE") from exc

        output_text = getattr(interaction, "output_text", None)
        if not isinstance(output_text, str):
            output_text = _extract_output_text(steps)
        return {"steps": steps, "output_text": output_text}


def _extract_output_text(steps: list[dict[str, Any]]) -> str:
    text_parts: list[str] = []
    for step in steps:
        if not isinstance(step, dict) or step.get("type") != "model_output":
            continue
        content = step.get("content", [])
        if isinstance(content, str):
            text_parts.append(content)
        elif isinstance(content, list):
            text_parts.extend(
                item["text"]
                for item in content
                if isinstance(item, dict)
                and item.get("type") == "text"
                and isinstance(item.get("text"), str)
            )
    return "\n".join(text_parts).strip()
