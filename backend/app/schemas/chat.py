import uuid

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)
    session_id: uuid.UUID | None = None
    court_filter: str | None = None


class SourceCitation(BaseModel):
    index: int
    chunk_id: str
    document_id: str
    case_name: str | None
    court: str | None
    citation: str | None
    section_heading: str | None
    source_url: str | None
    excerpt: str
    vector_score: float | None
    bm25_score: float | None
    rerank_score: float | None
    was_cited_by_model: bool


class AskResponse(BaseModel):
    session_id: uuid.UUID
    turn_id: uuid.UUID
    answer: str
    sources: list[SourceCitation]
    is_low_confidence: bool
    was_cache_hit: bool
    timings_ms: dict[str, float]
    model: str
