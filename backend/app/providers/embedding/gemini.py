import asyncio

import google.generativeai as genai
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.providers.embedding.base import EmbeddingProvider


class GeminiEmbeddingProvider(EmbeddingProvider):
    """Embedding provider backed by Google's Gemini embedding API.

    Google's SDK is synchronous, so calls are pushed to a thread via
    `asyncio.to_thread` to keep the FastAPI event loop non-blocking.
    """

    def __init__(self, api_key: str | None = None, model: str | None = None, dimension: int = 768):
        genai.configure(api_key=api_key or settings.gemini_api_key)
        self.model = model or settings.gemini_embedding_model
        self.dimension = dimension

    @retry(stop=stop_after_attempt(4), wait=wait_exponential(multiplier=1, min=1, max=20))
    def _embed_sync(self, text: str, task_type: str) -> list[float]:
        result = genai.embed_content(
            model=self.model,
            content=text,
            task_type=task_type,
            output_dimensionality=self.dimension,
        )
        return result["embedding"]

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        # Gemini's embed_content is single-text; fan out concurrently in
        # small batches to respect provider rate limits.
        semaphore = asyncio.Semaphore(8)

        async def _one(t: str) -> list[float]:
            async with semaphore:
                return await asyncio.to_thread(self._embed_sync, t, "RETRIEVAL_DOCUMENT")

        return await asyncio.gather(*[_one(t) for t in texts])

    async def embed_query(self, text: str) -> list[float]:
        return await asyncio.to_thread(self._embed_sync, text, "RETRIEVAL_QUERY")
