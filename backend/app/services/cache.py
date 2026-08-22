"""
Redis-backed caching for RAG query results.

Court-opinion RAG answers are expensive (embedding + vector query + rerank
+ LLM generation, several hundred ms to a few seconds). Since the corpus
only changes via admin ingestion (not per-request), identical questions
against an unchanged corpus can be served from cache. Cache keys include
a corpus version so ingesting new documents naturally invalidates stale
answers without needing to enumerate and delete old keys.
"""
import hashlib
import json

from app.core.config import settings
from app.db.redis_client import get_redis

_CORPUS_VERSION_KEY = "corpus:version"


async def get_corpus_version() -> int:
    redis = get_redis()
    version = await redis.get(_CORPUS_VERSION_KEY)
    return int(version) if version else 0


async def bump_corpus_version() -> None:
    """Called after any successful ingestion to invalidate cached answers
    that may now be answerable differently (or answerable at all).
    """
    redis = get_redis()
    await redis.incr(_CORPUS_VERSION_KEY)


def _cache_key(question: str, court_filter: str | None, corpus_version: int) -> str:
    raw = f"{question.strip().lower()}|{court_filter or ''}|v{corpus_version}"
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return f"rag:answer:{digest}"


async def get_cached_answer(question: str, court_filter: str | None) -> dict | None:
    redis = get_redis()
    version = await get_corpus_version()
    key = _cache_key(question, court_filter, version)
    cached = await redis.get(key)
    return json.loads(cached) if cached else None


async def set_cached_answer(question: str, court_filter: str | None, payload: dict) -> None:
    redis = get_redis()
    version = await get_corpus_version()
    key = _cache_key(question, court_filter, version)
    await redis.set(key, json.dumps(payload), ex=settings.cache_ttl_seconds)
