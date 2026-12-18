"""Data types shared across the PDF ingestion pipeline.

The intermediate extraction types (``InfoMetadata``, ``XmpMetadata``,
``StructureMetadata``) are merged by ``resolve.resolve_metadata`` into the
persisted ``rag_project.database.metadata.Metadata``.
"""

from dataclasses import dataclass, field
from datetime import datetime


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


@dataclass(frozen=True)
class StructureMetadata:
    """Metadata derived from the document structure and page texts."""

    outline: list[OutlineEntry] = field(default_factory=list[OutlineEntry])
    page_labels: list[str | None] = field(default_factory=list[str | None])
    first_page_title: str | None = None
