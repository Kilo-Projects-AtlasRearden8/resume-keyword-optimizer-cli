"""OpenAI-compatible HTTP client used by the resume optimizer."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Iterable


class LLMEndpointError(RuntimeError):
    """Raised when the LLM endpoint cannot be reached or returns bad data."""


class LLMClient:
    """Thin client for OpenAI-compatible /chat/completions endpoints.

    Defaults to a local Ollama instance at http://localhost:11434/v1 so the
    tool works fully local-first with no account and no uploaded data.
    """

    def __init__(self, base_url: str = "http://localhost:11434/v1", model: str = "llama3", timeout: int = 30) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def chat(self, messages: list[dict[str, str]], temperature: float = 0.2) -> dict:
        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "stream": False,
        }
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")
            raise LLMEndpointError(f"LLM endpoint returned HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise LLMEndpointError(f"cannot reach LLM endpoint {self.base_url}: {exc}") from exc
        try:
            return json.loads(body)
        except json.JSONDecodeError as exc:
            raise LLMEndpointError(f"invalid JSON from LLM endpoint: {exc}") from exc

    def complete_json(self, system_prompt: str, user_prompt: str) -> str:
        raw = self.chat(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]
        )
        try:
            return raw["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMEndpointError(f"unexpected LLM response shape: {raw!r}") from exc
