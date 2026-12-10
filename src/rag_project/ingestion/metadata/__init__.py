"""Metadata extraction for PDF documents (Phase 1).

Public API: ``extract_info`` (``/Info``), ``extract_xmp`` (XMP packet),
``extract_structure`` (outline/page labels/title hint), ``resolve_metadata``
(merged result with per-field provenance), and the shared types.
"""

from .info import extract_info
from .resolve import resolve_metadata
from .structure import extract_structure
from .types import (
    InfoMetadata,
    OutlineEntry,
    PageFailure,
    ProcessedPage,
    ResolvedMetadata,
    StructureMetadata,
    XmpMetadata,
)
from .xmp import extract_xmp

__all__ = [
    "InfoMetadata",
    "OutlineEntry",
    "PageFailure",
    "ProcessedPage",
    "ResolvedMetadata",
    "StructureMetadata",
    "XmpMetadata",
    "extract_info",
    "extract_structure",
    "extract_xmp",
    "resolve_metadata",
]
