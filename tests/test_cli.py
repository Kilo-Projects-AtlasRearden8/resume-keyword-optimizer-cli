"""Tests for the CLI. Runs offline; LLM endpoint is stubbed or skipped."""

from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile

from resume_optimizer.client import LLMEndpointError
from resume_optimizer.cli import main


def _write(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def test_cli_text_output_with_no_llm(tmp_path) -> None:
    resume = tmp_path / "resume.txt"
    jd = tmp_path / "jd.txt"
    _write(resume, "Registered nurse with patient care and IV therapy experience.")
    _write(jd, "ICU role requiring ventilator management and hemodynamic monitoring.")

    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main([str(resume), str(jd), "--no-llm"])
    assert code == 0
    text = out.getvalue()
    assert "Missing keywords:" in text
    assert "ventilator" in text.lower()
    assert "Suggested skills section:" in text


def test_cli_json_output_writes_to_file(tmp_path) -> None:
    resume = tmp_path / "resume.txt"
    jd = tmp_path / "jd.txt"
    out_file = tmp_path / "result.json"
    _write(resume, "Nurse resume.")
    _write(jd, "Job needs python and docker.")

    code = main([str(resume), str(jd), "--no-llm", "--format", "json", "--out", str(out_file)])
    assert code == 0
    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert "missing_keywords" in data
    assert "suggested_skills_section" in data


def test_cli_falls_back_to_heuristic_when_llm_endpoint_is_down(tmp_path, monkeypatch) -> None:
    resume = tmp_path / "resume.txt"
    jd = tmp_path / "jd.txt"
    _write(resume, "Nurse resume.")
    _write(jd, "Job needs ventilator management.")

    def broken_client(*args, **kwargs):
        raise LLMEndpointError("down")

    monkeypatch.setattr("resume_optimizer.cli.LLMClient", broken_client)

    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main([str(resume), str(jd)])
    assert code == 0
    assert "Missing keywords:" in out.getvalue()


def test_cli_missing_file_exits_nonzero(tmp_path) -> None:
    code = main([str(tmp_path / "does-not-exist.txt"), str(tmp_path / "jd.txt")])
    assert code != 0
