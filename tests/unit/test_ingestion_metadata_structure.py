"""Unit tests for ``rag_project.ingestion.metadata.structure.extract_structure``."""

from io import BytesIO

import pytest
from pypdf import PdfReader, PdfWriter

import rag_project.ingestion.metadata.structure as structure_mod
from rag_project.ingestion.metadata.structure import extract_structure
from rag_project.ingestion.metadata.types import ProcessedPage


def _pages(*texts: str) -> list[ProcessedPage]:
    """Build ``ProcessedPage`` objects with contiguous raw-text offsets."""
    offset = 0
    result: list[ProcessedPage] = []
    for index, text in enumerate(texts, start=1):
        result.append(
            ProcessedPage(number=index, text=text, char_start=offset, char_end=offset + len(text))
        )
        offset += len(text) + 1  # +1 matches the "\n" join separator in ``extract_pdf``
    return result


def _reader_with_outline() -> PdfReader:
    """Build a PDF with a two-level outline pointing at real pages."""
    writer = PdfWriter()
    first = writer.add_blank_page(width=200, height=200)
    second = writer.add_blank_page(width=200, height=200)
    top = writer.add_outline_item("Chapter One", first)
    writer.add_outline_item("Sub One", second, parent=top)
    buffer = BytesIO()
    writer.write(buffer)
    buffer.seek(0)
    return PdfReader(buffer)


def test_flattens_nested_outline_with_pages() -> None:
    structure = extract_structure(_reader_with_outline(), pages=_pages("a", "b"))

    assert [(entry.title, entry.depth, entry.page) for entry in structure.outline] == [
        ("Chapter One", 0, 1),
        ("Sub One", 1, 2),
    ]


def test_outline_entries_are_bounded(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(structure_mod, "_MAX_OUTLINE_ENTRIES", 2)
    writer = PdfWriter()
    pages = [writer.add_blank_page(width=200, height=200) for _ in range(3)]
    for page in pages:
        writer.add_outline_item("Item", page)
    buffer = BytesIO()
    writer.write(buffer)
    buffer.seek(0)

    structure = extract_structure(PdfReader(buffer), pages=_pages("a", "b", "c"))

    assert len(structure.outline) == 2


def test_outline_titles_are_length_capped() -> None:
    writer = PdfWriter()
    page = writer.add_blank_page(width=200, height=200)
    writer.add_outline_item("x" * 350, page)
    buffer = BytesIO()
    writer.write(buffer)
    buffer.seek(0)

    structure = extract_structure(PdfReader(buffer), pages=_pages("a"))

    assert structure.outline[0].title == "x" * 300


def test_reads_page_labels() -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.add_blank_page(width=200, height=200)
    buffer = BytesIO()
    writer.write(buffer)
    buffer.seek(0)

    structure = extract_structure(PdfReader(buffer), pages=_pages("a", "b"))

    assert structure.page_labels == ["1", "2"]


def test_first_page_title_skips_repeated_header() -> None:
    header = "Quarterly Report"
    first = _pages(f"{header}\nReal Title Line\nbody text")
    rest = _pages(f"{header}\nother content\nmore body", f"{header}\nstill more\nbody")
    structure = extract_structure(_pages_reader(), first + rest)

    assert structure.first_page_title == "Real Title Line"


def _pages_reader() -> PdfReader:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.add_blank_page(width=200, height=200)
    writer.add_blank_page(width=200, height=200)
    buffer = BytesIO()
    writer.write(buffer)
    buffer.seek(0)
    return PdfReader(buffer)


def test_first_page_title_skips_digits_roman_and_short_lines() -> None:
    text = "IV\n2024\nA\nIntroduction to RAG\nbody"
    structure = extract_structure(_pages_reader(), _pages(text))

    assert structure.first_page_title == "Introduction to RAG"


def test_first_page_title_single_page_docs_are_not_filtered() -> None:
    structure = extract_structure(_pages_reader(), _pages("Solo Title\ncontent"))

    assert structure.first_page_title == "Solo Title"


def test_first_page_title_empty_or_missing_pages_is_none() -> None:
    assert extract_structure(_pages_reader(), []).first_page_title is None
    assert extract_structure(_pages_reader(), _pages("")).first_page_title is None
