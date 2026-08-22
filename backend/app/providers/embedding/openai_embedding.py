from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.providers.embedding.base import EmbeddingProvider


class OpenAIEmbeddingProvider(EmbeddingProvider):
    """Alternate embedding backend. Demonstrates that swapping providers
    requires zero changes to ingestion/retrieval code -- only a config
    flag (`EMBEDDING_PROVIDER=openai`) and this class.
    """

    def __init__(self, api_key: str | None = None, model: str = "text-embedding-3-small", dimension: int = 1536):
        self.client = AsyncOpenAI(api_key=api_key or settings.openai_api_key)
        self.model = model
        self.dimension = dimension

    @retry(stop=stop_after_attempt(4), wait=wait_exponential(multiplier=1, min=1, max=20))
    async def _embed_batch(self, texts: list[str]) -> list[list[float]]:
        resp = await self.client.embeddings.create(model=self.model, input=texts)
        return [d.embedding for d in resp.data]

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        # OpenAI supports true batching, unlike the Gemini provider.
        results: list[list[float]] = []
        batch_size = 96
        for i in range(0, len(texts), batch_size):
            results.extend(await self._embed_batch(texts[i : i + batch_size]))
        return results

    async def embed_query(self, text: str) -> list[float]:
        return (await self._embed_batch([text]))[0]
