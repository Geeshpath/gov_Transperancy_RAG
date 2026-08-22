import uuid
from datetime import datetime

from pydantic import BaseModel


class DocumentSummary(BaseModel):
    id: uuid.UUID
    case_name: str | None
    court: str | None
    docket_number: str | None
    filed_date: datetime | None
    citation: str | None
    status: str
    chunk_count: int
    source_url: str

    model_config = {"from_attributes": True}


class DocumentDetail(DocumentSummary):
    cleaned_text: str | None
    extra_metadata: dict

    model_config = {"from_attributes": True}


class DocumentSearchRequest(BaseModel):
    query: str | None = None
    court: str | None = None
    filed_after: datetime | None = None
    filed_before: datetime | None = None
    page: int = 1
    page_size: int = 20


class DocumentSearchResponse(BaseModel):
    total: int
    page: int
    page_size: int
    results: list[DocumentSummary]
