"""
Grounded answer generation.

This is the module responsible for the platform's core trust guarantee:
the LLM must answer *only* from retrieved evidence, and every claim must
be traceable to a specific numbered source. The grounding policy lives
here (provider-independent) rather than in any individual LLMProvider.
"""
import re
import time
from dataclasses import dataclass

from app.providers.llm.base import LLMResponse
from app.providers.llm.factory import get_llm_provider
from app.services.retrieval import RetrievedChunk

SYSTEM_PROMPT = """You are a neutral legal-research assistant for a government \
and judicial transparency platform. You answer questions ONLY using the \
numbered SOURCE excerpts provided in the user message. Follow these rules \
strictly:

1. Do not use any outside knowledge, training data, or assumptions about \
   the law beyond what appears in the provided sources.
2. Every factual claim or sentence must end with a citation to the source \
   number(s) it came from, formatted like [1] or [2,3].
3. If the sources do not contain enough information to answer the \
   question, say so explicitly instead of guessing. Do not fabricate case \
   names, holdings, dates, or citations.
4. Remain neutral and descriptive. Do not offer legal advice or personal \
   opinions on the correctness of a ruling.
5. Quote sparingly and keep quotations short; prefer to paraphrase while \
   still citing the source.
6. If sources conflict, note the conflict rather than silently picking a side.
"""

_CITATION_RE = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")


@dataclass
class GroundedAnswer:
    text: str
    cited_source_indices: set[int]
    llm_response: LLMResponse
    latency_ms: float
    is_low_confidence: bool  # True if the model produced no citations at all


def _build_user_prompt(question: str, chunks: list[RetrievedChunk]) -> str:
    source_blocks = []
    for i, chunk in enumerate(chunks, start=1):
        header = f"SOURCE [{i}] -- {chunk.case_name or 'Unknown case'}"
        if chunk.court:
            header += f" ({chunk.court})"
        if chunk.citation:
            header += f" -- {chunk.citation}"
        if chunk.section_heading:
            header += f" -- Section: {chunk.section_heading}"
        source_blocks.append(f"{header}\n{chunk.text}")

    sources_text = "\n\n---\n\n".join(source_blocks)
    return (
        f"QUESTION:\n{question}\n\n"
        f"SOURCES:\n{sources_text}\n\n"
        "Answer the question using only the sources above, with inline "
        "citations like [1] or [2,3] after every claim."
    )


def _extract_cited_indices(answer_text: str) -> set[int]:
    indices: set[int] = set()
    for match in _CITATION_RE.findall(answer_text):
        for part in match.split(","):
            part = part.strip()
            if part.isdigit():
                indices.add(int(part))
    return indices


async def generate_grounded_answer(question: str, chunks: list[RetrievedChunk]) -> GroundedAnswer:
    if not chunks:
        return GroundedAnswer(
            text=(
                "I couldn't find any relevant documents in the indexed corpus "
                "to answer this question. Try rephrasing, or note that this "
                "platform's coverage may not include the material you're "
                "looking for."
            ),
            cited_source_indices=set(),
            llm_response=LLMResponse(text="", usage=None, model="none"),  # type: ignore[arg-type]
            latency_ms=0.0,
            is_low_confidence=True,
        )

    llm = get_llm_provider()
    user_prompt = _build_user_prompt(question, chunks)

    t0 = time.perf_counter()
    response = await llm.generate(system_prompt=SYSTEM_PROMPT, user_prompt=user_prompt, temperature=0.1)
    latency_ms = (time.perf_counter() - t0) * 1000

    cited = _extract_cited_indices(response.text)
    return GroundedAnswer(
        text=response.text,
        cited_source_indices=cited,
        llm_response=response,
        latency_ms=latency_ms,
        is_low_confidence=len(cited) == 0,
    )
