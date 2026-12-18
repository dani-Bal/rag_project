"""Shared text helpers for PDF metadata extraction.

These helpers normalise raw pypdf values into clean, bounded strings. They are
internal to the ``ingestion.metadata`` package; ``database.process_pdf``
re-exports the public ones for backwards compatibility.
"""

import logging
import re
from collections.abc import Callable
from datetime import datetime

from ftfy import fix_text

logger = logging.getLogger(__name__)

# Values that mean "no metadata present" in real-world PDFs, matched
# case-insensitively after whitespace normalisation.
_SENTINEL_VALUES = frozenset(
    {"", "(unspecified)", "unspecified", "unknown", "untitled", "none", "null", "n/a"}
)

# Hard cap for a single metadata text field to keep untrusted values bounded.
_MAX_METADATA_LENGTH = 1000


def normalise_text(text: str | None) -> str | None:
    """Clean a metadata string; return ``None`` when it carries no usable value."""
    if text is None:
        return None
    text = fix_text(text)
    # Strip NUL bytes and other control characters, then collapse whitespace.
    text = "".join(character for character in text if character.isprintable())
    text = re.sub(r"\s+", " ", text).strip()
    if text.lower() in _SENTINEL_VALUES:
        return None
    return text[:_MAX_METADATA_LENGTH] or None


def _get_text(raw: object) -> str | None:
    """Decode a raw pypdf metadata value into a normalised string, or ``None``.

    pypdf exposes binary metadata values as ``ByteStringObject``, a ``bytes``
    subclass; ``str()`` would produce a ``b'...'`` repr instead of text.
    """
    if raw is None:
        return None
    if isinstance(raw, bytes):
        try:
            if raw.startswith(b"\xfe\xff"):
                text = raw.decode("utf-16-be")
            elif raw.startswith(b"\xff\xfe"):
                text = raw.decode("utf-16-le")
            else:
                text = raw.decode("utf-8", errors="replace")
        except UnicodeDecodeError:
            text = raw.decode("latin-1", errors="replace")
    else:
        text = str(raw)
    return normalise_text(text)


def _safe_date(factory: Callable[[], datetime | None]) -> datetime | None:
    """Call ``factory``, downgrading a malformed PDF date to ``None``."""
    try:
        return factory()
    except ValueError:
        logger.warning("Invalid PDF date; ignoring")
        return None
