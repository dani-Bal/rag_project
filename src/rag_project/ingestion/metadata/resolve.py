"""Merge and deduplicate extracted metadata with per-field precedence."""

from pathlib import Path

from ._text import normalise_text
from .types import InfoMetadata, ProcessedPage, ResolvedMetadata, StructureMetadata, XmpMetadata


def _choose[T](candidates: list[tuple[T | None, str]]) -> tuple[T | None, str | None]:
    """Return the first populated candidate along with its source label."""
    for value, source in candidates:
        if value is not None:
            return value, source
    return None, None


def _title_from_filename(filename: str | None) -> str | None:
    """Derive a title from the file name stem, or ``None``."""
    if not filename:
        return None
    stem = Path(filename).stem
    return normalise_text(stem.replace("_", " "))


def resolve_metadata(
    info: InfoMetadata,
    xmp: XmpMetadata | None,
    structure: StructureMetadata,
    pages: list[ProcessedPage],
    filename: str | None,
) -> ResolvedMetadata:
    """Merge the three sources; XMP wins, then ``/Info``, then outline, first
    page, filename. Each populated field is recorded in ``sources`` with the
    provenance label of the value that won.
    """
    sources: dict[str, str] = {}
    extra: dict[str, object] = {}

    title, source = _choose(
        [
            (xmp.title if xmp else None, "xmp"),
            (info.title, "info"),
            (structure.outline[0].title if structure.outline else None, "outline"),
            (structure.first_page_title, "first_page"),
            (_title_from_filename(filename), "filename"),
        ]
    )
    if title is not None and source is not None:
        sources["title"] = source

    author, source = _choose(
        [
            (", ".join(xmp.creators) if xmp is not None and xmp.creators else None, "xmp"),
            (info.author, "info"),
        ]
    )
    if author is not None and source is not None:
        sources["author"] = source

    subject, source = _choose(
        [
            (xmp.description if xmp else None, "xmp"),
            (info.subject, "info"),
        ]
    )
    if subject is not None and source is not None:
        sources["subject"] = source

    keywords, source = _choose(
        [
            (xmp.keywords if xmp else None, "xmp"),
            (info.keywords, "info"),
        ]
    )
    if keywords is not None and source is not None:
        sources["keywords"] = source

    creator, source = _choose(
        [
            (xmp.creator_tool if xmp else None, "xmp"),
            (info.creator, "info"),
        ]
    )
    if creator is not None and source is not None:
        sources["creator"] = source

    producer, source = _choose(
        [
            (xmp.producer if xmp else None, "xmp"),
            (info.producer, "info"),
        ]
    )
    if producer is not None and source is not None:
        sources["producer"] = source

    language, source = _choose(
        [
            (xmp.language if xmp else None, "xmp"),
        ]
    )
    if language is not None and source is not None:
        sources["language"] = source

    created_at, source = _choose(
        [
            (xmp.created_at if xmp else None, "xmp"),
            (info.created_at, "info"),
        ]
    )
    if created_at is not None and source is not None:
        sources["created_at"] = source

    modified_at, source = _choose(
        [
            (xmp.modified_at if xmp else None, "xmp"),
            (info.modified_at, "info"),
        ]
    )
    if modified_at is not None and source is not None:
        sources["modified_at"] = source

    if info.custom:
        extra["info"] = info.custom
    if xmp is not None:
        xmp_extra: dict[str, object] = {}
        if xmp.rdf_xml is not None:
            xmp_extra["rdf_xml"] = xmp.rdf_xml
        if xmp.subjects:
            xmp_extra["subjects"] = xmp.subjects
        if xmp.creator_tool is not None:
            xmp_extra["creator_tool"] = xmp.creator_tool
        if xmp_extra:
            extra["xmp"] = xmp_extra

    return ResolvedMetadata(
        title=title,
        author=author,
        subject=subject,
        keywords=keywords,
        creator=creator,
        producer=producer,
        language=language,
        created_at=created_at,
        modified_at=modified_at,
        page_count=len(pages),
        page_labels=structure.page_labels,
        outline=structure.outline,
        sources=sources,
        extra=extra,
    )
