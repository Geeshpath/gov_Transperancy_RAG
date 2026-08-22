import logging
import time
import uuid

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import admin, auth, chat, documents, metrics
from app.core.config import settings

logging.basicConfig(level=logging.INFO if not settings.debug else logging.DEBUG)
logger = structlog.get_logger()

app = FastAPI(
    title=settings.app_name,
    description=(
        "Government & Judicial Transparency Intelligence Platform -- retrieval-"
        "augmented search and Q&A over public federal court records, with strict "
        "source grounding and full evidence traceability."
    ),
    version="0.1.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_context_middleware(request: Request, call_next):
    """Attaches a request ID for tracing and logs basic timing/outcome for
    every request -- lightweight structured observability without pulling
    in a full APM agent.
    """
    request_id = str(uuid.uuid4())
    start = time.perf_counter()
    response = None
    try:
        response = await call_next(request)
        return response
    finally:
        duration_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "request",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            status_code=response.status_code if response else 500,
            duration_ms=round(duration_ms, 2),
        )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("unhandled_exception", path=request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


app.include_router(auth.router, prefix=settings.api_v1_prefix)
app.include_router(chat.router, prefix=settings.api_v1_prefix)
app.include_router(documents.router, prefix=settings.api_v1_prefix)
app.include_router(admin.router, prefix=settings.api_v1_prefix)
app.include_router(metrics.router, prefix=settings.api_v1_prefix)


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok", "service": settings.app_name, "environment": settings.environment}
