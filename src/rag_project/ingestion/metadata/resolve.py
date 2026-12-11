"""Merge and deduplicate extracted metadata with per-field precedence."""

from pathlib import Path

from ._text import normalise_text
from .types import InfoMetadata, ProcessedPage, ResolvedMetadata, StructureMetadata, XmpMetadata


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

    def choose[T](field: str, *candidates: tuple[T | None, str]) -> T | None:
        for value, source in candidates:
            if value is not None:
                sources[field] = source
                return value
        return None

    title = choose(
        "title",
        (xmp.title if xmp else None, "xmp"),
        (info.title, "info"),
        (structure.outline[0].title if structure.outline else None, "outline"),
        (structure.first_page_title, "first_page"),
        (_title_from_filename(filename), "filename"),
    )
    author = choose(
        "author",
        (", ".join(xmp.creators) if xmp and xmp.creators else None, "xmp"),
        (info.author, "info"),
    )
    subject = choose("subject", (xmp.description if xmp else None, "xmp"), (info.subject, "info"))
    keywords = choose("keywords", (xmp.keywords if xmp else None, "xmp"), (info.keywords, "info"))
    creator = choose("creator", (xmp.creator_tool if xmp else None, "xmp"), (info.creator, "info"))
    producer = choose("producer", (xmp.producer if xmp else None, "xmp"), (info.producer, "info"))
    language = choose("language", (xmp.language if xmp else None, "xmp"))
    created_at = choose(
        "created_at", (xmp.created_at if xmp else None, "xmp"), (info.created_at, "info")
    )
    modified_at = choose(
        "modified_at", (xmp.modified_at if xmp else None, "xmp"), (info.modified_at, "info")
    )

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
