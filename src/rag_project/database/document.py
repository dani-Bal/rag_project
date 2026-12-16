from dataclasses import dataclass, field

from rag_project.ingestion.metadata.types import ProcessedPage

from .metadata import Metadata


@dataclass
class ProcessedDocument:
    content: str
    metadata: Metadata
    original_file: bytes | None = None
    pages: list[ProcessedPage] = field(default_factory=list[ProcessedPage])
