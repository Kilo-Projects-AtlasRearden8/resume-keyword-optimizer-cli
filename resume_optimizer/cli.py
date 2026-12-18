"""Command-line interface for the resume keyword optimizer."""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import sys
from typing import Iterable

from .client import LLMEndpointError, LLMClient
from .optimizer import OptimizationResult, optimize, optimize_heuristic


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="resume-optimizer",
        description=(
            "Optimize a resume for a job description using a local LLM endpoint "
            "(default Ollama). Fully local-first: no account, no uploads, no keys."
        ),
    )
    parser.add_argument("resume", help="Path to the resume text file")
    parser.add_argument("job_description", help="Path to the job description text file")
    parser.add_argument("--model", default=None, help="LLM model name (default: llama3)")
    parser.add_argument(
        "--base-url",
        default=None,
        help="OpenAI-compatible endpoint base URL (default: http://localhost:11434/v1)",
    )
    parser.add_argument("--timeout", type=int, default=30, help="Request timeout in seconds")
    parser.add_argument(
        "--no-llm",
        action="store_true",
        help="Skip the LLM and use a local heuristic only (no network)",
    )
    parser.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
        help="Output format",
    )
    parser.add_argument("--out", help="Write JSON result to this file")
    return parser


def read_file(path: str) -> str:
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def format_text(result: OptimizationResult) -> str:
    lines = ["Resume Keyword Optimizer", "=" * 27, ""]
    if result.missing_keywords:
        lines.append("Missing keywords:")
        for keyword in result.missing_keywords:
            lines.append(f"  - {keyword}")
    else:
        lines.append("Missing keywords: none")
    lines.append("")
    if result.matched_keywords:
        lines.append("Matched keywords:")
        for keyword in result.matched_keywords:
            lines.append(f"  - {keyword}")
    lines.append("")
    lines.append("Suggested skills section:")
    lines.append(result.suggested_skills_section)
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        resume_text = read_file(args.resume)
        jd_text = read_file(args.job_description)
    except OSError as exc:
        print(f"error: cannot read input file: {exc}", file=sys.stderr)
        return 1

    if args.no_llm:
        result = optimize_heuristic(resume_text, jd_text)
    else:
        try:
            client = LLMClient(base_url=args.base_url, model=args.model or "llama3", timeout=args.timeout)
            result = optimize(resume_text, jd_text, client)
        except LLMEndpointError:
            result = optimize_heuristic(resume_text, jd_text)

    if args.format == "json":
        payload = {
            "missing_keywords": result.missing_keywords,
            "matched_keywords": result.matched_keywords,
            "suggested_skills_section": result.suggested_skills_section,
            "jd_keywords": result.jd_keywords,
        }
        output = json.dumps(payload, indent=2)
    else:
        output = format_text(result)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(output)
            handle.write("\n")
    else:
        sys.stdout.write(output)
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
