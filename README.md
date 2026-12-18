# Resume Keyword Optimizer

A small, local-first Python CLI that helps job seekers tailor resumes to job
descriptions by finding missing keywords and suggesting a skills-section
rewrite. It talks to any OpenAI-compatible endpoint and defaults to a local
Ollama instance, so no resume is ever uploaded, no account is needed, and no
API key is required.

Built by **Asdale Dynamics, LLC** — beginner-friendly AI education and
practical local-first tools.

## Who this is for

Job seekers — especially career changers and healthcare workers — who apply to
jobs online and keep getting screened out by applicant tracking systems (ATS)
because their resumes lack the exact keywords from the job description.

## Usage

Install from the project folder:

```bash
pip install -e .
```

Run against a resume and a job description using the default local Ollama
endpoint (`http://localhost:11434/v1`, model `llama3`):

```bash
resume-optimizer resume.txt job_description.txt
```

Use a different model or endpoint:

```bash
resume-optimizer resume.txt job_description.txt --model llama3.2 --base-url http://localhost:11434/v1 --timeout 60
```

Run fully offline with the local heuristic (no network, no LLM, no keys):

```bash
resume-optimizer resume.txt job_description.txt --no-llm --format json
```

Write JSON output to a file:

```bash
resume-optimizer resume.txt job_description.txt --format json --out result.json
```

See all options:

```bash
resume-optimizer --help
```

### Example output

```
Resume Keyword Optimizer
==========================

Missing keywords:
  - ventilator management
  - hemodynamic monitoring

Matched keywords:
  - patient care

Suggested skills section:
Skills: ventilator management, hemodynamic monitoring. Experienced applying
these capabilities in clinical and team-based settings.
```

If the LLM endpoint is unreachable, the CLI automatically falls back to the
local heuristic so you still get keyword results without network access.

## How it works

1. Reads your resume file and a job description file.
2. Asks the LLM endpoint (default Ollama) to extract keywords from the job
   description and suggest a skills section.
3. Compares those keywords against your resume locally and reports which are
   missing and which are matched.
4. Prints a text report, or JSON with `--format json`.

The comparison is local and deterministic; only the keyword extraction step
calls the LLM. With `--no-llm` the entire run is local.

## Tests

Run the test suite offline with pytest:

```bash
python -m pytest
```

or

```bash
pytest
```

All tests use mocked endpoints or the local heuristic — no network and no API
keys are required.

## Local-first by design

- Default endpoint is local Ollama; nothing is sent to a cloud service unless
  you configure `--base-url` to point elsewhere.
- Resumes and job descriptions are read from local files only.
- `--no-llm` runs entirely offline.

## Disclaimer

This tool provides general resume and job-application assistance for education
and information purposes only. It is not medical advice and is not a substitute
for professional guidance.

## License

MIT. Copyright (c) 2026 Asdale Dynamics, LLC. See LICENSE.

Credit: Asdale Dynamics, LLC (Indiana, formed October 2026). Dylan Asdale is a
registered nurse turned AI author and founder of Asdale Dynamics, LLC. His book
_The Massive AI Manual_ and hub site dylanasdale.github.io explain AI "like a
friend would": plain English, step by step, never condescending.
