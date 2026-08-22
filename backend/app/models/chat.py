import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str | None] = mapped_column(String(512))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    turns: Mapped[list["ChatTurn"]] = relationship(back_populates="session", cascade="all, delete-orphan")


class ChatTurn(Base):
    """One question/answer exchange, with full retrieval + generation
    provenance retained for auditability -- what was retrieved, what was
    reranked, what the LLM actually saw, and how long each stage took.
    """

    __tablename__ = "chat_turns"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("chat_sessions.id", ondelete="CASCADE"), index=True)

    question: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str | None] = mapped_column(Text)

    # Retrieval provenance
    retrieved_chunk_ids: Mapped[list] = mapped_column(JSONB, default=list)  # ordered, post-rerank
    retrieval_scores: Mapped[dict] = mapped_column(JSONB, default=dict)  # chunk_id -> {vector, bm25, rerank}

    # Generation provenance / metrics
    llm_provider: Mapped[str | None] = mapped_column(String(64))
    llm_model: Mapped[str | None] = mapped_column(String(128))
    prompt_tokens: Mapped[int | None] = mapped_column(Integer)
    completion_tokens: Mapped[int | None] = mapped_column(Integer)

    latency_retrieval_ms: Mapped[float | None] = mapped_column(Float)
    latency_rerank_ms: Mapped[float | None] = mapped_column(Float)
    latency_generation_ms: Mapped[float | None] = mapped_column(Float)
    latency_total_ms: Mapped[float | None] = mapped_column(Float)

    was_cache_hit: Mapped[bool] = mapped_column(default=False)
    flagged_low_confidence: Mapped[bool] = mapped_column(default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    session: Mapped["ChatSession"] = relationship(back_populates="turns")
