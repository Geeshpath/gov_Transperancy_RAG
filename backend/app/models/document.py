import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class DocumentStatus(str, enum.Enum):
    PENDING = "pending"
    DOWNLOADING = "downloading"
    EXTRACTING = "extracting"
    CHUNKING = "chunking"
    EMBEDDING = "embedding"
    INDEXED = "indexed"
    FAILED = "failed"


class DocumentSourceType(str, enum.Enum):
    COURT_OPINION = "court_opinion"
    DOCKET_ENTRY = "docket_entry"
    STATUTE = "statute"
    REGULATION = "regulation"
    AGENCY_REPORT = "agency_report"
    OTHER = "other"


class Document(Base):
    """A single source document (e.g. a federal court opinion).

    Stores structured metadata; the raw extracted text lives here too for
    reproducibility, while the *searchable* representation lives in
    Pinecone (per-chunk vectors) and in `DocumentChunk.text` for BM25/
    keyword search and citation display.
    """

    __tablename__ = "documents"
    __table_args__ = (
        Index("ix_documents_court_date", "court", "filed_date"),
        Index("ix_documents_status", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # --- Provenance ---
    source_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    source_type: Mapped[DocumentSourceType] = mapped_column(
        Enum(DocumentSourceType, name="document_source_type"), default=DocumentSourceType.COURT_OPINION
    )
    external_id: Mapped[str | None] = mapped_column(String(256), index=True)  # e.g. CourtListener opinion ID
    checksum_sha256: Mapped[str] = mapped_column(String(64), unique=True, index=True)

    # --- Legal metadata ---
    case_name: Mapped[str | None] = mapped_column(String(1024))
    court: Mapped[str | None] = mapped_column(String(256), index=True)
    docket_number: Mapped[str | None] = mapped_column(String(128))
    judge: Mapped[str | None] = mapped_column(String(256))
    filed_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    citation: Mapped[str | None] = mapped_column(String(512))
    jurisdiction: Mapped[str | None] = mapped_column(String(128))

    # --- Content ---
    title: Mapped[str] = mapped_column(String(1024))
    raw_text: Mapped[str | None] = mapped_column(Text)
    cleaned_text: Mapped[str | None] = mapped_column(Text)
    extra_metadata: Mapped[dict] = mapped_column(JSONB, default=dict)

    # --- Pipeline state ---
    status: Mapped[DocumentStatus] = mapped_column(
        Enum(DocumentStatus, name="document_status"), default=DocumentStatus.PENDING, index=True
    )
    error_message: Mapped[str | None] = mapped_column(Text)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    chunks: Mapped[list["DocumentChunk"]] = relationship(back_populates="document", cascade="all, delete-orphan")


class DocumentChunk(Base):
    """A chunk of a document -- the unit of retrieval.

    `pinecone_vector_id` links this row to its embedding in Pinecone.
    `text` is duplicated here (not just in the vector store) so that
    keyword/BM25 search and citation display don't require a round trip
    to Pinecone.
    """

    __tablename__ = "document_chunks"
    __table_args__ = (Index("ix_chunks_document_position", "document_id", "chunk_index"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)

    text: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, default=0)

    # Structural context, useful for display and for citation precision
    section_heading: Mapped[str | None] = mapped_column(String(512))
    start_char: Mapped[int | None] = mapped_column(Integer)
    end_char: Mapped[int | None] = mapped_column(Integer)

    pinecone_vector_id: Mapped[str | None] = mapped_column(String(128), unique=True, index=True)
    embedding_model: Mapped[str | None] = mapped_column(String(128))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    document: Mapped["Document"] = relationship(back_populates="chunks")
