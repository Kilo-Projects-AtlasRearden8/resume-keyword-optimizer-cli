"""Tests for the LLM endpoint client. All network calls are mocked; runs offline."""

from __future__ import annotations

import json
from unittest.mock import patch

import pytest

from resume_optimizer.client import LLMEndpointError, LLMClient


class _FakeResponse:
    def __init__(self, body: bytes, status: int = 200) -> None:
        self.status = status
        self._body = body

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, *args) -> bool:
        return False


def _json_response(payload: object, status: int = 200) -> _FakeResponse:
    if isinstance(payload, bytes):
        return _FakeResponse(payload, status)
    return _FakeResponse(json.dumps(payload).encode("utf-8"), status)


def test_chat_posts_expected_payload_and_returns_parsed_json() -> None:
    response = _json_response({"choices": [{"message": {"content": "hello"}}]})
    with patch("resume_optimizer.client.urllib.request.urlopen", return_value=response) as mock:
        client = LLMClient(base_url="http://localhost:11434/v1", model="llama3", timeout=25)
        result = client.chat([{"role": "user", "content": "hi"}])
    assert result == {"choices": [{"message": {"content": "hello"}}]}
    call_args = mock.call_args
    assert call_args.kwargs["timeout"] == 25
    request = call_args.args[0]
    assert request.method == "POST"
    assert any(value == "application/json" for _, value in request.header_items())
    payload = json.loads(request.data.decode("utf-8"))
    assert payload["model"] == "llama3"
    assert payload["stream"] is False
    assert any(m["role"] == "user" and m["content"] == "hi" for m in payload["messages"])


def test_complete_json_extracts_message_content() -> None:
    response = _json_response(
        {"choices": [{"message": {"content": '{"jd_keywords": ["python", "docker"]}'}}]}
    )
    with patch("resume_optimizer.client.urllib.request.urlopen", return_value=response):
        client = LLMClient()
        content = client.complete_json("system prompt", "user prompt")
    assert content == '{"jd_keywords": ["python", "docker"]}'


def test_connection_error_raises_llm_endpoint_error() -> None:
    import urllib.error

    with patch(
        "resume_optimizer.client.urllib.request.urlopen",
        side_effect=urllib.error.URLError("connection refused"),
    ):
        client = LLMClient()
        with pytest.raises(LLMEndpointError):
            client.chat([{"role": "user", "content": "hi"}])


def test_http_error_raises_llm_endpoint_error() -> None:
    import urllib.error

    with patch(
        "resume_optimizer.client.urllib.request.urlopen",
        side_effect=urllib.error.HTTPError("http://x/v1/chat/completions", 502, "bad gateway", {}, None),
    ):
        client = LLMClient()
        with pytest.raises(LLMEndpointError):
            client.chat([{"role": "user", "content": "hi"}])


def test_invalid_json_raises_llm_endpoint_error() -> None:
    with patch(
        "resume_optimizer.client.urllib.request.urlopen",
        return_value=_FakeResponse(b"not json"),
    ):
        client = LLMClient()
        with pytest.raises(LLMEndpointError):
            client.chat([{"role": "user", "content": "hi"}])


def test_unexpected_response_shape_raises_llm_endpoint_error() -> None:
    with patch(
        "resume_optimizer.client.urllib.request.urlopen",
        return_value=_json_response({"object": "chat.completion"}),
    ):
        client = LLMClient()
        with pytest.raises(LLMEndpointError):
            client.complete_json("system", "user")
