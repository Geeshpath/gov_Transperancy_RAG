"""
Hybrid retrieval: fuses Pinecone dense/vector search with an in-process
BM25 keyword search, then hands the fused candidate set to a reranker for
final precision ordering. This is the core IR logic of the platform.

Fusion strategy: normalized score blending (not naive RRF) so the
`hybrid_alpha` config knob has an intuitive meaning -- 1.0 = pure vector,
0.0 = pure keyword.
"""
import time
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.document import Document, DocumentChunk
from app.providers.embedding.factory import get_embedding_provider
from app.providers.reranker.factory import get_reranker
from app.services.bm25_index import load_bm25_index
from app.services.vector_store import VectorStore


@dataclass
class RetrievedChunk:
    chunk_id: str
    document_id: str
    text: str
    case_name: str | None
    court: str | None
    citation: str | None
    section_heading: str | None
    source_url: str | None
    vector_score: float | None = None
    bm25_score: float | None = None
    fused_score: float | None = None
    rerank_score: float | None = None


@dataclass
class RetrievalResult:
    chunks: list[RetrievedChunk]
    timings_ms: dict[str, float] = field(default_factory=dict)


def _min_max_normalize(scores: dict[str, float]) -> dict[str, float]:
    if not scores:
        return {}
    values = list(scores.values())
    lo, hi = min(values), max(values)
    if hi - lo < 1e-9:
        return {k: 1.0 for k in scores}
    return {k: (v - lo) / (hi - lo) for k, v in scores.items()}


async def hybrid_retrieve(
    db: AsyncSession,
    query: str,
    top_k_final: int | None = None,
    court_filter: str | None = None,
) -> RetrievalResult:
    top_k_final = top_k_final or settings.retrieval_top_k_final
    timings: dict[str, float] = {}

    # --- Dense (vector) retrieval ---
    t0 = time.perf_counter()
    embedder = get_embedding_provider()
    query_embedding = await embedder.embed_query(query)

    vector_store = VectorStore()
    pinecone_filter = {"court": court_filter} if court_filter else None
    vector_matches = vector_store.query(
        query_embedding, top_k=settings.retrieval_top_k_vector, filter=pinecone_filter
    )
    timings["vector_ms"] = (time.perf_counter() - t0) * 1000

    # --- Sparse (BM25 keyword) retrieval ---
    t0 = time.perf_counter()
    bm25_index = await load_bm25_index(db)
    bm25_matches = bm25_index.query(query, top_k=settings.retrieval_top_k_bm25)
    timings["bm25_ms"] = (time.perf_counter() - t0) * 1000

    # --- Fuse ---
    # Pinecone vector IDs are "{document_id}:{chunk_index}"; chunk lookup
    # below resolves these to real chunk UUIDs via a metadata pass-through.
    bm25_scores = {m.chunk_id: m.score for m in bm25_matches}

    # We need a single key space. Vector matches carry the Pinecone vector
    # id (document_id:chunk_index); we resolve to chunk rows by that
    # composite key via document_id + chunk_index, joined below.
    candidate_pinecone_ids = {m.vector_id for m in vector_matches}
    candidate_chunk_ids = set(bm25_scores.keys())

    # Fetch chunk rows for both candidate sets in one query.
    stmt = (
        select(DocumentChunk, Document)
        .join(Document, DocumentChunk.document_id == Document.id)
        .where(
            (DocumentChunk.pinecone_vector_id.in_(candidate_pinecone_ids))
            | (DocumentChunk.id.in_(candidate_chunk_ids) if candidate_chunk_ids else False)
        )
    )
    rows = (await db.execute(stmt)).all()

    vector_score_by_chunk_id = {}
    for m in vector_matches:
        vector_score_by_chunk_id[m.vector_id] = m.score  # keyed by pinecone_vector_id for now

    chunk_lookup: dict[str, RetrievedChunk] = {}
    raw_vector_by_id: dict[str, float] = {}
    raw_bm25_by_id: dict[str, float] = {}

    for chunk, document in rows:
        cid = str(chunk.id)
        chunk_lookup[cid] = RetrievedChunk(
            chunk_id=cid,
            document_id=str(document.id),
            text=chunk.text,
            case_name=document.case_name,
            court=document.court,
            citation=document.citation,
            section_heading=chunk.section_heading,
            source_url=document.source_url,
        )
        if chunk.pinecone_vector_id in vector_score_by_chunk_id:
            raw_vector_by_id[cid] = vector_score_by_chunk_id[chunk.pinecone_vector_id]
        if cid in bm25_scores:
            raw_bm25_by_id[cid] = bm25_scores[cid]

    norm_vector = _min_max_normalize(raw_vector_by_id)
    norm_bm25 = _min_max_normalize(raw_bm25_by_id)

    alpha = settings.hybrid_alpha
    all_ids = set(norm_vector) | set(norm_bm25)
    for cid in all_ids:
        rc = chunk_lookup[cid]
        rc.vector_score = raw_vector_by_id.get(cid)
        rc.bm25_score = raw_bm25_by_id.get(cid)
        rc.fused_score = alpha * norm_vector.get(cid, 0.0) + (1 - alpha) * norm_bm25.get(cid, 0.0)

    fused_ranked = sorted((chunk_lookup[cid] for cid in all_ids), key=lambda c: c.fused_score, reverse=True)
    # Widen the candidate pool a bit beyond top_k_final before reranking,
    # since the reranker often reorders significantly.
    candidates = fused_ranked[: max(top_k_final * 3, 15)]

    # --- Rerank ---
    t0 = time.perf_counter()
    reranker = get_reranker()
    rerank_results = await reranker.rerank(
        query=query, documents=[c.text for c in candidates], top_n=top_k_final
    )
    timings["rerank_ms"] = (time.perf_counter() - t0) * 1000

    final: list[RetrievedChunk] = []
    for r in rerank_results:
        chunk = candidates[r.index]
        chunk.rerank_score = r.relevance_score
        final.append(chunk)

    return RetrievalResult(chunks=final, timings_ms=timings)
