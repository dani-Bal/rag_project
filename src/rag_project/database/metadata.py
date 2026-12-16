from dataclasses import dataclass
from datetime import datetime


@dataclass
class Metadata:
    """Document metadata as persisted in the ``pdf_metadata`` table.

    The typed fields are the query surface (title, author, dates, language);
    ``page_labels``/``outline``/``sources``/``extra`` keep derived and raw
    values that are useful for citations and auditing but do not deserve a
    column each. All fields are optional: extraction degrades per field.
    """

    title: str | None = None
    author: str | None = None
    subject: str | None = None
    keywords: str | None = None
    pdf_created_at: datetime | None = None
    page_count: int | None = None
    file_size_bytes: int | None = None
    creator: str | None = None
    producer: str | None = None
    pdf_modified_at: datetime | None = None
    language: str | None = None
    page_labels: list[str | None] | None = None
    outline: list[dict[str, object]] | None = None
    sources: dict[str, str] | None = None
    extra: dict[str, object] | None = None
    extracted_at: datetime | None = None
