from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.chat import ChatTurn
from app.models.document import Document

router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.get("/summary")
async def metrics_summary(db: AsyncSession = Depends(get_db)) -> dict:
    """High-level platform health/usage metrics -- corpus size, average
    retrieval/generation latency, cache hit rate, and low-confidence rate
    over the last 7 days. Backs an admin dashboard.
    """
    since = datetime.now(UTC) - timedelta(days=7)

    doc_count = (await db.execute(select(func.count()).select_from(Document))).scalar_one()
    indexed_count = (
        await db.execute(select(func.count()).select_from(Document).where(Document.status == "indexed"))
    ).scalar_one()

    turn_stats = (
        await db.execute(
            select(
                func.count(ChatTurn.id),
                func.avg(ChatTurn.latency_retrieval_ms),
                func.avg(ChatTurn.latency_rerank_ms),
                func.avg(ChatTurn.latency_generation_ms),
                func.avg(ChatTurn.latency_total_ms),
            ).where(ChatTurn.created_at >= since)
        )
    ).first()

    cache_hits = (
        await db.execute(
            select(func.count()).select_from(ChatTurn).where(ChatTurn.created_at >= since, ChatTurn.was_cache_hit.is_(True))
        )
    ).scalar_one()
    low_confidence = (
        await db.execute(
            select(func.count())
            .select_from(ChatTurn)
            .where(ChatTurn.created_at >= since, ChatTurn.flagged_low_confidence.is_(True))
        )
    ).scalar_one()

    total_turns = turn_stats[0] or 0

    return {
        "corpus": {"total_documents": doc_count, "indexed_documents": indexed_count},
        "queries_last_7d": {
            "total": total_turns,
            "cache_hit_rate": (cache_hits / total_turns) if total_turns else 0.0,
            "low_confidence_rate": (low_confidence / total_turns) if total_turns else 0.0,
            "avg_retrieval_ms": float(turn_stats[1]) if turn_stats[1] else None,
            "avg_rerank_ms": float(turn_stats[2]) if turn_stats[2] else None,
            "avg_generation_ms": float(turn_stats[3]) if turn_stats[3] else None,
            "avg_total_ms": float(turn_stats[4]) if turn_stats[4] else None,
        },
    }
