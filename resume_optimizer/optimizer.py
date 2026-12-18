"""Core optimization logic: extract job keywords, compare with a resume, suggest a skills section."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from .client import LLMEndpointError, LLMClient

_SYSTEM_PROMPT = (
    "You extract job-description keywords. Return ONLY a JSON object with keys "
    "\"jd_keywords\" (list of strings) and \"suggested_skills_section\" (string). "
    "The skills section should be a short, resume-ready paragraph listing relevant "
    "skills from the job description. Do not include medical advice or diagnoses."
)

_EXTRACT_USER_TEMPLATE = """JOB DESCRIPTION:
{jd}

RESUME:
{resume}

Return JSON only."""


@dataclass
class OptimizationResult:
    missing_keywords: list[str]
    matched_keywords: list[str]
    suggested_skills_section: str
    jd_keywords: list[str]


def normalize(text: str) -> str:
    text = re.sub(r"[^a-z0-9+#.\-]", " ", text.lower())
    tokens = [token.strip(".-") for token in text.split()]
    return " ".join(token for token in tokens if token)


def tokenize(text: str) -> set[str]:
    return set(normalize(text).split())


def _contains(resume_tokens: set[str], keyword: str) -> bool:
    key = normalize(keyword).strip()
    if not key:
        return True
    parts = key.split()
    if len(parts) == 1:
        return key in resume_tokens
    return all(part in resume_tokens for part in parts)


def compare_keywords(jd_keywords: list[str], resume_text: str) -> tuple[list[str], list[str]]:
    resume_tokens = tokenize(resume_text)
    missing: list[str] = []
    matched: list[str] = []
    for keyword in jd_keywords:
        if _contains(resume_tokens, keyword):
            matched.append(keyword)
        else:
            missing.append(keyword)
    return missing, matched


def build_skills_section(jd_keywords: list[str], missing_keywords: list[str]) -> str:
    priority = missing_keywords[:12] or jd_keywords[:12]
    if not priority:
        return "Skills: patient care, clinical assessment, communication, teamwork."
    items = ", ".join(priority)
    return f"Skills: {items}. Experienced applying these capabilities in clinical and team-based settings."


def optimize(resume_text: str, jd_text: str, client: LLMClient) -> OptimizationResult:
    user_prompt = _EXTRACT_USER_TEMPLATE.format(jd=jd_text, resume=resume_text)
    content = client.complete_json(_SYSTEM_PROMPT, user_prompt)
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        data = {}
    if not isinstance(data, dict):
        data = {}
    jd_keywords = [str(k) for k in data.get("jd_keywords", []) if str(k).strip()]
    suggested = str(data.get("suggested_skills_section", "") or "")
    missing, matched = compare_keywords(jd_keywords, resume_text)
    if not suggested:
        suggested = build_skills_section(jd_keywords, missing)
    return OptimizationResult(
        missing_keywords=missing,
        matched_keywords=matched,
        suggested_skills_section=suggested,
        jd_keywords=jd_keywords,
    )


def heuristic_keywords_from_jd(jd_text: str) -> list[str]:
    seen: set[str] = set()
    keywords: list[str] = []
    for token in tokenize(jd_text):
        if len(token) >= 4 and token not in seen:
            seen.add(token)
            keywords.append(token)
    return keywords[:40]


def optimize_heuristic(resume_text: str, jd_text: str) -> OptimizationResult:
    """Fully local fallback: no network, no LLM, no keys."""
    jd_keywords = heuristic_keywords_from_jd(jd_text)
    missing, matched = compare_keywords(jd_keywords, resume_text)
    suggested = build_skills_section(jd_keywords, missing)
    return OptimizationResult(
        missing_keywords=missing,
        matched_keywords=matched,
        suggested_skills_section=suggested,
        jd_keywords=jd_keywords,
    )
