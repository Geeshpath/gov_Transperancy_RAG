import time
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rate_limit import enforce_rate_limit
from app.db.session import get_db
from app.models.chat import ChatSession, ChatTurn
from app.schemas.chat import AskRequest, AskResponse, SourceCitation
from app.services.cache import get_cached_answer, set_cached_answer
from app.services.generation import generate_grounded_answer
from app.services.retrieval import hybrid_retrieve

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/ask", response_model=AskResponse, dependencies=[Depends(enforce_rate_limit)])
async def ask_question(
    payload: AskRequest, request: Request, db: AsyncSession = Depends(get_db)
) -> AskResponse:
    """The core RAG endpoint: retrieve -> rerank -> generate -> cite.

    Every stage's latency and every retrieved chunk's per-signal scores
    (vector / bm25 / rerank) are persisted on the ChatTurn so an admin or
    curious user can inspect exactly why the model said what it said --
    see GET /chat/turns/{turn_id}/evidence.
    """
    t_start = time.perf_counter()

    session = None
    if payload.session_id:
        session = await db.get(ChatSession, payload.session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found")
    else:
        session = ChatSession(title=payload.question[:120])
        db.add(session)
        await db.flush()

    cached = await get_cached_answer(payload.question, payload.court_filter)
    if cached:
        turn = ChatTurn(
            session_id=session.id,
            question=payload.question,
            answer=cached["answer"],
            retrieved_chunk_ids=[s["chunk_id"] for s in cached["sources"]],
            retrieval_scores={s["chunk_id"]: s for s in cached["sources"]},
            was_cache_hit=True,
            flagged_low_confidence=cached["is_low_confidence"],
            latency_total_ms=(time.perf_counter() - t_start) * 1000,
        )
        db.add(turn)
        await db.commit()
        return AskResponse(
            session_id=session.id,
            turn_id=turn.id,
            answer=cached["answer"],
            sources=[SourceCitation(**s) for s in cached["sources"]],
            is_low_confidence=cached["is_low_confidence"],
            was_cache_hit=True,
            timings_ms={"total_ms": turn.latency_total_ms},
            model=cached.get("model", "cached"),
        )

    retrieval = await hybrid_retrieve(db, payload.question, court_filter=payload.court_filter)
    grounded = await generate_grounded_answer(payload.question, retrieval.chunks)

    sources = [
        SourceCitation(
            index=i + 1,
            chunk_id=chunk.chunk_id,
            document_id=chunk.document_id,
            case_name=chunk.case_name,
            court=chunk.court,
            citation=chunk.citation,
            section_heading=chunk.section_heading,
            source_url=chunk.source_url,
            excerpt=chunk.text[:500],
            vector_score=chunk.vector_score,
            bm25_score=chunk.bm25_score,
            rerank_score=chunk.rerank_score,
            was_cited_by_model=(i + 1) in grounded.cited_source_indices,
        )
        for i, chunk in enumerate(retrieval.chunks)
    ]

    total_ms = (time.perf_counter() - t_start) * 1000
    turn = ChatTurn(
        session_id=session.id,
        question=payload.question,
        answer=grounded.text,
        retrieved_chunk_ids=[s.chunk_id for s in sources],
        retrieval_scores={s.chunk_id: s.model_dump() for s in sources},
        llm_provider=type(grounded.llm_response).__module__,
        llm_model=grounded.llm_response.model,
        prompt_tokens=grounded.llm_response.usage.prompt_tokens if grounded.llm_response.usage else None,
        completion_tokens=grounded.llm_response.usage.completion_tokens if grounded.llm_response.usage else None,
        latency_retrieval_ms=retrieval.timings_ms.get("vector_ms", 0) + retrieval.timings_ms.get("bm25_ms", 0),
        latency_rerank_ms=retrieval.timings_ms.get("rerank_ms"),
        latency_generation_ms=grounded.latency_ms,
        latency_total_ms=total_ms,
        was_cache_hit=False,
        flagged_low_confidence=grounded.is_low_confidence,
    )
    db.add(turn)
    await db.commit()

    await set_cached_answer(
        payload.question,
        payload.court_filter,
        {
            "answer": grounded.text,
            "sources": [s.model_dump() for s in sources],
            "is_low_confidence": grounded.is_low_confidence,
            "model": grounded.llm_response.model,
        },
    )

    return AskResponse(
        session_id=session.id,
        turn_id=turn.id,
        answer=grounded.text,
        sources=sources,
        is_low_confidence=grounded.is_low_confidence,
        was_cache_hit=False,
        timings_ms={**retrieval.timings_ms, "generation_ms": grounded.latency_ms, "total_ms": total_ms},
        model=grounded.llm_response.model,
    )


@router.get("/turns/{turn_id}/evidence")
async def get_turn_evidence(turn_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> dict:
    """Lets the frontend's 'inspect evidence' panel pull the full
    retrieval provenance for a past answer, independent of the original
    request/response round trip.
    """
    turn = await db.get(ChatTurn, turn_id)
    if turn is None:
        raise HTTPException(status_code=404, detail="Turn not found")
    return {
        "turn_id": str(turn.id),
        "question": turn.question,
        "answer": turn.answer,
        "retrieved_chunk_ids": turn.retrieved_chunk_ids,
        "retrieval_scores": turn.retrieval_scores,
        "llm_model": turn.llm_model,
        "latency_ms": {
            "retrieval": turn.latency_retrieval_ms,
            "rerank": turn.latency_rerank_ms,
            "generation": turn.latency_generation_ms,
            "total": turn.latency_total_ms,
        },
        "flagged_low_confidence": turn.flagged_low_confidence,
    }
