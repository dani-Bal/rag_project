"""Unit tests for the document processing entry point ``process_pdf``."""

from io import BytesIO

import pytest
from pypdf import PdfWriter
from pypdf._page import PageObject
from pypdf.errors import PdfReadError
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from rag_project.database.process_pdf import process_pdf


def _add_text_page(writer: PdfWriter, text: str) -> None:
    """Append a page whose content stream draws ``text``."""
    page = writer.add_blank_page(width=200, height=200)
    stream = DecodedStreamObject()
    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream.set_data(f"BT /F1 12 Tf 72 720 Td ({escaped}) Tj ET".encode("latin-1"))
    page[NameObject("/Contents")] = stream
    font = DictionaryObject()
    font[NameObject("/Type")] = NameObject("/Font")
    font[NameObject("/Subtype")] = NameObject("/Type1")
    font[NameObject("/BaseFont")] = NameObject("/Helvetica")
    resources = page.get("/Resources", DictionaryObject({}))
    resources[NameObject("/Font")] = DictionaryObject()
    resources[NameObject("/Font")][NameObject("/F1")] = font
    page[NameObject("/Resources")] = resources


def _write_pdf(metadata: dict[str, str] | None, texts: list[str]) -> bytes:
    writer = PdfWriter()
    if metadata:
        writer.add_metadata(metadata)
    for text in texts:
        _add_text_page(writer, text)
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def test_extracts_text_and_metadata() -> None:
    pdf_bytes = _write_pdf(
        metadata={"/Title": "A Title", "/Author": "An Author"},
        texts=["First page text", "Second page text"],
    )

    document = process_pdf(pdf_bytes)

    assert document.content == "First page text\nSecond page text"
    assert document.metadata.title == "A Title"
    assert document.metadata.author == "An Author"
    assert document.metadata.page_count == 2


def test_empty_text_page_does_not_fail() -> None:
    pdf_bytes = _write_pdf(metadata={"/Title": "T"}, texts=[""])

    document = process_pdf(pdf_bytes)

    assert document.content == ""
    assert document.metadata.title == "T"
    assert document.metadata.page_count == 1


def test_bad_page_does_not_fail_document(monkeypatch: pytest.MonkeyPatch) -> None:
    pdf_bytes = _write_pdf(
        metadata={"/Title": "T"},
        texts=["first page", "second page"],
    )
    original_extract_text = PageObject.extract_text

    def failing_extract_text(self: PageObject) -> str:
        if self.page_number == 1:  # page_number is 0-based: second page
            raise PdfReadError("corrupt content stream")
        return original_extract_text(self)

    monkeypatch.setattr(PageObject, "extract_text", failing_extract_text)

    document = process_pdf(pdf_bytes)

    assert "first page" in document.content
    assert "second page" not in document.content
    assert document.metadata.title == "T"


def test_malformed_date_pdf_still_processes() -> None:
    pdf_bytes = _write_pdf(
        metadata={"/Title": "T", "/CreationDate": "not-a-date"},
        texts=["some text"],
    )

    document = process_pdf(pdf_bytes)

    assert document.metadata.pdf_created_at is None
    assert document.metadata.title == "T"


def test_encrypted_pdf_keeps_rejecting() -> None:
    """Encrypted PDFs are out of scope.

    Per-page fault tolerance must not silently swallow the decryption error:
    an encrypted upload has to keep failing exactly as before, so the API keeps
    returning its existing ``422`` via the ``PdfReadError`` catch.
    """
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.encrypt("secret", algorithm="RC4-128")  # pure-python RC4, no cryptography dep
    buffer = BytesIO()
    writer.write(buffer)

    with pytest.raises(PdfReadError):
        process_pdf(buffer.getvalue())
