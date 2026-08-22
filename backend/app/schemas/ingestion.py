import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class StartIngestionRequest(BaseModel):
    court: str | None = Field(default=None, description="CourtListener court slug, e.g. 'ca9'")
    query: str | None = None
    max_results: int = Field(default=50, le=500)


class IngestionJobSummary(BaseModel):
    id: uuid.UUID
    source: str
    status: str
    documents_found: int
    documents_ingested: int
    documents_failed: int
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class IngestionJobDetail(IngestionJobSummary):
    query_params: dict
    log: str | None
    error_message: str | None

    model_config = {"from_attributes": True}
