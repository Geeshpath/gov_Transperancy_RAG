from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class RerankResult:
    index: int  # index into the original `documents` list passed in
    relevance_score: float


class Reranker(ABC):
    """Reorders a candidate document list by relevance to a query.

    Sits after hybrid retrieval (vector + BM25) and before the LLM
    generation step, trimming a broad recall set down to a precise,
    ranked context window.
    """

    @abstractmethod
    async def rerank(self, query: str, documents: list[str], top_n: int) -> list[RerankResult]:
        raise NotImplementedError
