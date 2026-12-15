"""Unit tests for ``rag_project.ingestion.metadata.info.extract_info``."""

from datetime import UTC, datetime
from io import BytesIO

import pytest
from pypdf import PdfReader, PdfWriter
from pypdf.generic import ByteStringObject, NameObject

from rag_project.ingestion.metadata.info import extract_info


def _reader(metadata: dict[str, str]) -> PdfReader:
    """Build a single-page PDF carrying an ``/Info`` dictionary."""
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.add_metadata(metadata)
    buffer = BytesIO()
    writer.write(buffer)
    buffer.seek(0)
    return PdfReader(buffer)


def test_reads_all_info_fields() -> None:
    info = extract_info(
        _reader(
            {
                "/Title": "A Title",
                "/Author": "An Author",
                "/Subject": "A Subject",
                "/Keywords": "k1,k2",
                "/Creator": "A Creator",
                "/Producer": "A Producer",
                "/CreationDate": "D:20240101120000Z",
                "/ModDate": "D:20240202090000Z",
            }
        )
    )

    assert info.title == "A Title"
    assert info.author == "An Author"
    assert info.subject == "A Subject"
    assert info.keywords == "k1,k2"
    assert info.creator == "A Creator"
    assert info.producer == "A Producer"
    assert info.created_at == datetime(2024, 1, 1, 12, 0, tzinfo=UTC)
    assert info.modified_at == datetime(2024, 2, 2, 9, 0, tzinfo=UTC)
    assert info.custom == {}


def test_missing_info_returns_empty() -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buffer = BytesIO()
    writer.write(buffer)
    buffer.seek(0)
    reader = PdfReader(buffer)
    # ``PdfWriter`` always emits an ``/Info`` with ``Producer``; delete it to
    # simulate a document produced by a tool without an info dictionary.
    del reader.trailer[NameObject("/Info")]

    info = extract_info(reader)

    assert info.title is None
    assert info.author is None
    assert info.subject is None
    assert info.keywords is None
    assert info.creator is None
    assert info.producer is None
    assert info.created_at is None
    assert info.modified_at is None
    assert info.custom == {}


@pytest.mark.parametrize(
    "value",
    ["", "(unspecified)", "unspecified", "unknown", "untitled", "none", "null", "n/a", "  N/A  "],
)
def test_sentinel_values_are_treated_as_missing(value: str) -> None:
    info = extract_info(_reader({"/Title": value, "/Author": value}))

    assert info.title is None
    assert info.author is None


def test_malformed_dates_do_not_raise() -> None:
    info = extract_info(_reader({"/CreationDate": "not-a-date", "/ModDate": "also-bad"}))

    assert info.created_at is None
    assert info.modified_at is None


def test_byte_string_author_is_decoded() -> None:
    reader = _reader({"/Title": "T"})
    # Simulate a producer that writes a UTF-16BE byte string; pypdf exposes the
    # value from ``/Info`` as a ``ByteStringObject`` (a ``bytes`` subclass).
    info_dict = reader.trailer.get("/Info")
    if info_dict is not None and hasattr(info_dict, "get_object"):
        info_dict = info_dict.get_object()
    assert info_dict is not None
    info_dict[NameObject("/Author")] = ByteStringObject(
        b"\xfe\xff" + "R\u00e9mi J\u00e4ger".encode("utf-16-be")
    )

    info = extract_info(reader)

    assert info.author == "R\u00e9mi J\u00e4ger"


def test_custom_keys_are_collected() -> None:
    info = extract_info(_reader({"/CustomField": "custom value", "/Pages": "42"}))

    assert info.custom == {"customfield": "custom value", "pages": "42"}
