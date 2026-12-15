"""Unit tests for PDF metadata extraction.

Phase 0 hardening of ``get_pdf_metadata``: typed keywords, safe date parsing,
sentinel normalisation, and safe decoding of byte-string values.
"""

from datetime import UTC, datetime
from io import BytesIO

import pytest
from pypdf import PdfReader, PdfWriter
from pypdf.generic import ByteStringObject, NameObject

from rag_project.database.process_pdf import get_pdf_metadata


def _read_pdf_with_metadata(metadata: dict[str, str]) -> PdfReader:
    """Build a single-page PDF carrying an ``/Info`` dictionary."""
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.add_metadata(metadata)
    buffer = BytesIO()
    writer.write(buffer)
    buffer.seek(0)
    return PdfReader(buffer)


def test_extracts_info_fields() -> None:
    reader = _read_pdf_with_metadata(
        {
            "/Title": "A Title",
            "/Author": "An Author",
            "/Subject": "A Subject",
            "/Keywords": "k1,k2",
            "/CreationDate": "D:20240101120000Z",
        }
    )

    metadata = get_pdf_metadata(reader, file_size=1234)

    assert metadata.title == "A Title"
    assert metadata.author == "An Author"
    assert metadata.subject == "A Subject"
    assert metadata.keywords == "k1,k2"
    assert metadata.pdf_created_at == datetime(2024, 1, 1, 12, 0, tzinfo=UTC)
    assert metadata.page_count == 1
    assert metadata.file_size_bytes == 1234


def test_missing_info_yields_only_counts() -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buffer = BytesIO()
    writer.write(buffer)
    buffer.seek(0)

    metadata = get_pdf_metadata(PdfReader(buffer), file_size=42)

    assert metadata.title is None
    assert metadata.author is None
    assert metadata.subject is None
    assert metadata.keywords is None
    assert metadata.pdf_created_at is None
    assert metadata.page_count == 1
    assert metadata.file_size_bytes == 42


@pytest.mark.parametrize(
    "value",
    ["", "(unspecified)", "unspecified", "unknown", "untitled", "none", "null", "n/a", "  N/A  "],
)
def test_sentinel_values_are_treated_as_missing(value: str) -> None:
    reader = _read_pdf_with_metadata({"/Title": value, "/Author": value})

    metadata = get_pdf_metadata(reader, file_size=0)

    assert metadata.title is None
    assert metadata.author is None


def test_control_characters_and_whitespace_are_normalised() -> None:
    reader = _read_pdf_with_metadata({"/Title": "Title \x00 with \u0007junk\r\n  and  spaces"})

    metadata = get_pdf_metadata(reader, file_size=0)

    assert metadata.title == "Title with junk and spaces"


def test_malformed_creation_date_does_not_raise() -> None:
    reader = _read_pdf_with_metadata({"/CreationDate": "not-a-date"})

    metadata = get_pdf_metadata(reader, file_size=0)

    assert metadata.pdf_created_at is None


def test_byte_string_author_is_decoded() -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.add_metadata({"/Title": "T"})
    buffer = BytesIO()
    writer.write(buffer)
    buffer.seek(0)
    reader = PdfReader(buffer)
    # Simulate a producer that writes a UTF-16BE byte string; pypdf exposes the
    # value from ``/Info`` as a ``ByteStringObject`` (a ``bytes`` subclass). The
    # mutation lives in the trailer dictionary because ``PdfReader.metadata``
    # builds a fresh copy on every access.
    info_dict = reader.trailer.get("/Info")
    if info_dict is not None and hasattr(info_dict, "get_object"):
        info_dict = info_dict.get_object()
    assert info_dict is not None
    info_dict[NameObject("/Author")] = ByteStringObject(
        b"\xfe\xff" + "R\u00e9mi J\u00e4ger".encode("utf-16-be")
    )

    metadata = get_pdf_metadata(reader, file_size=0)

    assert metadata.author == "R\u00e9mi J\u00e4ger"
