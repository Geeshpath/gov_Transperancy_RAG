from app.services.generation import _build_user_prompt, _extract_cited_indices
from app.services.retrieval import RetrievedChunk


def _make_chunk(text: str, case_name: str = "Smith v. Jones") -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id="c1",
        document_id="d1",
        text=text,
        case_name=case_name,
        court="9th Cir.",
        citation="123 F.3d 456",
        section_heading="II. ANALYSIS",
        source_url="https://example.com/opinion",
    )


def test_extract_cited_indices_single_citation():
    assert _extract_cited_indices("The court held this. [1]") == {1}


def test_extract_cited_indices_multiple_in_one_bracket():
    assert _extract_cited_indices("This is supported. [2,3]") == {2, 3}


def test_extract_cited_indices_multiple_brackets():
    text = "First claim [1]. Second claim [2]. Combined claim [1,3]."
    assert _extract_cited_indices(text) == {1, 2, 3}


def test_extract_cited_indices_handles_spacing():
    assert _extract_cited_indices("Claim here [1, 2 ,3]") == {1, 2, 3}


def test_extract_cited_indices_no_citations():
    assert _extract_cited_indices("This answer has no citations at all.") == set()


def test_build_user_prompt_includes_source_numbering():
    chunks = [_make_chunk("First chunk text"), _make_chunk("Second chunk text", "Doe v. Roe")]
    prompt = _build_user_prompt("What happened?", chunks)
    assert "SOURCE [1]" in prompt
    assert "SOURCE [2]" in prompt
    assert "Doe v. Roe" in prompt
    assert "What happened?" in prompt


def test_build_user_prompt_includes_case_metadata():
    chunks = [_make_chunk("Some text")]
    prompt = _build_user_prompt("question", chunks)
    assert "9th Cir." in prompt
    assert "123 F.3d 456" in prompt
    assert "II. ANALYSIS" in prompt
