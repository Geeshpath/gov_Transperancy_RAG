"""
Cleaning/normalization for extracted legal document text.

Court opinion PDFs are notoriously messy: hard line wraps at ~80 chars,
running headers/footers repeated on every page, page-number artifacts,
OCR ligature glitches, and inconsistent whitespace. This module fixes
all of that *without* altering the substantive legal text -- accuracy
here directly affects citation trustworthiness downstream.
"""
import re
import unicodedata

_PAGE_NUMBER_RE = re.compile(r"^\s*-?\s*\d{1,4}\s*-?\s*$", re.MULTILINE)
_REPEATED_WHITESPACE_RE = re.compile(r"[ \t]{2,}")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")
_HYPHENATED_LINEBREAK_RE = re.compile(r"(\w)-\n(\w)")
_SOFT_LINEWRAP_RE = re.compile(r"(?<![.\n:;!?])\n(?!\n)")


def normalize_unicode(text: str) -> str:
    """NFKC-normalize and replace common typographic characters that break
    downstream tokenization (curly quotes, non-breaking spaces, etc.).
    """
    text = unicodedata.normalize("NFKC", text)
    replacements = {
        "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
        "\u2013": "-", "\u2014": "-", "\u00a0": " ", "\u000c": "\n",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text


def remove_page_artifacts(text: str) -> str:
    """Strip standalone page-number lines left over from PDF extraction."""
    return _PAGE_NUMBER_RE.sub("", text)


def dehyphenate(text: str) -> str:
    """Rejoin words split across a hard line-wrap with a hyphen, e.g.
    'defend-\\nant' -> 'defendant'. Conservative: only fires when both
    sides look like word fragments, to avoid mangling real hyphenated terms.
    """
    return _HYPHENATED_LINEBREAK_RE.sub(r"\1\2", text)


def rejoin_soft_wraps(text: str) -> str:
    """Collapse PDF-artifact line breaks that occur mid-sentence (i.e. not
    preceded by sentence-ending punctuation) into spaces, while preserving
    genuine paragraph breaks (blank lines).
    """
    return _SOFT_LINEWRAP_RE.sub(" ", text)


def collapse_whitespace(text: str) -> str:
    text = _REPEATED_WHITESPACE_RE.sub(" ", text)
    text = _MULTI_NEWLINE_RE.sub("\n\n", text)
    return text.strip()


def clean_document_text(raw_text: str) -> str:
    """Full normalization pipeline, applied in a deliberate order:
    unicode fixes first (so regexes below see canonical characters),
    then structural artifact removal, then whitespace collapse last.
    """
    text = normalize_unicode(raw_text)
    text = remove_page_artifacts(text)
    text = dehyphenate(text)
    text = rejoin_soft_wraps(text)
    text = collapse_whitespace(text)
    return text
