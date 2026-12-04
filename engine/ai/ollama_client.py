"""Minimal Ollama HTTP client. No cloud model or API key is used."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from engine.config import OLLAMA_HOST, OLLAMA_MODEL, OLLAMA_TIMEOUT_SECONDS


class OllamaError(RuntimeError):
    """Raised when the local Ollama service cannot complete a request."""


class OllamaClient:
    def __init__(
        self,
        host: str = OLLAMA_HOST,
        model: str = OLLAMA_MODEL,
        timeout: int = OLLAMA_TIMEOUT_SECONDS,
    ) -> None:
        self.host = host.rstrip("/")
        self.model = model
        self.timeout = timeout

    def chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> dict[str, Any]:
        payload = {
            "model": self.model,
            "messages": messages,
            "tools": tools,
            "stream": False,
            "keep_alive": "5m",
            "options": {"temperature": 0.2},
        }
        request = urllib.request.Request(
            f"{self.host}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            details = exc.read().decode("utf-8", errors="replace")
            if exc.code == 404:
                raise OllamaError(
                    f"Model {self.model!r} is not available in Ollama. Install it with: ollama pull {self.model}"
                ) from exc
            raise OllamaError(f"Ollama returned HTTP {exc.code}: {details}") from exc
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            raise OllamaError(
                "I cannot reach the local Ollama service. Start Ollama and make sure it is listening at "
                f"{self.host}."
            ) from exc
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise OllamaError("Ollama returned an invalid response.") from exc

        message = result.get("message")
        if not isinstance(message, dict):
            raise OllamaError("Ollama returned a response without a message.")
        return message
