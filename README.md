# Gov-Transparency-RAG

**Government & Judicial Transparency Intelligence Platform**

A production-shaped retrieval-augmented generation system for searching and
asking questions about publicly available federal court records, built to
demonstrate real information-retrieval engineering — not a "PDF chatbot."

Every answer is grounded strictly in retrieved evidence, cited inline
(`[1]`, `[2,3]`), and fully inspectable: you can see exactly which chunks
were retrieved, their vector/BM25/rerank scores, and which ones the model
actually cited.

## Architecture

```
                          ┌─────────────┐
                          │   React     │  Chat · Document Search
                          │   Frontend  │  Admin Ingestion · Metrics
                          └──────┬──────┘
                                 │ REST (FastAPI)
                          ┌──────▼──────┐
              ┌───────────┤   FastAPI   ├───────────┐
              │           │   Backend   │           │
              │           └──────┬──────┘           │
       ┌──────▼──────┐    ┌──────▼──────┐    ┌───────▼──────┐
       │  PostgreSQL │    │    Redis    │    │   Pinecone   │
       │  metadata,  │    │  caching,   │    │   vector     │
       │  chunks,    │    │  BM25 idx,  │    │   store      │
       │  chat logs  │    │  rate limit │    │              │
       └─────────────┘    └─────────────┘    └──────────────┘

  Ingestion pipeline: CourtListener → extract → normalize → chunk →
  embed → store (Postgres + Pinecone), orchestrated via FastAPI
  BackgroundTasks or Celery.

  Query pipeline: embed query → hybrid retrieve (vector ⊕ BM25) →
  Cohere rerank → grounded generation with enforced citations.
```

### Swappable providers

Embedding, reranking, and generation are all defined as abstract
interfaces (`EmbeddingProvider`, `Reranker`, `LLMProvider`) with multiple
concrete implementations selected purely by config:

| Interface | Implementations | Config |
|---|---|---|
| `EmbeddingProvider` | Gemini, OpenAI, local (sentence-transformers) | `EMBEDDING_PROVIDER` |
| `Reranker` | Cohere, no-op | `RERANKER_PROVIDER` |
| `LLMProvider` | Gemini, Anthropic, OpenAI | `LLM_PROVIDER` |

No call site in ingestion or retrieval imports a concrete provider —
everything goes through `get_embedding_provider()` / `get_reranker()` /
`get_llm_provider()`.

## What makes this not a "PDF chatbot"

- **Structure-aware chunking** — paragraph-boundary + legal section-header
  detection, token-budgeted packing with overlap, not naive fixed-size
  splitting.
- **Legal-text normalization** — dehyphenation, page-artifact stripping,
  soft-wrap rejoining tuned for court-opinion PDFs.
- **True hybrid retrieval** — dense (Pinecone) ⊕ sparse (BM25) with
  normalized score fusion, not vector search alone.
- **Reranking** as a distinct precision stage after broad recall.
- **Enforced citation grounding** — the system prompt requires every claim
  to cite a source index; responses with zero citations are flagged
  `is_low_confidence` rather than silently trusted.
- **Full evidence inspection** — every chat turn persists per-chunk
  vector/BM25/rerank scores and which sources the model actually cited,
  retrievable via `/chat/turns/{id}/evidence`.
- **Document search independent of chat** — browse/filter the corpus
  directly without going through Q&A.
- **Observability** — per-stage latency (retrieval/rerank/generation),
  cache hit rate, low-confidence rate, exposed via `/metrics/summary`.

## Quick start

```bash
cp backend/.env.example backend/.env
# fill in GEMINI_API_KEY, COHERE_API_KEY, PINECONE_API_KEY, COURTLISTENER_API_TOKEN

docker compose up --build
```

- Backend: http://localhost:8000/api/docs
- Frontend: http://localhost:5173

Create an admin account to use the ingestion pipeline:

```bash
docker compose exec backend python scripts/create_admin_user.py admin@example.com "a-strong-password"
```

Then log in via `POST /api/v1/auth/token` (OAuth2 password flow) to get a
bearer token, and kick off an ingestion run:

```bash
curl -X POST http://localhost:8000/api/v1/admin/ingestion-jobs \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"court": "ca9", "max_results": 50}'
```

## Local development (without Docker)

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

## Testing

```bash
# Backend (30 tests: normalization, chunking, provider interfaces,
# citation extraction, API wiring)
cd backend && pytest --cov=app

# Frontend (citation parsing logic, type-check, build)
cd frontend && npm run test && npx tsc -b && npm run build
```

## CI/CD

`.github/workflows/ci.yml` runs on every push/PR: backend lint (ruff) +
pytest against real Postgres/Redis service containers, frontend
typecheck + lint + vitest + build, then a Docker image build for both
services as a final smoke test.

## Project layout

```
backend/
  app/
    api/routes/        # chat, documents, admin, auth, metrics
    core/               # config, rate limiting
    providers/          # embedding/, reranker/, llm/ — interfaces + impls + factories
    ingestion/           # collectors/, extract.py, normalize.py, chunker.py, pipeline.py
    services/            # retrieval.py, generation.py, cache.py, vector_store.py, bm25_index.py
    models/               # SQLAlchemy: Document, DocumentChunk, ChatSession/Turn, User, IngestionJob
    schemas/              # Pydantic request/response models
    tasks/                # Celery app + ingestion task (alternative to BackgroundTasks)
  alembic/                # migrations
  tests/                  # pytest suite
frontend/
  src/
    pages/                # ChatPage, DocumentSearchPage, DocumentDetailPage, AdminIngestionPage, MetricsPage
    components/chat/      # AnswerText (inline citations), SourceCard, ChatInput, ChatMessageItem
    components/layout/    # AppShell
    lib/                  # apiClient, api.ts
    types/                # api.ts — mirrors backend Pydantic schemas
```

## Known scope boundaries

- Ingestion currently targets CourtListener (federal court opinions);
  the `DocumentSourceType` enum and collector interface are structured to
  add statutes/regulations/agency reports later without a schema change.
- Celery is wired but ingestion defaults to FastAPI `BackgroundTasks` for
  simplicity; switch `admin.py`'s dispatch to `ingest_job_task.delay(...)`
  for high-volume production ingestion.
- Auth is JWT/password-based with a single `ADMIN` role gate; no
  self-registration by design (ingestion is a privileged operation).
