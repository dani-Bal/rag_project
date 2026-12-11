"""Merge and deduplicate extracted metadata with per-field precedence."""

from dataclasses import asdict
from pathlib import Path

from rag_project.database.metadata import Metadata

from ._text import normalise_text
from .types import InfoMetadata, ProcessedPage, StructureMetadata, XmpMetadata


def _title_from_filename(filename: str | None) -> str | None:
    """Derive a title from the file name stem, or ``None``."""
    if not filename:
        return None
    return normalise_text(Path(filename).stem.replace("_", " "))


def resolve_metadata(
    info: InfoMetadata,
    xmp: XmpMetadata | None,
    structure: StructureMetadata,
    pages: list[ProcessedPage],
    filename: str | None,
) -> Metadata:
    """Merge the three sources; XMP wins, then ``/Info``, then outline, first
    page, filename.

    ``Metadata.sources`` maps each populated field to the source that supplied
    it ("xmp", "info", "outline", "first_page", or "filename"). Empty
    collections are stored as ``None``.
    """
    xmp = xmp or XmpMetadata()
    sources: dict[str, str] = {}

    def choose[T](field: str, *candidates: tuple[T | None, str]) -> T | None:
        for value, source in candidates:
            if value is not None:
                sources[field] = source
                return value
        return None

    extra: dict[str, object] = {}
    if info.custom:
        extra["info"] = info.custom
    xmp_extra = {
        key: value
        for key, value in (
            ("rdf_xml", xmp.rdf_xml),
            ("subjects", xmp.subjects),
            ("creator_tool", xmp.creator_tool),
        )
        if value
    }
    if xmp_extra:
        extra["xmp"] = xmp_extra

    return Metadata(
        title=choose(
            "title",
            (xmp.title, "xmp"),
            (info.title, "info"),
            (structure.outline[0].title if structure.outline else None, "outline"),
            (structure.first_page_title, "first_page"),
            (_title_from_filename(filename), "filename"),
        ),
        author=choose("author", (", ".join(xmp.creators) or None, "xmp"), (info.author, "info")),
        subject=choose("subject", (xmp.description, "xmp"), (info.subject, "info")),
        keywords=choose("keywords", (xmp.keywords, "xmp"), (info.keywords, "info")),
        creator=choose("creator", (xmp.creator_tool, "xmp"), (info.creator, "info")),
        producer=choose("producer", (xmp.producer, "xmp"), (info.producer, "info")),
        language=choose("language", (xmp.language, "xmp")),
        pdf_created_at=choose("created_at", (xmp.created_at, "xmp"), (info.created_at, "info")),
        pdf_modified_at=choose("modified_at", (xmp.modified_at, "xmp"), (info.modified_at, "info")),
        page_count=len(pages),
        page_labels=structure.page_labels or None,
        outline=[asdict(entry) for entry in structure.outline] or None,
        sources=sources or None,
        extra=extra or None,
    )
