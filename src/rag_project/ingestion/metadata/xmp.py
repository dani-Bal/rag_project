"""Extraction of XMP metadata from a PDF's catalog."""

import logging
from collections.abc import Callable
from datetime import UTC, datetime

from pypdf import PdfReader
from pypdf.errors import LimitReachedError, PdfReadError

from ._text import _safe_date, normalise_text
from .types import XmpMetadata

logger = logging.getLogger(__name__)

# Cap for the stored raw RDF; larger packets are skipped.
_MAX_RDF_XML_LENGTH = 100_000


def _pick_language_value(values: dict[str, str] | None) -> str | None:
    """Pick the ``x-default`` alternative or the first value of a language dict."""
    if not values:
        return None
    if "x-default" in values:
        return normalise_text(values["x-default"])
    first = next(iter(values.values()), None)
    return normalise_text(first)


def _first_language(values: list[str] | None) -> str | None:
    """Return the first normalised value of an XMP language list."""
    for value in values or []:
        cleaned = normalise_text(value)
        if cleaned is not None:
            return cleaned
    return None


def _normalise_list(values: list[str] | None) -> list[str]:
    """Normalise an XMP string list, dropping empty entries."""
    if not values:
        return []
    return [v for v in (normalise_text(v) for v in values) if v is not None]


def _to_utc(value: datetime | None) -> datetime | None:
    """Normalise pypdf's naive-XMP dates to timezone-aware UTC."""
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _read_property[T](name: str, getter: Callable[[], T]) -> T | None:
    """Ignore a malformed XMP property without losing the other fields."""
    try:
        return getter()
    except (AttributeError, TypeError, ValueError, PdfReadError, LimitReachedError) as exc:
        logger.warning("Could not read XMP %s; ignoring: %s", name, exc)
        return None


def extract_xmp(reader: PdfReader) -> XmpMetadata | None:
    """Read XMP metadata; return ``None`` when absent or unparsable.

    Invalid packets and malformed individual properties are logged and ignored
    so they cannot prevent extraction of the remaining metadata.
    """
    try:
        xmp = reader.xmp_metadata
    except (PdfReadError, LimitReachedError, ValueError, TypeError, NotImplementedError) as exc:
        logger.warning("Invalid or oversized XMP metadata; ignoring: %s", exc)
        return None
    if xmp is None:
        return None

    rdf_xml: str | None = None
    try:
        raw_xml = xmp.rdf_root.toxml()
        if len(raw_xml) <= _MAX_RDF_XML_LENGTH:
            rdf_xml = raw_xml
    except (PdfReadError, ValueError) as exc:
        logger.warning("Could not serialise XMP RDF; ignoring: %s", exc)

    return XmpMetadata(
        title=_pick_language_value(_read_property("title", lambda: xmp.dc_title)),
        description=_pick_language_value(_read_property("description", lambda: xmp.dc_description)),
        creators=_normalise_list(_read_property("creators", lambda: xmp.dc_creator)),
        subjects=_normalise_list(_read_property("subjects", lambda: xmp.dc_subject)),
        language=_first_language(_read_property("language", lambda: xmp.dc_language)),
        keywords=normalise_text(_read_property("keywords", lambda: xmp.pdf_keywords)),
        producer=normalise_text(_read_property("producer", lambda: xmp.pdf_producer)),
        creator_tool=normalise_text(_read_property("creator tool", lambda: xmp.xmp_creator_tool)),
        created_at=_to_utc(_safe_date(lambda: xmp.xmp_create_date)),
        modified_at=_to_utc(_safe_date(lambda: xmp.xmp_modify_date)),
        rdf_xml=rdf_xml,
    )
