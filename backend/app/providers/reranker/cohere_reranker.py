import cohere
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.providers.reranker.base import Reranker, RerankResult


class CohereReranker(Reranker):
    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.client = cohere.AsyncClient(api_key=api_key or settings.cohere_api_key)
        self.model = model or settings.cohere_rerank_model

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=15))
    async def rerank(self, query: str, documents: list[str], top_n: int) -> list[RerankResult]:
        if not documents:
            return []
        response = await self.client.rerank(
            model=self.model,
            query=query,
            documents=documents,
            top_n=min(top_n, len(documents)),
        )
        return [
            RerankResult(index=r.index, relevance_score=r.relevance_score)
            for r in response.results
        ]


class NoOpReranker(Reranker):
    """Pass-through reranker (identity order, uniform scores). Used when
    `RERANKER_PROVIDER=none`, e.g. to save cost/latency in dev, or as a
    fallback if the rerank API is unavailable.
    """

    async def rerank(self, query: str, documents: list[str], top_n: int) -> list[RerankResult]:
        return [RerankResult(index=i, relevance_score=1.0) for i in range(min(top_n, len(documents)))]
