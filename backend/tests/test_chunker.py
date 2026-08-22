from app.ingestion.chunker import chunk_document


SAMPLE_OPINION = """I. BACKGROUND

This case arises from a dispute between the plaintiff and defendant \
regarding a commercial lease agreement executed in 2019. The plaintiff \
alleges breach of contract.

The defendant filed a motion to dismiss on January 5, 2021, arguing that \
the claims were time-barred under the applicable statute of limitations.

II. STANDARD OF REVIEW

A motion to dismiss under Rule 12(b)(6) tests the legal sufficiency of the \
complaint. The court must accept all well-pleaded factual allegations as \
true and construe them in the light most favorable to the plaintiff.

III. ANALYSIS

The court finds that the plaintiff's claims were filed within the \
applicable limitations period. The motion to dismiss is therefore denied."""


def test_chunk_document_produces_chunks():
    chunks = chunk_document(SAMPLE_OPINION, target_tokens=50, overlap_tokens=10)
    assert len(chunks) > 1


def test_chunk_document_detects_section_headings():
    chunks = chunk_document(SAMPLE_OPINION, target_tokens=50, overlap_tokens=10)
    headings = {c.section_heading for c in chunks if c.section_heading}
    assert any("BACKGROUND" in h for h in headings) or any("STANDARD OF REVIEW" in h for h in headings)


def test_chunk_document_respects_token_budget_roughly():
    chunks = chunk_document(SAMPLE_OPINION, target_tokens=50, overlap_tokens=10)
    # Allow some slack since overlap and paragraph atomicity can push over budget slightly.
    for chunk in chunks:
        assert chunk.token_count <= 80


def test_chunk_document_preserves_char_offsets():
    chunks = chunk_document(SAMPLE_OPINION, target_tokens=100, overlap_tokens=0)
    for chunk in chunks:
        assert chunk.start_char >= 0
        assert chunk.end_char > chunk.start_char


def test_chunk_document_empty_text_returns_no_chunks():
    assert chunk_document("") == []


def test_chunk_document_single_short_paragraph():
    text = "A very short opinion with a single holding."
    chunks = chunk_document(text, target_tokens=450, overlap_tokens=80)
    assert len(chunks) == 1
    assert chunks[0].text == text


def test_chunk_document_oversized_paragraph_is_split():
    # A single paragraph far exceeding the token budget should still get
    # split (via sentence-boundary fallback) rather than producing one
    # giant unchunkable blob.
    long_paragraph = " ".join([f"This is sentence number {i} in a very long paragraph." for i in range(200)])
    chunks = chunk_document(long_paragraph, target_tokens=100, overlap_tokens=20)
    assert len(chunks) > 1
