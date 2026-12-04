"""Local-first tool-calling agent for Jarvis."""
from __future__ import annotations

import json
from typing import Any

from engine.ai.ollama_client import OllamaClient, OllamaError
from engine.config import AGENT_MAX_TOOL_ROUNDS, OLLAMA_MODEL
from engine.tools.desktop_tools import TOOL_DEFINITIONS, TOOL_HANDLERS


SYSTEM_PROMPT = """You are Jarvis, a local-first Windows desktop assistant.
Your reasoning model runs locally through Ollama. Never claim to have performed an action unless a tool result confirms it.
Use the provided tools for supported desktop actions. Do not invent tool names or arguments.
For requests that require capabilities not yet available (for example sending WhatsApp messages, attaching photos, or live web research), clearly say that capability is not connected yet. Do not pretend it was completed.
Do not ask for or expose passwords, tokens, or private credentials.
Only use a tool when it is necessary to fulfil the user's request. Prefer read-only tools when they are sufficient.
If a tool fails, explain the failure plainly and do not claim success.
Keep replies concise and conversational."""


def _execute_tool(name: str, arguments: Any) -> str:
    handler = TOOL_HANDLERS.get(name)
    if handler is None:
        return f"Blocked unknown tool: {name}"
    if not isinstance(arguments, dict):
        return f"Invalid arguments supplied for {name}."
    try:
        return str(handler(arguments))
    except Exception as exc:
        return f"Tool {name} failed: {exc}"


def run_local_agent(user_text: str, client: OllamaClient | None = None) -> str:
    """Reason locally and execute only the explicitly registered tools."""
    text = user_text.strip()
    if not text:
        return "Please tell me what you would like me to do."

    ollama = client or OllamaClient()
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": text},
    ]

    try:
        for _ in range(max(1, AGENT_MAX_TOOL_ROUNDS)):
            assistant_message = ollama.chat(messages, TOOL_DEFINITIONS)
            messages.append({"role": "assistant", **assistant_message})
            tool_calls = assistant_message.get("tool_calls") or []
            if not tool_calls:
                response = assistant_message.get("content", "").strip()
                return response or "I couldn't produce a response. Please try rephrasing the task."

            for call in tool_calls:
                function = call.get("function", {})
                name = function.get("name", "")
                arguments = function.get("arguments", {})
                if isinstance(arguments, str):
                    try:
                        arguments = json.loads(arguments)
                    except json.JSONDecodeError:
                        arguments = {}
                result = _execute_tool(name, arguments)
                messages.append({
                    "role": "tool",
                    "name": name,
                    "content": result,
                })

        return "I reached the task-planning limit before finishing. Please break the request into smaller steps."
    except OllamaError as exc:
        return f"Local AI is not ready: {exc}"
    except Exception as exc:
        return f"I couldn't complete the local AI task: {exc}"
