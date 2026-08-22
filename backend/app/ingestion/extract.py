"""
Text extraction: turns raw source bytes (PDF or HTML) into plain text.
Kept separate from cleaning/normalization (see normalize.py) so each stage
is independently testable and the pipeline can skip extraction entirely
when a source already provides clean plain text (e.g. CourtListener's
`plain_text` field).
"""
import io

import fitz  # PyMuPDF
from bs4 import BeautifulSoup


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extract plain text from a PDF, page by page, preserving page breaks
    as double newlines so downstream chunking can still reason about
    document structure loosely.
    """
    text_parts: list[str] = []
    with fitz.open(stream=io.BytesIO(pdf_bytes), filetype="pdf") as doc:
        for page in doc:
            text_parts.append(page.get_text("text"))
    return "\n\n".join(text_parts)


def extract_text_from_html(html: str) -> str:
    """Strip markup from a court opinion's HTML rendering, preserving
    paragraph boundaries (important for later chunking) while discarding
    navigation chrome, scripts, and styles.
    """
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "nav", "header", "footer"]):
        tag.decompose()

    paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all(["p", "div"])]
    paragraphs = [p for p in paragraphs if p]
    if paragraphs:
        return "\n\n".join(paragraphs)
    return soup.get_text("\n", strip=True)
