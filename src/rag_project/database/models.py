"""All ORM models for interaction with the database."""

from datetime import UTC, datetime

from pgvector.sqlalchemy import VECTOR
from sqlalchemy import BigInteger, ForeignKey, Index, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, MappedAsDataclass, mapped_column, relationship
from sqlalchemy.sql.sqltypes import DateTime
from sqlalchemy.types import LargeBinary

from rag_project.config import get_settings
from rag_project.database.metadata import Metadata


class Base(MappedAsDataclass, DeclarativeBase):
    pass


class Chunk(Base):
    """Model a chunk of document stored in the database."""

    VECTOR_DIMENSIONS = get_settings().vector_length
    __tablename__ = "chunks"

    __table_args__ = (
        UniqueConstraint("run_id", "chunk_index", name="unique_run_chunk_index"),
        Index("idx_chunks_run_id", "run_id"),
        Index(
            "idx_document_chunks_bm25",
            "id",
            "content",
            postgresql_using="paradedb",
            postgresql_with={"key_field": "id"},
        ),
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, init=False)
    run_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("chunking_runs.id", ondelete="CASCADE"), nullable=False
    )
    chunk_index: Mapped[int] = mapped_column(nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[int | None] = mapped_column(nullable=True)
    embedding: Mapped[list[float] | None] = mapped_column(VECTOR(VECTOR_DIMENSIONS))
    page_start: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    page_end: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)


class ChunkingRun(Base):
    """Model a chunking run stored in the database."""

    __tablename__ = "chunking_runs"

    __table_args__ = (Index("idx_chunking_runs_document_id", "document_id"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, init=False)
    document_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    )
    strategy: Mapped[str] = mapped_column(String(50), nullable=False)

    embedding_model: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=True, default=None
    )
    parameters: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, server_default="{}", default_factory=lambda: {}
    )


class Document(Base):
    """Model a document stored in the database."""

    __tablename__ = "documents"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, init=False)
    metadata_record: Mapped["MetaData"] = relationship(
        cascade="all, delete-orphan", single_parent=True, back_populates="document"
    )

    filename: Mapped[str] = mapped_column(Text, nullable=False)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    original_file: Mapped[bytes | None] = mapped_column(
        LargeBinary,
        nullable=True,
    )
    created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=True, default=None
    )


class MetaData(Base):
    """Model metadata for a document stored in the database."""

    __tablename__ = "pdf_metadata"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, init=False)
    document_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        init=False,
    )
    title: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    author: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    subject: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    keywords: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    page_count: Mapped[int | None] = mapped_column(nullable=True, default=None)
    file_size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True, default=None)
    document: Mapped["Document"] = relationship(
        back_populates="metadata_record",
        init=False,
    )
    pdf_created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )
    creator: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    producer: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    pdf_modified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )
    language: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    page_labels: Mapped[list[str | None] | None] = mapped_column(JSONB, nullable=True, default=None)
    outline: Mapped[list[dict[str, object]] | None] = mapped_column(
        JSONB, nullable=True, default=None
    )
    sources: Mapped[dict[str, str] | None] = mapped_column(JSONB, nullable=True, default=None)
    extra: Mapped[dict[str, object] | None] = mapped_column(JSONB, nullable=True, default=None)
    extracted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )

    @classmethod
    def from_metadata(cls, metadata: Metadata, document_id: int | None = None) -> "MetaData":
        """Build a record from the extraction result.

        ``document_id`` can be omitted when the record is attached through
        ``Document.metadata_record``; SQLAlchemy then fills the foreign key on
        flush. ``extracted_at`` falls back to the current UTC time.
        """
        record = cls(
            title=metadata.title,
            author=metadata.author,
            subject=metadata.subject,
            keywords=metadata.keywords,
            page_count=metadata.page_count,
            file_size_bytes=metadata.file_size_bytes,
            pdf_created_at=metadata.pdf_created_at,
            creator=metadata.creator,
            producer=metadata.producer,
            pdf_modified_at=metadata.pdf_modified_at,
            language=metadata.language,
            page_labels=metadata.page_labels,
            outline=metadata.outline,
            sources=metadata.sources,
            extra=metadata.extra,
            extracted_at=metadata.extracted_at or datetime.now(UTC),
        )
        if document_id is not None:
            record.document_id = document_id
        return record
