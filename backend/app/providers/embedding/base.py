"""
EmbeddingProvider interface.

Any embedding backend (Gemini, OpenAI, a local sentence-transformers model,
etc.) implements this ABC. The rest of the application (ingestion pipeline,
retrieval service) depends only on this interface, never on a concrete
provider class -- see `app.providers.embedding.factory.get_embedding_provider`.
"""
from abc import ABC, abstractmethod


class EmbeddingProvider(ABC):
    """Turns text into dense vector embeddings."""

    #: Dimensionality of vectors this provider returns. Must match the
    #: Pinecone index dimension configured in settings.
    dimension: int

    @abstractmethod
    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of document chunks (indexing-time embedding)."""
        raise NotImplementedError

    @abstractmethod
    async def embed_query(self, text: str) -> list[float]:
        """Embed a single user query (query-time embedding).

        Kept separate from embed_documents because several providers
        (Gemini included) use different task types / prefixes for queries
        vs. documents, which measurably improves retrieval quality.
        """
        raise NotImplementedError
