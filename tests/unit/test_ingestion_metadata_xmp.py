"""Unit tests for ``rag_project.ingestion.metadata.xmp.extract_xmp``."""

from datetime import UTC, datetime
from io import BytesIO

from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, NameObject

from rag_project.ingestion.metadata.xmp import extract_xmp

_FULL_XMP = b"""<?xpacket begin="\xef\xbb\xbf" id="W5M0MpCehiHzreSzNTczkc9d"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/">
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
<rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:title><rdf:Alt><rdf:li xml:lang="x-default">XMP Title</rdf:li></rdf:Alt></dc:title>
<dc:creator><rdf:Seq><rdf:li>Alice</rdf:li><rdf:li>Bob</rdf:li></rdf:Seq></dc:creator>
<dc:description><rdf:Alt><rdf:li xml:lang="x-default">XMP Desc</rdf:li></rdf:Alt></dc:description>
<dc:subject><rdf:Bag><rdf:li>topic-a</rdf:li><rdf:li>topic-b</rdf:li></rdf:Bag></dc:subject>
<dc:language><rdf:Bag><rdf:li>en</rdf:li></rdf:Bag></dc:language>
</rdf:Description>
<rdf:Description rdf:about="" xmlns:pdf="http://ns.adobe.com/pdf/1.3/">
<pdf:Keywords>pdf kw</pdf:Keywords>
<pdf:Producer>Test Producer</pdf:Producer>
</rdf:Description>
<rdf:Description rdf:about="" xmlns:xmp="http://ns.adobe.com/xap/1.0/">
<xmp:CreateDate>2023-06-01T10:30:00Z</xmp:CreateDate>
<xmp:ModifyDate>2023-06-02T11:45:00Z</xmp:ModifyDate>
<xmp:CreatorTool>MyTool</xmp:CreatorTool>
</rdf:Description>
</rdf:RDF>
</x:xmpmeta>"""

_BAD_XMP = b"""<!DOCTYPE x <!ENTITY xxe SYSTEM 'file:///etc/passwd'>><x>&xxe;</x>"""


def _reader_with_xmp(xmp: bytes) -> PdfReader:
    """Build a PDF whose catalog carries an XMP metadata stream."""
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    stream = DecodedStreamObject()
    stream.set_data(xmp)
    stream[NameObject("/Type")] = NameObject("/Metadata")
    stream[NameObject("/Subtype")] = NameObject("/XML")
    writer._root_object[NameObject("/Metadata")] = stream
    buffer = BytesIO()
    writer.write(buffer)
    buffer.seek(0)
    return PdfReader(buffer)


def test_reads_all_xmp_fields() -> None:
    xmp = extract_xmp(_reader_with_xmp(_FULL_XMP))

    assert xmp is not None
    assert xmp.title == "XMP Title"
    assert xmp.description == "XMP Desc"
    assert xmp.creators == ["Alice", "Bob"]
    assert xmp.subjects == ["topic-a", "topic-b"]
    assert xmp.language == "en"
    assert xmp.keywords == "pdf kw"
    assert xmp.producer == "Test Producer"
    assert xmp.creator_tool == "MyTool"
    assert xmp.created_at == datetime(2023, 6, 1, 10, 30, tzinfo=UTC)
    assert xmp.modified_at == datetime(2023, 6, 2, 11, 45, tzinfo=UTC)
    assert xmp.rdf_xml is not None
    assert "XMP Title" in xmp.rdf_xml


def test_no_xmp_packet_returns_none() -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buffer = BytesIO()
    writer.write(buffer)
    buffer.seek(0)

    assert extract_xmp(PdfReader(buffer)) is None


def test_invalid_xmp_is_ignored() -> None:
    xmp = extract_xmp(_reader_with_xmp(_BAD_XMP))

    assert xmp is None


def test_language_alternatives_fallback_to_first_value() -> None:
    xmp = extract_xmp(
        _reader_with_xmp(
            b'<?xpacket begin="\xef\xbb\xbf" id="W5M0MpCehiHzreSzNTczkc9d"?>'
            b'<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="'
            b'http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
            b'<rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/">'
            b'<dc:title><rdf:Alt><rdf:li xml:lang="de">Titel</rdf:li></rdf:Alt></dc:title>'
            b'<dc:description><rdf:Alt><rdf:li xml:lang="de">Beschreibung</rdf:li></rdf:Alt>'
            b"</dc:description></rdf:Description></rdf:RDF></x:xmpmeta>"
        )
    )

    assert xmp is not None
    assert xmp.title == "Titel"
    assert xmp.description == "Beschreibung"


def test_utc_normalisation_of_naive_xmp_dates() -> None:
    xmp = extract_xmp(
        _reader_with_xmp(
            b'<?xpacket begin="\xef\xbb\xbf" id="W5M0MpCehiHzreSzNTczkc9d"?>'
            b'<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="'
            b'http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
            b'<rdf:Description rdf:about="" xmlns:xmp="http://ns.adobe.com/xap/1.0/">'
            b"<xmp:CreateDate>2023-06-01T10:30:00Z</xmp:CreateDate></rdf:Description>"
            b"</rdf:RDF></x:xmpmeta>"
        )
    )

    assert xmp is not None
    assert xmp.created_at == datetime(2023, 6, 1, 10, 30, tzinfo=UTC)
