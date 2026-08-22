import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.db.session import AsyncSessionLocal, get_db
from app.ingestion.pipeline import run_ingestion_job
from app.models.ingestion import IngestionJob
from app.schemas.ingestion import IngestionJobDetail, IngestionJobSummary, StartIngestionRequest
from app.services.bm25_index import invalidate_bm25_index
from app.services.cache import bump_corpus_version

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


async def _run_job_background(job_id: uuid.UUID, court: str | None, query: str | None, max_results: int) -> None:
    """Runs in a background task with its OWN db session (the request's
    session is closed by the time this executes), then invalidates caches
    that depend on corpus contents.
    """
    async with AsyncSessionLocal() as db:
        job = await db.get(IngestionJob, job_id)
        if job is None:
            return
        await run_ingestion_job(db, job, court=court, query=query, max_results=max_results)
    await invalidate_bm25_index()
    await bump_corpus_version()


@router.post("/ingestion-jobs", response_model=IngestionJobSummary, status_code=202)
async def start_ingestion_job(
    payload: StartIngestionRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> IngestionJobSummary:
    """Kicks off an ingestion run against CourtListener. Runs as a FastAPI
    BackgroundTask for simplicity here; for high-volume production
    ingestion, swap this for a Celery task (the worker entrypoint is
    stubbed in app/tasks/ingestion_tasks.py) without changing this route.
    """
    job = IngestionJob(
        source="courtlistener",
        query_params={"court": payload.court, "query": payload.query, "max_results": payload.max_results},
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    background_tasks.add_task(_run_job_background, job.id, payload.court, payload.query, payload.max_results)
    return IngestionJobSummary.model_validate(job)


@router.get("/ingestion-jobs", response_model=list[IngestionJobSummary])
async def list_ingestion_jobs(db: AsyncSession = Depends(get_db)) -> list[IngestionJobSummary]:
    rows = (await db.execute(select(IngestionJob).order_by(IngestionJob.created_at.desc()).limit(50))).scalars().all()
    return [IngestionJobSummary.model_validate(r) for r in rows]


@router.get("/ingestion-jobs/{job_id}", response_model=IngestionJobDetail)
async def get_ingestion_job(job_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> IngestionJobDetail:
    job = await db.get(IngestionJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Ingestion job not found")
    return IngestionJobDetail.model_validate(job)
