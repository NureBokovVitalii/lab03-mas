"""Координатор: делегування, яке обирає модель (тут – сценарій)."""

import asyncio
from collections.abc import AsyncGenerator

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from app.coordinator import build_coordinator
from run_cli import run_once
from tests.fixtures import CODE


class CallingLlm(BaseLlm):
    """Координатор викликає security_expert, експерт відповідає, координатор підсумовує."""

    turn: int = 0

    async def generate_content_async(
        self, llm_request, stream=False
    ) -> AsyncGenerator[LlmResponse, None]:
        instruction = str(llm_request.config.system_instruction or "")
        if "application security engineer" in instruction:
            part = types.Part(text="- рядок 5: SQL-ін'єкція (CWE-89)")
        elif self.turn == 0:
            self.turn += 1
            part = types.Part(
                function_call=types.FunctionCall(
                    name="security_expert", args={"request": CODE}
                )
            )
        else:
            part = types.Part(text="Підсумок: виправити SQL-ін'єкцію в рядку 5.")
        yield LlmResponse(content=types.Content(role="model", parts=[part]))


def test_coordinator_delegates_to_one_expert():
    result = asyncio.run(
        run_once(build_coordinator(CallingLlm(model="scripted")), CODE)
    )
    authors = [s["author"] for s in result["trace"]]
    assert "security_expert" in authors
    assert "style_expert" not in authors and "bug_expert" not in authors
    assert result["trace"][-1]["text"].startswith("Підсумок")


def test_experts_cannot_transfer_control():
    """Регресія: на справжній моделі експерт повертав керування і запускав координатора по колу."""
    coordinator = build_coordinator(CallingLlm(model="scripted"))
    for expert in coordinator.sub_agents:
        assert expert.disallow_transfer_to_parent
        assert expert.disallow_transfer_to_peers
