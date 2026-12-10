"""Metadata derived from document structure (outline, labels, page text)."""

import logging
import re
from typing import cast

from pypdf import PdfReader
from pypdf.errors import PdfReadError
from pypdf.generic import Destination

from ._text import normalise_text
from .types import OutlineEntry, ProcessedPage, StructureMetadata

logger = logging.getLogger(__name__)

_MAX_OUTLINE_ENTRIES = 500
_MAX_OUTLINE_TITLE_LENGTH = 300
_LINE_MIN_LENGTH = 3
_MAX_FIRST_PAGE_TITLE_LENGTH = 300
_DIGITS_ONLY = re.compile(r"^\d+$")
_ROMAN_ONLY = re.compile(r"^[ivxlcdm]+$", re.IGNORECASE)


def extract_structure(reader: PdfReader, pages: list[ProcessedPage]) -> StructureMetadata:
    """Extract structural metadata: flattened outline, page labels, title hint."""
    return StructureMetadata(
        outline=_flatten_outline(reader),
        page_labels=_read_page_labels(reader),
        first_page_title=_first_page_title(pages),
    )


def _flatten_outline(reader: PdfReader) -> list[OutlineEntry]:
    """Flatten the nested bookmark tree into bounded, 1-based entries."""
    entries: list[OutlineEntry] = []

    def visit(items: list[object], depth: int) -> None:
        if len(entries) >= _MAX_OUTLINE_ENTRIES:
            return
        for item in items:
            if isinstance(item, list):
                visit(cast(list[object], item), depth + 1)
            elif isinstance(item, Destination):
                title = normalise_text(item.title)
                if title is None:
                    continue
                title = title[:_MAX_OUTLINE_TITLE_LENGTH]
                entries.append(
                    OutlineEntry(title=title, depth=depth, page=_destination_page(reader, item))
                )
                if len(entries) >= _MAX_OUTLINE_ENTRIES:
                    return

    try:
        outline = reader.outline
    except (PdfReadError, ValueError) as exc:
        logger.warning("Could not read the outline; ignoring: %s", exc)
        return []

    try:
        items: list[object] = list(outline) if outline else []
        visit(items, 0)
    except (PdfReadError, ValueError) as exc:
        logger.warning("Could not flatten the outline; using partial result: %s", exc)
    return entries


def _destination_page(reader: PdfReader, destination: Destination) -> int | None:
    """Resolve a destination to a 1-based page number, or ``None``."""
    try:
        index = reader.get_destination_page_number(destination)
    except (PdfReadError, ValueError) as exc:
        logger.warning("Could not resolve an outline destination; skipping: %s", exc)
        return None
    if index is None:
        return None
    return index + 1  # pypdf returns a 0-based page index


def _read_page_labels(reader: PdfReader) -> list[str | None]:
    """Read per-page labels, tolerating missing labels and malformed trees."""
    try:
        labels = reader.page_labels
    except (PdfReadError, ValueError) as exc:
        logger.warning("Could not read page labels; ignoring: %s", exc)
        return []
    return [label if isinstance(label, str) else None for label in labels]


def _first_page_title(pages: list[ProcessedPage]) -> str | None:
    """Heuristic title from page 1, skipping headers, footers, and numbering.

    A candidate line must be at least :data:`_LINE_MIN_LENGTH` characters, not
    a bare number or roman numeral, and not repeated in the top/bottom three
    lines of more than half the pages.
    """
    if not pages:
        return None
    lines = pages[0].text.splitlines()
    if not lines:
        return None

    threshold = max(2, len(pages) // 2 + 1)
    repeated = _repeated_header_lines([page.text for page in pages], threshold)
    for line in lines:
        stripped = line.strip()
        if _DIGITS_ONLY.fullmatch(stripped) or _ROMAN_ONLY.fullmatch(stripped):
            continue
        if stripped in repeated:
            continue
        candidate = normalise_text(stripped)
        if candidate is None or len(candidate) < _LINE_MIN_LENGTH:
            continue
        return candidate[:_MAX_FIRST_PAGE_TITLE_LENGTH]
    return None


def _repeated_header_lines(page_texts: list[str], threshold: int) -> set[str]:
    """Lines appearing in the top/bottom three lines of ≥ ``threshold`` pages."""
    counts: dict[str, int] = {}
    for text in page_texts:
        lines = text.splitlines()
        if not lines:
            continue
        region = set(lines[:3]) | set(lines[-3:])
        for line in region:
            stripped = line.strip()
            if stripped:
                counts[stripped] = counts.get(stripped, 0) + 1
    return {line for line, count in counts.items() if count >= threshold}
