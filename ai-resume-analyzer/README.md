# AI Resume Analyzer

Compare a PDF resume against a job description: semantic match score, matched/missing skills, and grounded AI feedback powered by Claude + RAG.

## Features (planned)
- PDF resume upload & parsing
- Semantic similarity scoring (Sentence Transformers)
- Skill extraction, normalization & gap analysis
- Grounded resume feedback via Claude (no hallucinated claims)
- RAG-backed Q&A about your resume vs. the job description
- FastAPI backend · Streamlit frontend · Docker · Render deployment

## Project Status
🚧 **Phase 1 — Architecture & planning.** See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) and [`docs/ROADMAP.md`](docs/ROADMAP.md).

## Structure
```
ai-resume-analyzer/
  app/
    frontend/    # Streamlit UI
    backend/     # FastAPI service
    ml/          # Embeddings, similarity, NLP extraction
    rag/         # Chunking, vector store, LLM integration
    database/    # SQLAlchemy models & migrations
    utils/       # Logging, validation, exceptions
  data/          # Skill taxonomy, fixtures (no user data committed)
  models/        # Cached embedding models (gitignored)
  tests/
  docs/
```

## Quickstart (dev)
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your ANTHROPIC_API_KEY
uvicorn app.backend.main:app --reload      # coming in Phase 2
streamlit run app/frontend/Home.py          # coming in Phase 4
```

## Tech Stack
Python 3.12 · FastAPI · Streamlit · Sentence Transformers · scikit-learn · PyTorch · ChromaDB · LangChain · PostgreSQL · Docker · GitHub Actions · Render
