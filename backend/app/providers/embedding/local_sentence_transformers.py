import asyncio

from app.providers.embedding.base import EmbeddingProvider


class LocalEmbeddingProvider(EmbeddingProvider):
    """Offline embedding provider using sentence-transformers.

    Useful for local development/testing without burning API quota.
    Requires `pip install sentence-transformers` (not in the default
    requirements.txt since it pulls in torch -- add it if you use this
    provider).
    """

    def __init__(self, model_name: str = "sentence-transformers/all-mpnet-base-v2", dimension: int = 768):
        from sentence_transformers import SentenceTransformer  # local import: heavy, optional dep

        self._model = SentenceTransformer(model_name)
        self.dimension = dimension

    def _encode(self, texts: list[str]) -> list[list[float]]:
        return self._model.encode(texts, convert_to_numpy=True).tolist()

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return await asyncio.to_thread(self._encode, texts)

    async def embed_query(self, text: str) -> list[float]:
        return (await asyncio.to_thread(self._encode, [text]))[0]
