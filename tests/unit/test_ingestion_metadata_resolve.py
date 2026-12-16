"""Unit tests for ``rag_project.ingestion.metadata.resolve.resolve_metadata``."""

from datetime import UTC, datetime

from rag_project.database.metadata import Metadata
from rag_project.ingestion.metadata.resolve import resolve_metadata
from rag_project.ingestion.metadata.types import (
    InfoMetadata,
    OutlineEntry,
    ProcessedPage,
    StructureMetadata,
    XmpMetadata,
)


def _sources(metadata: Metadata) -> dict[str, str]:
    return metadata.sources or {}


PAGE_ONE = ProcessedPage(number=1, text="Intro paragraph", char_start=0, char_end=14)


def _structure(
    outline: list[OutlineEntry] | None = None, first_page_title: str | None = None
) -> StructureMetadata:
    return StructureMetadata(
        outline=outline or [],
        page_labels=["1"],
        first_page_title=first_page_title,
    )


def test_xmp_wins_and_info_fills_missing() -> None:
    xmp = XmpMetadata(title="XMP Title", creators=["Alice"], subjects=[], language="en")
    info = InfoMetadata(title="Info Title", author="An Author", subject="Info Subject")

    resolved = resolve_metadata(info, xmp, _structure(), [PAGE_ONE], filename="doc.pdf")

    assert resolved.title == "XMP Title"
    assert resolved.author == "Alice"
    assert resolved.subject == "Info Subject"
    assert resolved.language == "en"
    assert _sources(resolved)["title"] == "xmp"
    assert _sources(resolved)["author"] == "xmp"
    assert _sources(resolved)["subject"] == "info"
    assert _sources(resolved)["language"] == "xmp"
    assert resolved.page_count == 1


def test_outline_precedes_first_page_precedes_filename() -> None:
    with_outline = resolve_metadata(
        InfoMetadata(),
        None,
        _structure(
            outline=[OutlineEntry(title="Bookmarked", depth=0, page=1)],
            first_page_title="Page One Title",
        ),
        [PAGE_ONE],
        filename="doc.pdf",
    )
    with_first_page = resolve_metadata(
        InfoMetadata(),
        None,
        _structure(first_page_title="Page One Title"),
        [PAGE_ONE],
        filename="doc.pdf",
    )
    with_filename = resolve_metadata(
        InfoMetadata(),
        None,
        _structure(),
        [PAGE_ONE],
        filename="annual_report.pdf",
    )

    assert with_outline.title == "Bookmarked"
    assert _sources(with_outline)["title"] == "outline"
    assert with_first_page.title == "Page One Title"
    assert _sources(with_first_page)["title"] == "first_page"
    assert with_filename.title == "annual report"
    assert _sources(with_filename)["title"] == "filename"


def test_keywords_producer_creator_and_dates_prefer_xmp() -> None:
    xmp = XmpMetadata(
        title="T",
        keywords="xmp kw",
        producer="X Producer",
        creator_tool="X Tool",
        created_at=None,
        modified_at=None,
    )
    info = InfoMetadata(title="T", keywords="info kw", producer="I Producer", creator="I Creator")

    resolved = resolve_metadata(info, xmp, _structure(), [PAGE_ONE], filename=None)

    assert resolved.keywords == "xmp kw"
    assert resolved.producer == "X Producer"
    assert resolved.creator == "X Tool"
    assert _sources(resolved)["keywords"] == "xmp"
    assert _sources(resolved)["producer"] == "xmp"
    assert _sources(resolved)["creator"] == "xmp"


def test_date_precedence_and_provenance() -> None:
    created = datetime(2023, 1, 1, tzinfo=UTC)
    modified = datetime(2024, 1, 1, tzinfo=UTC)
    resolved = resolve_metadata(
        InfoMetadata(created_at=created, modified_at=created),
        XmpMetadata(modified_at=modified),
        _structure(),
        [PAGE_ONE],
        filename=None,
    )

    assert resolved.pdf_created_at == created
    assert resolved.pdf_modified_at == modified
    assert _sources(resolved)["created_at"] == "info"
    assert _sources(resolved)["modified_at"] == "xmp"


def test_missing_dates_are_omitted_from_sources() -> None:
    info = InfoMetadata(title="T", created_at=None, modified_at=None)

    resolved = resolve_metadata(info, None, _structure(), [PAGE_ONE], filename="doc.pdf")

    assert resolved.title == "T"
    assert "created_at" not in _sources(resolved)
    assert "modified_at" not in _sources(resolved)


def test_empty_inputs_yield_empty_sources_and_extra() -> None:
    resolved = resolve_metadata(InfoMetadata(), None, _structure(), [PAGE_ONE], filename=None)

    assert resolved.title is None
    assert resolved.sources is None
    assert resolved.extra is None


def test_custom_info_keys_land_in_extra() -> None:
    info = InfoMetadata(title="T", custom={"owner": "team-a"})

    resolved = resolve_metadata(info, None, _structure(), [PAGE_ONE], filename=None)

    assert resolved.extra == {"info": {"owner": "team-a"}}
