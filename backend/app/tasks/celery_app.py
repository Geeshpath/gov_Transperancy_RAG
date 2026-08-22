"""
Celery application for background task processing.

Ingestion is currently dispatched via FastAPI BackgroundTasks (see
app/api/routes/admin.py) for simplicity in local/dev runs. This Celery app
is the production-scale alternative: swap `background_tasks.add_task(...)`
for `ingest_job_task.delay(...)` when ingestion volume outgrows a single
process's background tasks (e.g. bulk-loading an entire circuit's docket).
"""
from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "gov_transparency_rag",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.tasks.ingestion_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=60 * 30,  # 30 min hard limit per ingestion job
    worker_prefetch_multiplier=1,
)
