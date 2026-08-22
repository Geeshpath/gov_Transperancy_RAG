"""
Thin wrapper around the Pinecone client. Isolated behind this module so
that (a) the rest of the app never imports the pinecone SDK directly, and
(b) it stays swappable for a different vector DB later without touching
ingestion/retrieval call sites.
"""
from dataclasses import dataclass

from pinecone import Pinecone, ServerlessSpec

from app.core.config import settings


@dataclass
class VectorMatch:
    vector_id: str
    score: float
    metadata: dict


class VectorStore:
    def __init__(self):
        self._pc = Pinecone(api_key=settings.pinecone_api_key)
        self._index_name = settings.pinecone_index_name
        self._namespace = settings.pinecone_namespace
        self._ensure_index()
        self._index = self._pc.Index(self._index_name)

    def _ensure_index(self):
        existing = {idx["name"] for idx in self._pc.list_indexes()}
        if self._index_name not in existing:
            self._pc.create_index(
                name=self._index_name,
                dimension=settings.vector_dimension,
                metric="cosine",
                spec=ServerlessSpec(cloud="aws", region=settings.pinecone_environment),
            )

    def upsert(self, vectors: list[tuple[str, list[float], dict]]) -> None:
        """vectors: list of (id, embedding, metadata) tuples."""
        payload = [{"id": vid, "values": vec, "metadata": meta} for vid, vec, meta in vectors]
        # Pinecone recommends batches of <=100 vectors per upsert call.
        for i in range(0, len(payload), 100):
            self._index.upsert(vectors=payload[i : i + 100], namespace=self._namespace)

    def query(
        self, embedding: list[float], top_k: int, filter: dict | None = None
    ) -> list[VectorMatch]:
        result = self._index.query(
            vector=embedding,
            top_k=top_k,
            namespace=self._namespace,
            include_metadata=True,
            filter=filter,
        )
        return [
            VectorMatch(vector_id=m["id"], score=m["score"], metadata=m.get("metadata", {}))
            for m in result.get("matches", [])
        ]

    def delete(self, vector_ids: list[str]) -> None:
        if vector_ids:
            self._index.delete(ids=vector_ids, namespace=self._namespace)
