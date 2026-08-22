import pytest

from app.providers.embedding.base import EmbeddingProvider
from app.providers.llm.base import LLMProvider
from app.providers.reranker.base import Reranker, RerankResult
from app.providers.reranker.cohere_reranker import NoOpReranker


def test_embedding_provider_is_abstract():
    with pytest.raises(TypeError):
        EmbeddingProvider()  # type: ignore[abstract]


def test_llm_provider_is_abstract():
    with pytest.raises(TypeError):
        LLMProvider()  # type: ignore[abstract]


def test_reranker_is_abstract():
    with pytest.raises(TypeError):
        Reranker()  # type: ignore[abstract]


@pytest.mark.anyio
async def test_noop_reranker_preserves_order():
    reranker = NoOpReranker()
    results = await reranker.rerank("query", ["doc a", "doc b", "doc c"], top_n=2)
    assert len(results) == 2
    assert results[0].index == 0
    assert results[1].index == 1
    assert all(isinstance(r, RerankResult) for r in results)


@pytest.mark.anyio
async def test_noop_reranker_handles_empty_documents():
    reranker = NoOpReranker()
    results = await reranker.rerank("query", [], top_n=5)
    assert results == []


@pytest.mark.anyio
async def test_noop_reranker_top_n_larger_than_documents():
    reranker = NoOpReranker()
    results = await reranker.rerank("query", ["only one doc"], top_n=5)
    assert len(results) == 1
