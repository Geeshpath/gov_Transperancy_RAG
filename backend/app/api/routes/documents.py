import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.document import Document
from app.schemas.document import DocumentDetail, DocumentSearchResponse, DocumentSummary

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("/search", response_model=DocumentSearchResponse)
async def search_documents(
    q: str | None = Query(default=None, description="Full-text search over case name / citation"),
    court: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> DocumentSearchResponse:
    """Plain document/case search, independent of the RAG chat -- lets
    researchers browse the underlying corpus directly (by case name,
    court, date range) without going through the question-answering flow.
    """
    stmt = select(Document)
    count_stmt = select(func.count()).select_from(Document)

    if q:
        pattern = f"%{q}%"
        clause = Document.case_name.ilike(pattern) | Document.citation.ilike(pattern)
        stmt = stmt.where(clause)
        count_stmt = count_stmt.where(clause)
    if court:
        stmt = stmt.where(Document.court == court)
        count_stmt = count_stmt.where(Document.court == court)

    total = (await db.execute(count_stmt)).scalar_one()

    stmt = stmt.order_by(Document.filed_date.desc().nulls_last()).offset((page - 1) * page_size).limit(page_size)
    rows = (await db.execute(stmt)).scalars().all()

    return DocumentSearchResponse(
        total=total,
        page=page,
        page_size=page_size,
        results=[DocumentSummary.model_validate(r) for r in rows],
    )


@router.get("/{document_id}", response_model=DocumentDetail)
async def get_document(document_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> DocumentDetail:
    doc = await db.get(Document, document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return DocumentDetail.model_validate(doc)
