# Autor: Carsten Ostlender, 2026
# Autor: Carsten Ostlender, 2026
import logging
import re
from collections.abc import Callable
from datetime import datetime
from io import BytesIO

from ftfy import fix_text
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from .document import ProcessedDocument
from .metadata import Metadata

logger = logging.getLogger(__name__)

# Values that mean "no metadata present" in real-world PDFs, matched
# case-insensitively after whitespace normalisation.
_SENTINEL_VALUES = frozenset(
    {"", "(unspecified)", "unspecified", "unknown", "untitled", "none", "null", "n/a"}
)

# Hard cap for a single metadata text field to keep untrusted values bounded.
_MAX_METADATA_LENGTH = 1000


# Für alle: Verschiedene .doc Dokumente raussuchen und hochladen
# Weitere Verarbeitungsschritte?
def process_pdf(pdf_data: bytes) -> ProcessedDocument:

    reader = PdfReader(BytesIO(pdf_data))
    text = ""
    page_texts: list[str] = []
    # todo: Tabellenextraktion?

    for page_number, page in enumerate(reader.pages, start=1):
        # One corrupt page must not fail the whole document.
        try:
            page_text = page.extract_text() or ""
        except (PdfReadError, ValueError) as exc:
            logger.warning("Failed to extract text from page %s: %s", page_number, exc)
            page_text = ""
        page_texts.append(page_text)

    text = "\n".join(page_texts)
    # Unicode Fehler korrigieren
    # print("Vor dem Fix: " + text)

    text = process_text(text)
    metadata = get_pdf_metadata(reader, len(pdf_data))
    # Tabelle extrahieren

    # print("Nach  dem Fix: " + text)
    document = ProcessedDocument(text, metadata, pdf_data)

    return document


def get_pdf_metadata(reader: PdfReader, file_size: int) -> Metadata:
    info = reader.metadata

    metadata = Metadata(
        title=_get_text(info.title_raw) if info else None,
        author=_get_text(info.author_raw) if info else None,
        subject=_get_text(info.subject_raw) if info else None,
        keywords=_get_keywords(info) if info else None,
        pdf_created_at=_safe_date(lambda: info.creation_date) if info else None,
        page_count=len(reader.pages),
        file_size_bytes=file_size,
    )

    return metadata


def _safe_date(factory: Callable[[], datetime | None]) -> datetime | None:
    """Call ``factory``, downgrading a malformed PDF date to ``None``."""
    try:
        return factory()
    except ValueError:
        logger.warning("Invalid PDF date; ignoring")
        return None


def _get_keywords(info: object) -> str | None:
    """Return the normalised ``/Keywords`` string.

    ``DocumentInformation.keywords`` reports the raw value through pypdf's
    ``_get_text``, which renders byte strings as a ``b'...'`` repr. Reading the
    raw value and decoding it ourselves handles both text and byte strings.
    """
    keywords_raw = getattr(info, "keywords_raw", None)
    return _get_text(keywords_raw)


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


def process_text(text: str) -> str:
    # Unicode Fehler korrigieren
    text = fix_text(text)

    # Worttrennungen korregieren:
    text = re.sub(r"(?<=[A-Za-zÄÖÜäöüß])-\n(?=[a-zäöü])", "", text)
    # Absätze entfernen
    text = re.sub(r"\n(?:[ \t]*\n)+", "\n\n", text)

    # Überflüssige Leerzeichen  Entfernen
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = text.strip()

    return text
