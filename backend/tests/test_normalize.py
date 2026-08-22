from app.ingestion.normalize import (
    clean_document_text,
    collapse_whitespace,
    dehyphenate,
    normalize_unicode,
    remove_page_artifacts,
)


def test_normalize_unicode_replaces_curly_quotes():
    text = "The court held \u201cthat the motion\u2019s validity\u201d stands."
    result = normalize_unicode(text)
    assert "\u201c" not in result
    assert "\u2019" not in result
    assert '"that the motion' in result


def test_remove_page_artifacts_strips_standalone_page_numbers():
    text = "Some legal text here.\n\n-14-\n\nMore text follows."
    result = remove_page_artifacts(text)
    assert "-14-" not in result


def test_dehyphenate_rejoins_split_words():
    text = "The defend-\nant filed a motion."
    result = dehyphenate(text)
    assert "defendant" in result
    assert "defend-\n" not in result


def test_collapse_whitespace_normalizes_spacing():
    text = "Too    many   spaces\n\n\n\nand newlines"
    result = collapse_whitespace(text)
    assert "    " not in result
    assert "\n\n\n" not in result


def test_clean_document_text_full_pipeline():
    raw = "IN THE UNITED STATES DISTRICT COURT\n\n-1-\n\nThe defend-\nant\u2019s motion is denied."
    result = clean_document_text(raw)
    assert "-1-" not in result
    assert "defendant's motion is denied" in result


def test_clean_document_text_preserves_paragraph_breaks():
    raw = "First paragraph of the opinion.\n\nSecond paragraph follows here."
    result = clean_document_text(raw)
    assert "\n\n" in result
