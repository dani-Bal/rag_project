"""Extraction of PDF ``/Info`` metadata."""

import logging

from pypdf import PdfReader
from pypdf.errors import LimitReachedError, PdfReadError

from ._text import _get_text, _safe_date
from .types import InfoMetadata

logger = logging.getLogger(__name__)

_KNOWN_INFO_KEYS = frozenset(
    {
        "/Title",
        "/Author",
        "/Subject",
        "/Keywords",
        "/Creator",
        "/Producer",
        "/CreationDate",
        "/ModDate",
    }
)

# Bound the number of custom keys collected into ``extra["info"]``.
_MAX_CUSTOM_KEYS = 20


def extract_info(reader: PdfReader) -> InfoMetadata:
    """Read and normalise the document's ``/Info`` dictionary."""
    try:
        info = reader.metadata
    except (PdfReadError, LimitReachedError, ValueError, TypeError) as exc:
        logger.warning("Could not read PDF Info metadata; ignoring: %s", exc)
        return InfoMetadata()
    if info is None:
        return InfoMetadata()

    custom: dict[str, str] = {}
    for key in info:
        if key in _KNOWN_INFO_KEYS or len(custom) >= _MAX_CUSTOM_KEYS:
            continue
        value = _get_text(info[key])
        if value is not None:
            custom[key.lstrip("/").lower()] = value

    return InfoMetadata(
        title=_get_text(info.title_raw),
        author=_get_text(info.author_raw),
        subject=_get_text(info.subject_raw),
        # ``keywords`` (typed) renders byte strings as a ``b'...'`` repr; decode the raw value.
        keywords=_get_text(info.keywords_raw),
        creator=_get_text(info.creator_raw),
        producer=_get_text(info.producer_raw),
        created_at=_safe_date(lambda: info.creation_date),
        modified_at=_safe_date(lambda: info.modification_date),
        custom=custom,
    )
