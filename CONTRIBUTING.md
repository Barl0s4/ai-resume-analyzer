# Contributing

Thanks for contributing to the AI Resume Analyzer. This guide keeps the team
(and its twelve agents) rowing in the same direction. Read
[`ARCHITECTURE.md`](ai-resume-analyzer/docs/ARCHITECTURE.md) and
[`ROADMAP.md`](ai-resume-analyzer/docs/ROADMAP.md) first — they are the source
of truth for module layout and scope (the copies in `docs/` are canonical).

## Dev setup

```bash
cd ai-resume-analyzer
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # add your ANTHROPIC_API_KEY
cd .. && pre-commit install   # the hook config lives at the repo root
```

## Workflow

1. Every PR maps to a roadmap task. Anything else needs PM (Agent 1) approval
   first — see the scope-creep guard in `ROADMAP.md`.
2. Branch from `main`: `phase-<n>` for sprint work, `fix/<slug>` for bugfixes.
3. Commit by feature with clear, imperative messages
   (`Add PDF parser with pdfplumber fallback`, not `updates`).
4. Open a PR against `main`; `main` is protected — no direct pushes.

## Code standards

- **Layout:** follow `ARCHITECTURE.md` §2 exactly. Routers stay thin (HTTP
  concerns only); all logic lives in services or the ML/RAG layers.
- **Style:** PEP 8, full type hints, small reusable functions. `ruff`
  (lint + format) and `mypy` run via pre-commit and must pass.
- **Schemas:** all request/response models live in `app/backend/schemas.py`;
  every response uses the `{"data": ..., "error": null}` envelope.
- **Security:** never commit secrets, user resumes, or model weights.
  `.env` stays local; validate all uploads (see `ARCHITECTURE.md` §4).
- **Prompts:** prompt templates are versioned files, changed via PR like code.

## Tests

- No feature merges without tests (Agent 10 reviews).
- Run from `ai-resume-analyzer/`: `pytest --cov=app --cov-fail-under=80`
  (the 80% gate is enforced in CI from Phase 7; run it locally until then).
- LLM calls are always mocked in tests — never hit the Claude API in CI.
