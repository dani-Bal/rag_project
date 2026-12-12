"""End-to-end unit tests for ``rag_project.ingestion.pdf``."""

from io import BytesIO

import pytest
from pypdf import PdfWriter
from pypdf._page import PageObject
from pypdf.errors import PdfReadError
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject, NumberObject

from rag_project.database.process_pdf import process_pdf as legacy_process_pdf
from rag_project.ingestion.pdf import extract_pages, extract_pdf

_XMP = b"""<?xpacket begin="\xef\xbb\xbf" id="W5M0MpCehiHzreSzNTczkc9d"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
<rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:title><rdf:Alt><rdf:li xml:lang="x-default">XMP Title</rdf:li></rdf:Alt></dc:title>
<dc:creator><rdf:Seq><rdf:li>Alice</rdf:li></rdf:Seq></dc:creator>
</rdf:Description>
<rdf:Description rdf:about="" xmlns:xmp="http://ns.adobe.com/xap/1.0/">
<xmp:CreateDate>2023-06-01T10:30:00Z</xmp:CreateDate>
</rdf:Description>
</rdf:RDF></x:xmpmeta>"""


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


def _write_pdf(
    metadata: dict[str, str] | None, texts: list[str], xmp: bytes | None = None
) -> bytes:
    writer = PdfWriter()
    if metadata:
        writer.add_metadata(metadata)
    for text in texts:
        _add_text_page(writer, text)
    if xmp is not None:
        stream = DecodedStreamObject()
        stream.set_data(xmp)
        stream[NameObject("/Type")] = NameObject("/Metadata")
        stream[NameObject("/Subtype")] = NameObject("/XML")
        writer._root_object[NameObject("/Metadata")] = stream
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def test_extract_pdf_matches_legacy_pipeline() -> None:
    pdf_bytes = _write_pdf(
        metadata={"/Title": "A Title", "/Author": "An Author"},
        texts=["First page text", "Second page text"],
    )

    document = extract_pdf(pdf_bytes)
    legacy = legacy_process_pdf(pdf_bytes)

    assert document.content == legacy.content == "First page text\nSecond page text"
    assert document.metadata.title == legacy.metadata.title == "A Title"
    assert document.metadata.author == legacy.metadata.author == "An Author"
    assert document.metadata.page_count == legacy.metadata.page_count == 2


def test_extract_pdf_produces_page_map() -> None:
    pdf_bytes = _write_pdf(metadata=None, texts=["alpha", "beta"])

    document = extract_pdf(pdf_bytes)

    assert [page.number for page in document.pages] == [1, 2]
    assert [page.text for page in document.pages] == ["alpha", "beta"]
    assert document.pages[0].char_start == 0
    assert document.pages[0].char_end == 5
    assert document.pages[1].char_start == 6  # len("alpha") + 1 for the join separator
    assert document.pages[1].char_end == 10


def test_extract_pdf_reads_xmp_only_document() -> None:
    pdf_bytes = _write_pdf(metadata=None, texts=["content"], xmp=_XMP)

    document = extract_pdf(pdf_bytes)

    assert document.metadata.title == "XMP Title"
    assert document.metadata.author == "Alice"


def test_xmp_beats_info_on_title() -> None:
    pdf_bytes = _write_pdf(
        metadata={"/Title": "Info Title", "/Author": "Info Author"},
        texts=["content"],
        xmp=_XMP,
    )

    document = extract_pdf(pdf_bytes)

    assert document.metadata.title == "XMP Title"
    assert document.metadata.author == "Alice"


def test_unsupported_xmp_stream_filter_keeps_info_metadata() -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.add_metadata({"/Title": "Info Title"})
    stream = DecodedStreamObject()
    stream.set_data(b"invalid stream")
    stream[NameObject("/Filter")] = NumberObject(42)
    writer._root_object[NameObject("/Metadata")] = writer._add_object(stream)
    buffer = BytesIO()
    writer.write(buffer)

    document = extract_pdf(buffer.getvalue())

    assert document.metadata.title == "Info Title"
    assert document.metadata.sources is not None
    assert document.metadata.sources["title"] == "info"


def test_malformed_info_dictionary_keeps_xmp_metadata() -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer._info_obj = writer._add_object(NumberObject(5))
    stream = DecodedStreamObject()
    stream.set_data(_XMP)
    stream[NameObject("/Type")] = NameObject("/Metadata")
    stream[NameObject("/Subtype")] = NameObject("/XML")
    writer._root_object[NameObject("/Metadata")] = stream
    buffer = BytesIO()
    writer.write(buffer)

    document = extract_pdf(buffer.getvalue())

    assert document.metadata.title == "XMP Title"
    assert document.metadata.author == "Alice"
    assert document.metadata.sources is not None
    assert document.metadata.sources["title"] == "xmp"


def test_malformed_xmp_property_keeps_info_and_other_xmp_fields() -> None:
    xmp = b"""<x:xmpmeta xmlns:x="adobe:ns:meta/">
    <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
    <rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/"
      dc:title="Malformed for pypdf">
      <dc:creator><rdf:Seq><rdf:li>Alice</rdf:li></rdf:Seq></dc:creator>
    </rdf:Description></rdf:RDF></x:xmpmeta>"""
    pdf_bytes = _write_pdf(metadata={"/Title": "Info Title"}, texts=["content"], xmp=xmp)

    document = extract_pdf(pdf_bytes)

    assert document.metadata.title == "Info Title"
    assert document.metadata.author == "Alice"
    assert document.metadata.sources == {"title": "info", "author": "xmp", "producer": "info"}


def test_no_metadata_document_falls_back_to_first_page() -> None:
    pdf_bytes = _write_pdf(metadata=None, texts=["Startup Pitch Deck", "more text"])

    document = extract_pdf(pdf_bytes)

    assert document.metadata.title == "Startup Pitch Deck"


def test_encrypted_pdf_keeps_rejecting() -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.encrypt("secret", algorithm="RC4-128")
    buffer = BytesIO()
    writer.write(buffer)

    with pytest.raises(PdfReadError):
        extract_pdf(buffer.getvalue())


def test_extract_pages_records_failures_and_continues(monkeypatch: pytest.MonkeyPatch) -> None:
    pdf_bytes = _write_pdf(metadata=None, texts=["first page", "second page"])
    from pypdf import PdfReader

    reader = PdfReader(BytesIO(pdf_bytes))
    original_extract_text = PageObject.extract_text

    def failing_extract_text(self: PageObject) -> str:
        if self.page_number == 1:  # 0-based: second page
            raise PdfReadError("corrupt content stream")
        return original_extract_text(self)

    monkeypatch.setattr(PageObject, "extract_text", failing_extract_text)

    pages, failures = extract_pages(reader)

    assert len(pages) == 2
    assert pages[1].text == ""
    assert len(failures) == 1
    assert failures[0].number == 2
    assert "corrupt content stream" in failures[0].error
