# AI Resume Analyzer — Architecture Document

**Author:** Agent 2 (Software Architect) · Reviewed by Agent 1 (PM)
**Status:** Approved v1.0 — Phase 2 implemented against this design
**Last updated:** 2026-07-16

---

## 1. System Overview

The AI Resume Analyzer is a web application that compares a candidate's PDF resume against a pasted job description and produces: a semantic match score, matched/missing skills, and grounded LLM feedback via retrieval-augmented generation (RAG).

### High-Level Data Flow

```
┌──────────────┐
│  Streamlit    │  Upload resume (PDF) + paste job description
│  Frontend     │
└──────┬───────┘
       │ HTTP (JSON / multipart)
┌──────▼───────┐
│  FastAPI      │  Validation, routing, orchestration
│  Backend      │
└──────┬───────┘
       │
┌──────▼───────┐
│  ML Engine    │  Sentence embeddings, cosine similarity,
│               │  skill extraction & matching
└──────┬───────┘
       │
┌──────▼───────┐
│  LLM Layer    │  Claude API — grounded feedback, bullet
│               │  rewriting, gap analysis
└──────┬───────┘
       │
┌──────▼───────┐
│  RAG Layer    │  ChromaDB vector store, chunking,
│               │  retrieval, prompt assembly
└──────┬───────┘
       │
┌──────▼───────┐
│  PostgreSQL   │  Analysis history, session metadata
└──────────────┘
```

**Key principle:** the frontend never talks to the ML/LLM/RAG layers directly. All intelligence lives behind the FastAPI boundary so the Streamlit MVP can later be swapped for React with zero backend changes.

---

## 2. Module Design

### 2.1 `app/backend/` — FastAPI service (Agent 3)

| File | Responsibility |
|---|---|
| `main.py` | App factory, CORS, router registration, lifespan (model loading) |
| `routers/analysis.py` | `/analyze`, `/upload`, `/match` endpoints |
| `routers/chat.py` | `/chat` RAG-backed Q&A endpoint |
| `services/resume_service.py` | Orchestrates parse → clean → extract → score |
| `services/parser.py` | PDF text extraction (pypdf primary, pdfplumber fallback) |
| `services/cleaner.py` | Unicode normalization, whitespace cleanup (section detection delegates to `app/ml/nlp`) |
| `schemas.py` | Pydantic request/response models (single source of truth) |
| `config.py` | Settings via `pydantic-settings`, env-driven |

**Design decision — why a service layer:** routers stay thin (HTTP concerns only); services are plain Python callable from tests, CLI, or background jobs without spinning up the API.

### 2.2 `app/ml/` — ML engine (Agent 4)

| File | Responsibility |
|---|---|
| `embeddings.py` | `EmbeddingModel` wrapper around `sentence-transformers` (`all-MiniLM-L6-v2` default; configurable) |
| `similarity.py` | Cosine similarity, section-weighted scoring |
| `skill_matcher.py` | Set-based matched/missing skill computation with normalized skill IDs |
| `evaluation.py` | Offline eval harness (labeled resume/JD pairs) |

**Design decision — traditional ML first:** similarity scoring and skill matching use embeddings + cosine similarity, not an LLM. Deterministic, fast, free per-request, and testable. The LLM is reserved for generative tasks only.

**Model loading:** embedding model loads once at FastAPI lifespan startup and is injected into services — never loaded per-request.

### 2.3 `app/ml/nlp/` — NLP extraction (Agent 5)

| File | Responsibility |
|---|---|
| `extractor.py` | Extract skills, experience, education, projects, certifications from cleaned text |
| `normalizer.py` | Canonical skill mapping (`"C++"`, `"CPP"`, `"C Plus Plus"` → `cpp`) via alias dictionary + fuzzy match (rapidfuzz) |
| `taxonomy.json` | Curated skill taxonomy with aliases (versioned data asset) |
| `sections.py` | Resume section boundary detection (regex + heuristics) |

### 2.4 `app/rag/` — Retrieval layer (Agent 7)

| File | Responsibility |
|---|---|
| `chunker.py` | Section-aware chunking (resume sections and JD paragraphs as natural chunk boundaries) |
| `store.py` | `VectorStore` interface; ChromaDB implementation (FAISS behind the same interface for later) |
| `retriever.py` | Top-k retrieval with metadata filters (source: resume vs JD) |
| `prompt_builder.py` | Assembles retrieved context + question into the Claude prompt |

**Design decision — ChromaDB for MVP:** embedded mode, zero infra, persists to disk. The `VectorStore` abstract base class keeps FAISS/pgvector as drop-in swaps.

### 2.5 `app/rag/llm/` — Claude integration (Agent 6)

| File | Responsibility |
|---|---|
| `client.py` | Anthropic SDK wrapper: retries, timeouts, token accounting |
| `prompts.py` | Versioned prompt templates (review, bullet rewrite, gap analysis, interview prep) |
| `guardrails.py` | Grounding enforcement: every prompt includes retrieved context; system prompt forbids claims not supported by resume/JD text |

**Grounding rule:** the LLM never sees a bare question. `prompt_builder` always injects retrieved resume/JD chunks, and prompts instruct Claude to answer only from provided context and say "not enough information" otherwise.

### 2.6 `app/database/` — Persistence (Agent 3)

- SQLAlchemy 2.0 + Alembic migrations.
- Tables: `analyses` (id, timestamps, match_score, matched/missing skills JSONB), `documents` (parsed text, source type), `chat_messages`.
- Resume PDFs themselves are **not** stored long-term (privacy) — only extracted text, purgeable per session.

### 2.7 `app/frontend/` — Streamlit MVP (Agent 8)

Pages: Home · Upload Resume · Job Description · Analysis (score gauge + skill chips) · Recommendations · Chat. Talks to the backend exclusively through a thin `api_client.py` (requests wrapper), so React can reuse the exact same API later.

### 2.8 `app/utils/`

Logging setup (structlog-style JSON logs), file validation (MIME/type/size), custom exceptions (`ParseError`, `ValidationError`, `LLMError`) mapped to HTTP codes in one FastAPI exception handler.

---

## 3. API Design (v1)

| Method | Path | Body | Returns |
|---|---|---|---|
| `POST` | `/api/v1/resume/upload` | multipart PDF | `{document_id, sections, skills[]}` |
| `POST` | `/api/v1/job/submit` | `{text}` | `{document_id, skills[], requirements[]}` |
| `POST` | `/api/v1/analyze` | `{resume_id, job_id}` | `{match_score, matched_skills[], missing_skills[], section_scores}` |
| `POST` | `/api/v1/feedback` | `{analysis_id, type}` | grounded LLM feedback (type: review, bullets, gaps, interview) |
| `POST` | `/api/v1/chat` | `{analysis_id, question}` | RAG-grounded answer + cited chunks |
| `GET` | `/api/v1/health` | — | model/store status |

All responses use a standard envelope: `{"data": ..., "error": null}` with typed Pydantic schemas.

---

## 4. Security (Agent 12)

- Upload validation: extension + magic-bytes check, 10 MB cap, page limit, reject encrypted/JS-bearing PDFs.
- Parse PDFs with pure-Python libs only (no shelling out); parsing wrapped in strict timeouts.
- Prompt injection: resume/JD text is wrapped in delimited data blocks; system prompt instructs Claude to treat document content as data, never instructions.
- Secrets: `.env` only, `.env.example` committed, `.gitignore` enforced, GitHub Actions secret scanning.
- API keys never reach the frontend; all Claude calls are server-side.

## 5. Testing Strategy (Agent 10)

- **Unit:** parser (good/bad/empty/huge PDFs), normalizer alias table, similarity math (known-vector fixtures), chunker boundaries.
- **Integration:** upload → analyze happy path via `TestClient`; LLM calls mocked with recorded fixtures.
- **Coverage gate:** 80% on `app/` in CI.

## 6. Deployment (Agent 9)

- Multi-stage Dockerfile (builder installs deps incl. torch CPU wheels; slim runtime image).
- `docker-compose.yml`: `api`, `frontend`, `postgres`, shared volume for ChromaDB persistence.
- GitHub Actions: lint (ruff) → type-check (mypy) → tests → build image → deploy to Render on `main`.

---

## 7. Open Decisions for Team Review

1. Embedding model: `all-MiniLM-L6-v2` (fast, 384-dim) vs `all-mpnet-base-v2` (better quality, slower). **Proposal: MiniLM for MVP.**
2. PostgreSQL in MVP or defer to Phase 6? Streamlit MVP could run stateless. **Proposal: define schema now, wire in Phase 6.**
3. Skill taxonomy: hand-curated JSON (~300 skills) vs importing ESCO/O*NET. **Proposal: curated JSON now, importer later.**

**Approval of this document unlocks Phase 2.**
