"""
Ingestion pipeline orchestrator.

This is the single place that wires together every ingestion stage in
order: collect -> extract -> normalize -> chunk -> embed -> store (both
Postgres metadata and Pinecone vectors). Each stage is implemented
elsewhere and independently testable; this module just sequences them and
handles per-document error isolation so one bad document doesn't abort an
entire ingestion job.
"""
import hashlib
import logging
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.ingestion.chunker import chunk_document
from app.ingestion.collectors.courtlistener import CourtListenerClient, RawOpinion
from app.ingestion.normalize import clean_document_text
from app.models.document import Document, DocumentChunk, DocumentSourceType, DocumentStatus
from app.models.ingestion import IngestionJob, IngestionJobStatus
from app.providers.embedding.factory import get_embedding_provider
from app.services.vector_store import VectorStore

logger = logging.getLogger(__name__)


def _checksum(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


async def _ingest_single_opinion(
    db: AsyncSession, vector_store: VectorStore, opinion: RawOpinion, client: CourtListenerClient
) -> Document | None:
    raw_text = opinion.plain_text or await client.get_opinion_text(opinion.external_id)
    if not raw_text or len(raw_text.strip()) < 200:
        logger.warning("Skipping opinion %s: no usable text", opinion.external_id)
        return None

    cleaned = clean_document_text(raw_text)
    checksum = _checksum(cleaned)

    document = Document(
        source_url=opinion.absolute_url,
        source_type=DocumentSourceType.COURT_OPINION,
        external_id=opinion.external_id,
        checksum_sha256=checksum,
        case_name=opinion.case_name,
        court=opinion.court,
        docket_number=opinion.docket_number,
        filed_date=datetime.fromisoformat(opinion.filed_date) if opinion.filed_date else None,
        citation=opinion.citation,
        title=opinion.case_name,
        raw_text=raw_text,
        cleaned_text=cleaned,
        status=DocumentStatus.CHUNKING,
    )
    db.add(document)
    await db.flush()  # assigns document.id

    chunks = chunk_document(cleaned)
    if not chunks:
        document.status = DocumentStatus.FAILED
        document.error_message = "Chunking produced zero chunks"
        return document

    embedder = get_embedding_provider()
    embeddings = await embedder.embed_documents([c.text for c in chunks])

    chunk_rows: list[DocumentChunk] = []
    vectors_to_upsert = []
    for chunk, embedding in zip(chunks, embeddings, strict=True):
        vector_id = f"{document.id}:{chunk.chunk_index}"
        chunk_rows.append(
            DocumentChunk(
                document_id=document.id,
                chunk_index=chunk.chunk_index,
                text=chunk.text,
                token_count=chunk.token_count,
                section_heading=chunk.section_heading,
                start_char=chunk.start_char,
                end_char=chunk.end_char,
                pinecone_vector_id=vector_id,
                embedding_model=getattr(embedder, "model", type(embedder).__name__),
            )
        )
        vectors_to_upsert.append(
            (
                vector_id,
                embedding,
                {
                    "document_id": str(document.id),
                    "chunk_index": chunk.chunk_index,
                    "case_name": document.case_name or "",
                    "court": document.court or "",
                    "filed_date": opinion.filed_date or "",
                    "section_heading": chunk.section_heading or "",
                },
            )
        )

    db.add_all(chunk_rows)
    vector_store.upsert(vectors_to_upsert)

    document.chunk_count = len(chunk_rows)
    document.status = DocumentStatus.INDEXED
    return document


async def run_ingestion_job(
    db: AsyncSession,
    job: IngestionJob,
    court: str | None,
    query: str | None,
    max_results: int,
) -> None:
    """Executes one ingestion job end-to-end and updates its row in-place
    so the admin UI can poll progress via GET /admin/ingestion-jobs/{id}.
    """
    job.status = IngestionJobStatus.RUNNING
    job.started_at = datetime.now(UTC)
    await db.flush()

    client = CourtListenerClient()
    vector_store = VectorStore()
    log_lines: list[str] = []

    try:
        opinions = await client.search_opinions(court=court, query=query, max_results=max_results)
        job.documents_found = len(opinions)
        await db.flush()

        for opinion in opinions:
            try:
                doc = await _ingest_single_opinion(db, vector_store, opinion, client)
                if doc is not None and doc.status == DocumentStatus.INDEXED:
                    job.documents_ingested += 1
                    log_lines.append(f"OK  {opinion.external_id}  {opinion.case_name}")
                else:
                    job.documents_failed += 1
                    log_lines.append(f"SKIP {opinion.external_id}  (no usable text)")
            except Exception as exc:  # noqa: BLE001 - isolate per-document failures
                job.documents_failed += 1
                log_lines.append(f"FAIL {opinion.external_id}  {exc}")
                logger.exception("Failed to ingest opinion %s", opinion.external_id)
                await db.rollback()

        job.status = (
            IngestionJobStatus.COMPLETED
            if job.documents_failed == 0
            else IngestionJobStatus.COMPLETED_WITH_ERRORS
        )
    except Exception as exc:  # noqa: BLE001
        job.status = IngestionJobStatus.FAILED
        job.error_message = str(exc)
        logger.exception("Ingestion job %s failed", job.id)
    finally:
        job.completed_at = datetime.now(UTC)
        job.log = "\n".join(log_lines)
        await client.aclose()
        await db.commit()
