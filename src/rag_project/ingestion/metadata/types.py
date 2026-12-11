"""Data types shared across the PDF ingestion pipeline.

Phase 1 introduces the intermediate extraction types (``InfoMetadata``,
``XmpMetadata``, ``StructureMetadata``) and the resolved product
(``ResolvedMetadata``) with per-field provenance. ``to_db_metadata()`` maps the
result to the persisted metadata record, including provenance and extras.
"""

from dataclasses import dataclass, field
from datetime import datetime

from rag_project.database.metadata import Metadata


@dataclass(frozen=True)
class ProcessedPage:
    """One extracted page of a PDF.

    ``char_start``/``char_end`` index the raw page concatenation from which
    :attr:`ProcessedDocument.content` is derived; the global cleanup in
    ``ingestion.pdf.process_text`` operates across page boundaries (for example
    hyphenation joins), so the offsets can drift slightly from the final
    content when a page boundary is merged.
    """

    number: int  # 1-based page number
    text: str  # raw extracted text (fault-tolerant)
    char_start: int  # offset of this page in the raw concatenation
    char_end: int  # one past the last character


@dataclass(frozen=True)
class PageFailure:
    """A page whose content stream could not be extracted."""

    number: int  # 1-based page number
    error: str


@dataclass(frozen=True)
class InfoMetadata:
    """Normalised metadata read from the PDF ``/Info`` dictionary."""

    title: str | None = None
    author: str | None = None
    subject: str | None = None
    keywords: str | None = None
    creator: str | None = None
    producer: str | None = None
    created_at: datetime | None = None
    modified_at: datetime | None = None
    custom: dict[str, str] = field(default_factory=dict[str, str])


@dataclass(frozen=True)
class XmpMetadata:
    """Normalised metadata read from the XMP packet."""

    title: str | None = None
    description: str | None = None
    creators: list[str] = field(default_factory=list[str])
    subjects: list[str] = field(default_factory=list[str])
    language: str | None = None
    keywords: str | None = None
    producer: str | None = None
    creator_tool: str | None = None
    created_at: datetime | None = None
    modified_at: datetime | None = None
    rdf_xml: str | None = None


@dataclass(frozen=True)
class OutlineEntry:
    """A flattened bookmark; ``page`` is the 1-based page number."""

    title: str
    depth: int
    page: int | None

    def as_dict(self) -> dict[str, object]:
        """Return the JSON-serialisable form persisted in the metadata record."""
        return {"title": self.title, "depth": self.depth, "page": self.page}


@dataclass(frozen=True)
class StructureMetadata:
    """Metadata derived from the document structure and page texts."""

    outline: list[OutlineEntry] = field(default_factory=list[OutlineEntry])
    page_labels: list[str | None] = field(default_factory=list[str | None])
    first_page_title: str | None = None


@dataclass(frozen=True)
class ResolvedMetadata:
    """The merged, deduplicated metadata with per-field provenance.

    ``sources`` maps each resolved field name to the extraction source that
    supplied it ("xmp", "info", "outline", "first_page", or "filename").
    Only fields that were actually populated appear in ``sources``.
    """

    title: str | None = None
    author: str | None = None
    subject: str | None = None
    keywords: str | None = None
    creator: str | None = None
    producer: str | None = None
    language: str | None = None
    created_at: datetime | None = None
    modified_at: datetime | None = None
    page_count: int | None = None
    file_size_bytes: int | None = None
    page_labels: list[str | None] = field(default_factory=list[str | None])
    outline: list[OutlineEntry] = field(default_factory=list[OutlineEntry])
    sources: dict[str, str] = field(default_factory=dict[str, str])
    extra: dict[str, object] = field(default_factory=dict[str, object])

    def to_db_metadata(self) -> Metadata:
        """Map to the persisted metadata record, including provenance and extras."""
        return Metadata(
            title=self.title,
            author=self.author,
            subject=self.subject,
            keywords=self.keywords,
            pdf_created_at=self.created_at,
            page_count=self.page_count,
            file_size_bytes=self.file_size_bytes,
            creator=self.creator,
            producer=self.producer,
            pdf_modified_at=self.modified_at,
            language=self.language,
            page_labels=list(self.page_labels) or None,
            outline=[entry.as_dict() for entry in self.outline] or None,
            sources=dict(self.sources) or None,
            extra=dict(self.extra) or None,
        )
