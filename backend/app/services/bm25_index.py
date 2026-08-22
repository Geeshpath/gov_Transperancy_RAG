"""
In-process BM25 keyword index over document chunks, used as the keyword
side of hybrid retrieval alongside Pinecone's vector search.

For a portfolio-scale corpus (thousands to low-tens-of-thousands of
chunks) an in-memory rank_bm25 index rebuilt periodically is simpler and
faster to reason about than standing up Elasticsearch/OpenSearch, while
still demonstrating real hybrid (sparse+dense) retrieval. The index is
cached in Redis as a pickled blob so it survives process restarts without
re-tokenizing the whole corpus, and is rebuilt whenever ingestion adds
new chunks (see `invalidate`).
"""
import pickle
from dataclasses import dataclass

import redis.asyncio as redis_async
from rank_bm25 import BM25Okapi
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.document import DocumentChunk

_REDIS_KEY = "bm25:index:v1"
_REDIS_KEY_IDS = "bm25:chunk_ids:v1"


def _get_binary_redis() -> redis_async.Redis:
    """A raw-bytes Redis client, separate from the decode_responses=True
    client used elsewhere -- pickled blobs must round-trip as bytes, not
    UTF-8-decoded strings.
    """
    return redis_async.from_url(settings.redis_url, decode_responses=False)


@dataclass
class BM25Match:
    chunk_id: str
    score: float


def _tokenize(text: str) -> list[str]:
    return text.lower().split()


class BM25Index:
    def __init__(self, bm25: BM25Okapi, chunk_ids: list[str]):
        self._bm25 = bm25
        self._chunk_ids = chunk_ids

    def query(self, text: str, top_k: int) -> list[BM25Match]:
        scores = self._bm25.get_scores(_tokenize(text))
        ranked = sorted(zip(self._chunk_ids, scores, strict=True), key=lambda x: x[1], reverse=True)
        return [BM25Match(chunk_id=cid, score=float(s)) for cid, s in ranked[:top_k] if s > 0]


async def build_bm25_index(db: AsyncSession) -> BM25Index:
    result = await db.execute(select(DocumentChunk.id, DocumentChunk.text))
    rows = result.all()
    chunk_ids = [str(r.id) for r in rows]
    corpus = [_tokenize(r.text) for r in rows]
    bm25 = BM25Okapi(corpus) if corpus else BM25Okapi([[""]])

    redis = _get_binary_redis()
    await redis.set(_REDIS_KEY, pickle.dumps(bm25), ex=60 * 60 * 6)
    await redis.set(_REDIS_KEY_IDS, pickle.dumps(chunk_ids), ex=60 * 60 * 6)

    return BM25Index(bm25, chunk_ids)


async def load_bm25_index(db: AsyncSession) -> BM25Index:
    """Load from Redis cache if present, otherwise rebuild from Postgres."""
    redis = _get_binary_redis()
    cached_bm25 = await redis.get(_REDIS_KEY)
    cached_ids = await redis.get(_REDIS_KEY_IDS)
    if cached_bm25 and cached_ids:
        return BM25Index(pickle.loads(cached_bm25), pickle.loads(cached_ids))
    return await build_bm25_index(db)


async def invalidate_bm25_index() -> None:
    redis = _get_binary_redis()
    await redis.delete(_REDIS_KEY, _REDIS_KEY_IDS)
