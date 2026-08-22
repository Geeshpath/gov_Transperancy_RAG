from functools import lru_cache

from app.core.config import settings
from app.providers.embedding.base import EmbeddingProvider


@lru_cache
def get_embedding_provider() -> EmbeddingProvider:
    """Returns the configured EmbeddingProvider singleton.

    Selection is driven entirely by `settings.embedding_provider`. Adding a
    new backend means: implement EmbeddingProvider, add one elif branch.
    Nothing else in the codebase needs to change.
    """
    if settings.embedding_provider == "gemini":
        from app.providers.embedding.gemini import GeminiEmbeddingProvider

        return GeminiEmbeddingProvider(dimension=settings.vector_dimension)
    if settings.embedding_provider == "openai":
        from app.providers.embedding.openai_embedding import OpenAIEmbeddingProvider

        return OpenAIEmbeddingProvider(dimension=settings.vector_dimension)
    if settings.embedding_provider == "local":
        from app.providers.embedding.local_sentence_transformers import (
            LocalEmbeddingProvider,
        )

        return LocalEmbeddingProvider(dimension=settings.vector_dimension)

    raise ValueError(f"Unknown embedding provider: {settings.embedding_provider}")
