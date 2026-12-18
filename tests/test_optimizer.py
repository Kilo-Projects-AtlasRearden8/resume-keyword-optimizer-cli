"""Tests for the optimizer logic. Uses fake clients; runs offline with no keys."""

from __future__ import annotations

import io
import json

from resume_optimizer.client import LLMEndpointError
from resume_optimizer.optimizer import (
    OptimizationResult,
    compare_keywords,
    optimize,
    optimize_heuristic,
)


class _FakeClient:
    def __init__(self, content: str) -> None:
        self.content = content
        self.calls = 0

    def complete_json(self, system_prompt: str, user_prompt: str) -> str:
        self.calls += 1
        return self.content


class _BrokenClient:
    def complete_json(self, system_prompt: str, user_prompt: str) -> str:
        raise LLMEndpointError("endpoint down")


def test_optimize_finds_missing_and_matched_keywords() -> None:
    payload = {
        "jd_keywords": ["python", "pytest", "docker"],
        "suggested_skills_section": "Skills: python, pytest, docker.",
    }
    client = _FakeClient(content=json.dumps(payload))
    result = optimize(
        resume_text="I know python and writing tests.",
        jd_text="We need python, pytest, and docker experience.",
        client=client,
    )
    assert client.calls == 1
    assert "docker" in result.missing_keywords
    assert "python" in result.matched_keywords
    assert result.suggested_skills_section == "Skills: python, pytest, docker."
    assert result.jd_keywords == ["python", "pytest", "docker"]


def test_optimize_multi_word_keyword_matching() -> None:
    payload = {"jd_keywords": ["ventilator management", "iv therapy"], "suggested_skills_section": ""}
    client = _FakeClient(content=json.dumps(payload))
    result = optimize(
        resume_text="Experienced with ventilator management and IV therapy.",
        jd_text="ICU role requiring ventilator management and IV therapy.",
        client=client,
    )
    assert result.missing_keywords == []
    assert "ventilator management" in result.matched_keywords
    assert "iv therapy" in result.matched_keywords


def test_optimize_generates_skills_section_when_llm_omits_it() -> None:
    client = _FakeClient(content=json.dumps({"jd_keywords": ["java", "spring"]}))
    result = optimize(resume_text="I know python.", jd_text="We need java and spring.", client=client)
    assert result.missing_keywords == ["java", "spring"]
    assert result.suggested_skills_section.startswith("Skills:")


def test_optimize_invalid_json_from_llm_degrades_gracefully() -> None:
    client = _FakeClient(content="not json at all")
    result = optimize(resume_text="nurse resume", jd_text="ICU needs ventilator management", client=client)
    assert result.missing_keywords == []
    assert result.jd_keywords == []


def test_optimize_raises_when_endpoint_is_down() -> None:
    client = _BrokenClient()
    try:
        optimize("resume", "jd", client)
    except LLMEndpointError:
        pass
    else:
        raise AssertionError("expected LLMEndpointError")


def test_heuristic_requires_no_network_and_finds_gaps() -> None:
    result = optimize_heuristic(
        resume_text="ICU nurse experienced with ventilator management and patient care.",
        jd_text="ICU role requiring ventilator management, hemodynamic monitoring, and ACLS certification.",
    )
    assert "ventilator" in result.matched_keywords or "management" in result.matched_keywords
    assert "hemodynamic" in result.missing_keywords
    assert result.suggested_skills_section.startswith("Skills:")


def test_compare_keywords_case_insensitive_and_multiword() -> None:
    missing, matched = compare_keywords(["Python", "CI/CD", "java"], "I use python and ci cd pipelines.")
    assert "Python" in matched
    assert "CI/CD" in matched
    assert "java" in missing
