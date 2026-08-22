from functools import lru_cache

from app.core.config import settings
from app.providers.reranker.base import Reranker


@lru_cache
def get_reranker() -> Reranker:
    if settings.reranker_provider == "cohere":
        from app.providers.reranker.cohere_reranker import CohereReranker

        return CohereReranker()
    if settings.reranker_provider == "none":
        from app.providers.reranker.cohere_reranker import NoOpReranker

        return NoOpReranker()
    raise ValueError(f"Unknown reranker provider: {settings.reranker_provider}")
