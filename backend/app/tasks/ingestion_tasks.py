import asyncio
import uuid

from app.db.session import AsyncSessionLocal
from app.ingestion.pipeline import run_ingestion_job
from app.models.ingestion import IngestionJob
from app.services.bm25_index import invalidate_bm25_index
from app.services.cache import bump_corpus_version
from app.tasks.celery_app import celery_app


async def _run(job_id: str, court: str | None, query: str | None, max_results: int) -> None:
    async with AsyncSessionLocal() as db:
        job = await db.get(IngestionJob, uuid.UUID(job_id))
        if job is None:
            return
        await run_ingestion_job(db, job, court=court, query=query, max_results=max_results)
    await invalidate_bm25_index()
    await bump_corpus_version()


@celery_app.task(name="ingestion.run_job")
def ingest_job_task(job_id: str, court: str | None, query: str | None, max_results: int) -> None:
    """Celery entrypoint -- wraps the async pipeline in a fresh event loop
    since Celery workers run synchronously by default.
    """
    asyncio.run(_run(job_id, court, query, max_results))
