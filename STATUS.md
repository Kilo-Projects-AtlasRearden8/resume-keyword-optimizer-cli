# STATUS

## What was built

`resume-keyword-optimizer-cli`: a small, local-first Python CLI that helps job
seekers tailor resumes to job descriptions by finding missing keywords and
suggesting a rewritten skills section.

- `resume_optimizer/client.py` — thin client for OpenAI-compatible
  `/chat/completions endpoints; defaults to local Ollama at
  `http://localhost:11434/v1` (model `llama3`). No account, no uploads, no API
  keys.
- `resume_optimizer/optimizer.py` — asks the LLM to extract job-description
  keywords and suggest a skills section, compares keywords against the resume
  locally, and falls back to a fully local heuristic (`optimize_heuristic`,
  `--no-llm`) when the endpoint is unreachable.
- `resume_optimizer/cli.py` — argparse CLI: `resume-optimizer RESUME JD`
  with `--model`, `--base-url`, `--timeout`, `--no-llm`, `--format text|json`,
  `--out`.
- `tests/` — 17 tests, all mocked or local-heuristic; runs offline with `pytest`
  and no keys.
- `README.md` — usage with copy-paste commands, local-first design, disclaimer,
  Asdale Dynamics, LLC credit.
- `LICENSE` — MIT, copyright `Copyright (c) 2026 Asdale Dynamics, LLC`.
- `pyproject.toml` — installs the `resume-optimizer` console script.

## How to run

```bash
pip install -e .
resume-optimizer resume.txt job_description.txt
resume-optimizer resume.txt job_description.txt --no-llm --format json
resume-optimizer --help
```

## Verification results

- `python3 -m pytest` — 17 passed, 0 failed. Tests use mocked endpoints and the
  local heuristic; no network and no API keys are required.
- Manual smoke test against the real `LLMClient` talking to a local mock
  OpenAI-compatible server on `127.0.0.1:19555` — missing keywords, multi-word
  matching, and the LLM-suggested skills section all produced correct output.
- Manual smoke test of `--no-llm` mode — fully offline keyword report produced.
- Missing input file → error message on stderr, exit code 1.
- LLM endpoint unreachable → automatic fallback to the local heuristic, exit
  code 0.

Package installs cleanly with `pip install -e .` and provides the
`resume-optimizer` command.

## Known gaps

- Keyword matching is token-overlap based; synonyms (e.g. "RN" vs "registered
  nurse") are not normalized beyond case/punctuation folding.
- The LLM prompt requests JSON output; malformed LLM responses degrade to an
  empty keyword list and the local fallback skills section.
- Only text (.txt) resume/job-description files are supported; no PDF/DOCX
  parsing.
- No configuration file; options are CLI flags only (environment variables not
  read).
