"""PDF loading: text extraction, page mapping, and the legacy entry point.

Phase 1 introduces ``extract_pdf``/``extract_pages`` on top of the Phase 0
text-extraction logic. ``process_pdf`` and ``get_pdf_metadata`` are kept here
so that ``database.process_pdf`` can re-export them unchanged; both are
equivalent to the pre-Phase-1 behaviour for the metadata fields stored today.
"""

import dataclasses
import logging
import re
from io import BytesIO

from ftfy import fix_text
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from rag_project.database.document import ProcessedDocument
from rag_project.database.metadata import Metadata

from .metadata.info import extract_info
from .metadata.resolve import resolve_metadata
from .metadata.structure import extract_structure
from .metadata.types import PageFailure, ProcessedPage
from .metadata.xmp import extract_xmp

logger = logging.getLogger(__name__)


def extract_pdf(pdf_data: bytes, *, filename: str | None = None) -> ProcessedDocument:
    """Parse a PDF and produce a ``ProcessedDocument`` with metadata and pages.

    Extraction is fault-tolerant: a corrupt page fails that page only, and bad
    XMP/outline data is logged and dropped. Encrypted PDFs raise
    ``pypdf.errors.PdfReadError`` exactly as before -- the upload layer decides
    how to surface that.
    """
    reader = PdfReader(BytesIO(pdf_data))
    pages, failures = extract_pages(reader)
    for failure in failures:
        logger.warning("Failed to extract text from page %s: %s", failure.number, failure.error)

    content = process_text("\n".join(page.text for page in pages))
    info = extract_info(reader)
    xmp = extract_xmp(reader)
    structure = extract_structure(reader, pages)
    resolved = resolve_metadata(info, xmp, structure, pages, filename=filename)
    resolved = dataclasses.replace(resolved, file_size_bytes=len(pdf_data))

    return ProcessedDocument(
        content=content,
        metadata=resolved.to_db_metadata(),
        original_file=pdf_data,
        pages=pages,
    )


def extract_pages(reader: PdfReader) -> tuple[list[ProcessedPage], list[PageFailure]]:
    """Extract text per page, tolerating corrupt pages.

    ``ProcessedPage.char_start``/``char_end`` index the raw ``"\\n"``-joined
    page texts (before ``process_text`` runs). Returns the pages and a list of
    per-page failures; failed pages keep their slot with empty text.
    """
    pages: list[ProcessedPage] = []
    failures: list[PageFailure] = []
    offset = 0
    for page_number, page in enumerate(reader.pages, start=1):
        # One corrupt page must not fail the whole document.
        try:
            page_text = page.extract_text() or ""
        except (PdfReadError, ValueError) as exc:
            failures.append(PageFailure(number=page_number, error=str(exc)))
            page_text = ""
        pages.append(
            ProcessedPage(
                number=page_number,
                text=page_text,
                char_start=offset,
                char_end=offset + len(page_text),
            )
        )
        offset += len(page_text) + 1  # +1 for the join separator
    return pages, failures


def process_text(text: str) -> str:
    """Clean full-document text (unicode fixes, hyphenation, whitespace)."""
    text = fix_text(text)  # fix unicode errors

    # Fix hyphenation at line breaks (language-specific):
    text = re.sub(r"(?<=[A-Za-zÄÖÜäöüß])-\n(?=[a-zäöü])", "", text)
    # Collapse blank lines into paragraph breaks
    text = re.sub(r"\n(?:[ \t]*\n)+", "\n\n", text)

    # Remove superfluous spaces
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = text.strip()

    return text


def get_pdf_metadata(reader: PdfReader, file_size: int) -> Metadata:
    """Legacy-compatible Info-only metadata (used by Phase 0 tests/callers).

    Prefers the same ``/Info``-only view as the pre-Phase-1 implementation;
    ``extract_pdf`` supersedes this with the full XMP-aware merge.
    """
    info = extract_info(reader)
    return Metadata(
        title=info.title,
        author=info.author,
        subject=info.subject,
        keywords=info.keywords,
        pdf_created_at=info.created_at,
        page_count=len(reader.pages),
        file_size_bytes=file_size,
    )


def process_pdf(pdf_data: bytes, *, filename: str | None = None) -> ProcessedDocument:
    """Legacy entry point; optionally use the filename as a title fallback."""
    return extract_pdf(pdf_data, filename=filename)
