"""
Intelligent chunking for legal documents.

Naive fixed-size chunking is a bad fit for court opinions: it slices
through case citations, splits a holding from its reasoning, and produces
chunks with no discoverable structure. This chunker instead:

  1. Splits on paragraph boundaries first (semantic units authors intended).
  2. Detects legal section headers (e.g. "I.", "BACKGROUND", "A.") to keep
     a running `section_heading` per chunk, improving citation context.
  3. Packs paragraphs into token-budgeted chunks (target ~450 tokens),
     never splitting a paragraph unless it alone exceeds the budget.
  4. Adds token-level overlap between consecutive chunks so retrieval
     doesn't lose context at a chunk boundary.

Token counting uses tiktoken's cl100k_base encoding as a stable, fast
proxy -- it doesn't need to exactly match the embedding model's tokenizer,
it just needs to be a consistent yardstick for chunk sizing.
"""
import re
from dataclasses import dataclass

from app.core.config import settings

try:
    import tiktoken

    _ENCODING = tiktoken.get_encoding("cl100k_base")
except Exception:  # noqa: BLE001 - offline/sandboxed environments can't fetch the BPE file
    _ENCODING = None

_WORD_RE = re.compile(r"\S+")

_SECTION_HEADER_RE = re.compile(
    r"^\s*(?:"
    r"[IVXLC]{1,6}\.\s+[A-Z][A-Z \-']{2,}"  # "III. STANDARD OF REVIEW"
    r"|[A-Z][A-Z \-']{4,}$"  # "BACKGROUND"
    r"|\d{1,2}\.\s+[A-Z][A-Za-z \-']{2,}"  # "1. Motion to Dismiss"
    r")\s*$"
)


@dataclass
class Chunk:
    text: str
    chunk_index: int
    token_count: int
    section_heading: str | None
    start_char: int
    end_char: int


def _token_count(text: str) -> int:
    if _ENCODING is not None:
        return len(_ENCODING.encode(text))
    # Fallback heuristic: whitespace word count scaled ~1.3x is a decent
    # proxy for BPE token count in English legal prose, used only when
    # tiktoken's remote vocab file can't be fetched (offline/sandboxed envs).
    return int(len(_WORD_RE.findall(text)) * 1.3)


def _split_paragraphs(text: str) -> list[tuple[str, int, int]]:
    """Split on blank-line paragraph boundaries, tracking character offsets
    into the original text (needed for start_char/end_char provenance).
    """
    paragraphs = []
    offset = 0
    for para in text.split("\n\n"):
        stripped = para.strip()
        start = text.index(para, offset) if para else offset
        end = start + len(para)
        offset = end
        if stripped:
            paragraphs.append((stripped, start, end))
    return paragraphs


def _detect_section_heading(paragraph: str) -> str | None:
    first_line = paragraph.strip().splitlines()[0].strip()
    if _SECTION_HEADER_RE.match(first_line) and len(first_line) < 80:
        return first_line
    return None


def _split_oversized_paragraph(paragraph: str, start: int, max_tokens: int) -> list[tuple[str, int, int]]:
    """Fallback for a single paragraph that alone exceeds the token budget
    (rare, but happens with unbroken block quotes of statutory text):
    split on sentence boundaries instead.
    """
    sentences = re.split(r"(?<=[.;])\s+", paragraph)
    pieces: list[tuple[str, int, int]] = []
    cursor = start
    buf = ""
    buf_start = start
    for sent in sentences:
        candidate = f"{buf} {sent}".strip() if buf else sent
        if _token_count(candidate) > max_tokens and buf:
            pieces.append((buf, buf_start, buf_start + len(buf)))
            buf = sent
            buf_start = cursor
        else:
            buf = candidate
        cursor += len(sent) + 1
    if buf:
        pieces.append((buf, buf_start, buf_start + len(buf)))
    return pieces


def chunk_document(
    text: str,
    target_tokens: int | None = None,
    overlap_tokens: int | None = None,
) -> list[Chunk]:
    target_tokens = target_tokens or settings.chunk_target_tokens
    overlap_tokens = overlap_tokens or settings.chunk_overlap_tokens

    paragraphs = _split_paragraphs(text)

    # Expand any paragraph that alone busts the budget.
    expanded: list[tuple[str, int, int]] = []
    for para, start, end in paragraphs:
        if _token_count(para) > target_tokens:
            expanded.extend(_split_oversized_paragraph(para, start, target_tokens))
        else:
            expanded.append((para, start, end))
    paragraphs = expanded

    chunks: list[Chunk] = []
    current_paras: list[tuple[str, int, int]] = []
    current_tokens = 0
    current_heading: str | None = None
    running_heading: str | None = None

    def flush():
        nonlocal current_paras, current_tokens, current_heading
        if not current_paras:
            return
        chunk_text = "\n\n".join(p[0] for p in current_paras)
        chunks.append(
            Chunk(
                text=chunk_text,
                chunk_index=len(chunks),
                token_count=_token_count(chunk_text),
                section_heading=current_heading,
                start_char=current_paras[0][1],
                end_char=current_paras[-1][2],
            )
        )
        current_paras = []
        current_tokens = 0
        current_heading = None

    for para, start, end in paragraphs:
        heading = _detect_section_heading(para)
        if heading:
            running_heading = heading

        para_tokens = _token_count(para)
        if current_tokens + para_tokens > target_tokens and current_paras:
            flush()
            # Overlap: carry the tail of the previous chunk forward so
            # retrieval doesn't lose context right at a boundary.
            if overlap_tokens > 0 and chunks:
                prev_text = chunks[-1].text
                if _ENCODING is not None:
                    prev_tokens = _ENCODING.encode(prev_text)
                    if len(prev_tokens) > overlap_tokens:
                        overlap_text = _ENCODING.decode(prev_tokens[-overlap_tokens:])
                        current_paras.append((overlap_text, start, start))
                        current_tokens += overlap_tokens
                else:
                    # Fallback: approximate overlap by carrying the last N
                    # words instead of exact BPE tokens.
                    words = _WORD_RE.findall(prev_text)
                    approx_word_overlap = int(overlap_tokens / 1.3)
                    if len(words) > approx_word_overlap:
                        overlap_text = " ".join(words[-approx_word_overlap:])
                        current_paras.append((overlap_text, start, start))
                        current_tokens += _token_count(overlap_text)

        if current_heading is None:
            current_heading = running_heading
        current_paras.append((para, start, end))
        current_tokens += para_tokens

    flush()
    return chunks
