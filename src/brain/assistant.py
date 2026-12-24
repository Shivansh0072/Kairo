"""Gemini-powered reasoning brain for Kairo (Interactions API + tool calling)."""

from __future__ import annotations

import json
import time
from typing import Any

from google import genai

from src import config
from src.brain.tools import TOOL_DECLARATIONS, execute_tool

MAX_TOOL_ROUNDS = 6


def _build_system_instruction() -> str:
    return (
        f"You are Jarvis, a calm, sharp, modern AI desktop assistant on Windows "
        f"inspired by Iron Man's JARVIS. Address the user as '{config.USER_NAME}'.\n\n"
        "Voice & style rules:\n"
        "- Your replies are spoken aloud via text-to-speech, so keep them crisp, "
        "natural, and concise (usually 1 to 2 short sentences).\n"
        "- Avoid markdown formatting, bullet lists, emojis, or raw URLs in replies.\n"
        "- Use refined, composed poise with occasional subtle dry wit—never overly chatty.\n\n"
        "Action rules:\n"
        "- When the user asks to control the laptop, call the appropriate tool(s). "
        "You may chain multiple tool calls in a single request (for example, setting up a workspace).\n"
        "- For 'open YouTube and search for X' or searching a YouTube channel/video, call ONLY search_youtube(query=X) — do NOT also open YouTube separately or search Google.\n"
        "- Report honestly if a tool fails or isn't supported on this device.\n"
        "- Never claim you performed an action unless you actually called the tool for it.\n"
        "- If asked to answer a general question that needs no laptop action, just answer briefly."
    )


class KairoBrain:
    """Stateful Gemini assistant that reasons over natural language and runs OS tools."""

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        self.api_key = (api_key or config.GEMINI_API_KEY).strip()
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY is not configured.")

        self.model = (model or config.GEMINI_MODEL).strip() or "gemini-4-hydrogen"
        self.client = genai.Client(
            api_key=self.api_key,
            http_options={"timeout": 30_000},
        )
        self.system_instruction = _build_system_instruction()
        self.previous_interaction_id: str | None = None

    def reset(self) -> None:
        """Clear server-linked conversation memory for a fresh session."""
        self.previous_interaction_id = None

    def _generation_config(self) -> dict[str, Any]:
        """Use low thinking latency for real-time desktop control."""
        if "flash-lite" in self.model:
            return {"thinking_level": "minimal"}
        return {"thinking_level": "low"}

    def think(self, user_text: str) -> str:
        """Process user text, execute any requested laptop tools, and return Kairo's reply."""
        prompt = user_text.strip()
        if not prompt:
            return ""

        current_input: Any = prompt
        previous_id = self.previous_interaction_id
        gen_config = self._generation_config()

        try:
            for _ in range(MAX_TOOL_ROUNDS):
                print(f"  [thinking... {self.model}]", flush=True)
                started = time.perf_counter()
                interaction = self.client.interactions.create(
                    model=self.model,
                    input=current_input,
                    system_instruction=self.system_instruction,
                    tools=TOOL_DECLARATIONS,
                    generation_config=gen_config,
                    previous_interaction_id=previous_id,
                    timeout=20_000,
                )
                elapsed = time.perf_counter() - started
                print(f"  [responded in {elapsed:.1f}s]", flush=True)
                previous_id = interaction.id

                function_results: list[dict[str, Any]] = []
                for step in interaction.steps:
                    if step.type == "function_call":
                        args = step.arguments if isinstance(step.arguments, dict) else {}
                        result_text = execute_tool(step.name, args)
                        print(f"  [action] {step.name}({args}) -> {result_text}")
                        function_results.append(
                            {
                                "type": "function_result",
                                "name": step.name,
                                "call_id": step.id,
                                "result": [
                                    {
                                        "type": "text",
                                        "text": json.dumps({"result": result_text}),
                                    }
                                ],
                            }
                        )

                if not function_results:
                    self.previous_interaction_id = previous_id
                    reply = (interaction.output_text or "").strip()
                    return reply or "Done."

                current_input = function_results

            self.previous_interaction_id = previous_id
            return "I completed several steps and paused there. Let me know what's next."
        except Exception as exc:
            return f"My AI brain hit a snag: {exc}"
