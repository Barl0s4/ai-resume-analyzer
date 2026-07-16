# Roadmap & Sprint Plan

**Owner:** Agent 1 (Product Manager)
**Cadence:** 1-week sprints, one phase per sprint (Phases 2–3 combined where noted).

---

## MVP Definition

A user can upload a PDF resume, paste a job description, and receive: (1) a semantic match score, (2) matched and missing skills, (3) one grounded Claude-generated resume review — through a working Streamlit UI backed by FastAPI. Everything else (RAG chat, charts, deployment) is post-MVP polish.

**Explicitly out of scope for MVP (scope-creep guard):** user accounts, multiple resume versions, DOCX support, React frontend, resume ranking across candidates, classification models.

---

## Milestones

| # | Milestone | Phase | Exit Criteria | Owners |
|---|---|---|---|---|
| M0 | Architecture approved | 1 | ARCHITECTURE.md reviewed & signed off | 1, 2 |
| M1 | Resume ingestion works | 2 | PDF → clean sectioned text; bad-PDF tests pass | 3, 5, 10 |
| M2 | Scoring engine works | 3 | Match score + matched/missing skills via API | 4, 5, 3 |
| M3 | **MVP complete** | 4 | Grounded Claude review end-to-end in Streamlit | 6, 8 |
| M4 | RAG chat live | 5 | Cited, retrieval-grounded answers in Chat page | 7, 6 |
| M5 | UI polished | 6 | Charts, gauges, progress states; PM design review | 8 |
| M6 | Deployed | 7 | Live on Render, CI green, README quickstart works | 9, 11 |

---

## Sprint Breakdown

### Sprint 1 — Phase 1: Foundation (complete)
- [x] Folder structure & repo scaffold — Agent 2
- [x] ARCHITECTURE.md — Agent 2
- [x] ROADMAP.md — Agent 1
- [x] GitHub repo created, branch protection on `main` — Agent 9
- [x] `.pre-commit` with ruff + mypy — Agent 9
- [x] CONTRIBUTING.md — Agent 11

### Sprint 2 — Phase 2: Ingestion (complete)
- [x] Upload endpoint + file validation — Agent 3, 12
- [x] PDF parsing with fallback chain + timeout — Agent 3
- [x] Text cleaning + section detection — Agent 5
- [x] Unit tests: valid / corrupt / empty / 50-page PDFs — Agent 10

### Sprint 3 — Phase 3: Scoring (next)
- Skill taxonomy v1 (taxonomy.json, ~300 skills w/ aliases) — Agent 5
- Embedding wrapper + startup model loading — Agent 4
- Cosine similarity + section-weighted score — Agent 4
- `/analyze` endpoint + schemas — Agent 3
- Known-vector similarity tests — Agent 10

### Sprint 4 — Phase 4: Claude Integration (MVP ship)
- Anthropic client wrapper (retry, timeout) — Agent 6
- Prompt templates: review, bullets, gaps — Agent 6
- Grounding guardrails + injection defenses — Agent 6, 12
- Streamlit pages: Upload, JD, Analysis, Recommendations — Agent 8
- **MVP demo & review** — Agent 1

### Sprint 5 — Phase 5: RAG
- Chunker + ChromaDB store + retriever — Agent 7
- Prompt assembly with cited chunks — Agent 7
- Chat page — Agent 8
- Retrieval quality spot-checks — Agent 10

### Sprint 6 — Phase 6: Polish
- Score gauge, skill chips, radar chart — Agent 8
- Loading/progress states, error toasts — Agent 8
- PostgreSQL wiring + Alembic migrations — Agent 3
- API docs + user guide — Agent 11

### Sprint 7 — Phase 7: Ship
- Dockerfile + compose — Agent 9
- GitHub Actions CI/CD → Render — Agent 9
- Production README, install & deploy guides — Agent 11
- Security review checklist sign-off — Agent 12

---

## Working Agreements

- No feature merges without tests (Agent 10 reviews).
- Every PR maps to a roadmap task; anything else needs PM approval first.
- Prompt templates are versioned files, changed via PR like code.
- Weekly demo at sprint end; roadmap re-prioritized after each demo.
