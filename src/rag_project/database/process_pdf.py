# Autor: Carsten Ostlender, 2026
"""Compatibility re-export of the PDF ingestion pipeline.

Phase 1 moved the PDF pipeline to ``rag_project.ingestion.pdf``; this module
keeps the historical import path working. New code should import from
``rag_project.ingestion.pdf`` instead.
"""

from rag_project.ingestion.metadata._text import normalise_text
from rag_project.ingestion.pdf import (
    extract_pages,
    extract_pdf,
    get_pdf_metadata,
    process_pdf,
    process_text,
)

__all__ = [
    "extract_pdf",
    "extract_pages",
    "get_pdf_metadata",
    "normalise_text",
    "process_pdf",
    "process_text",
]
