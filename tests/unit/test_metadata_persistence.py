"""Tests for persisting extracted metadata and ORM mapping."""

import json
from datetime import UTC, datetime

from rag_project.database.metadata import Metadata
from rag_project.database.models import MetaData
from rag_project.ingestion.metadata.types import (
    OutlineEntry,
    ResolvedMetadata,
)


def _metadata(**overrides: object) -> Metadata:
    values: dict[str, object] = {
        "title": "Title",
        "author": "Author",
        "subject": "Subject",
        "keywords": "a, b",
        "pdf_created_at": datetime(2024, 1, 2, tzinfo=UTC),
        "page_count": 3,
        "file_size_bytes": 2048,
        "creator": "Word",
        "producer": "Acrobat",
        "pdf_modified_at": datetime(2024, 2, 3, tzinfo=UTC),
        "language": "de",
        "page_labels": ["1", "2", "3"],
        "outline": [{"title": "Intro", "depth": 0, "page": 1}],
        "sources": {"title": "xmp", "author": "info"},
        "extra": {"info": {"custom": "value"}},
    }
    values.update(overrides)
    return Metadata(**values)  # type: ignore[arg-type]


class TestMetaDataFromMetadata:
    def test_copies_every_field(self) -> None:
        metadata = _metadata()
        record = MetaData.from_metadata(metadata, document_id=7)

        assert record.document_id == 7
        for name in (
            "title",
            "author",
            "subject",
            "keywords",
            "pdf_created_at",
            "page_count",
            "file_size_bytes",
            "creator",
            "producer",
            "pdf_modified_at",
            "language",
            "page_labels",
            "outline",
            "sources",
            "extra",
        ):
            assert getattr(record, name) == getattr(metadata, name), name

    def test_defaults_extracted_at_to_now(self) -> None:
        record = MetaData.from_metadata(_metadata())
        assert record.extracted_at is not None
        assert record.extracted_at.tzinfo is not None

    def test_keeps_explicit_extracted_at(self) -> None:
        timestamp = datetime(2020, 5, 6, 7, 8, tzinfo=UTC)
        record = MetaData.from_metadata(_metadata(extracted_at=timestamp))
        assert record.extracted_at == timestamp

    def test_document_id_is_optional(self) -> None:
        # Attached through Document.metadata_record, SQLAlchemy fills the FK.
        record = MetaData.from_metadata(_metadata())
        assert "document_id" not in vars(record) or record.document_id is None

    def test_jsonb_values_are_serialisable(self) -> None:
        record = MetaData.from_metadata(_metadata())
        assert json.loads(json.dumps(record.outline)) == [{"title": "Intro", "depth": 0, "page": 1}]
        assert json.loads(json.dumps(record.sources)) == {"title": "xmp", "author": "info"}
        assert json.loads(json.dumps(record.extra)) == {"info": {"custom": "value"}}


class TestResolvedMetadataToDbMetadata:
    def test_carries_provenance_and_extras(self) -> None:
        resolved = ResolvedMetadata(
            title="T",
            creator="Word",
            producer="Acrobat",
            language="de",
            created_at=datetime(2024, 1, 1, tzinfo=UTC),
            modified_at=datetime(2024, 1, 2, tzinfo=UTC),
            page_count=2,
            file_size_bytes=99,
            page_labels=["i", "1"],
            outline=[OutlineEntry(title="Intro", depth=0, page=1)],
            sources={"title": "xmp"},
            extra={"info": {"custom": "x"}},
        )

        metadata = resolved.to_db_metadata()

        assert metadata.sources == {"title": "xmp"}
        assert metadata.extra == {"info": {"custom": "x"}}
        assert metadata.page_labels == ["i", "1"]
        assert metadata.outline == [{"title": "Intro", "depth": 0, "page": 1}]
        assert metadata.creator == "Word"
        assert metadata.producer == "Acrobat"
        assert metadata.language == "de"
        assert metadata.pdf_modified_at == datetime(2024, 1, 2, tzinfo=UTC)

    def test_empty_collections_become_none(self) -> None:
        metadata = ResolvedMetadata().to_db_metadata()
        assert metadata.page_labels is None
        assert metadata.outline is None
        assert metadata.sources is None
        assert metadata.extra is None


class TestMetadataModelSchema:
    def test_metadata_columns_are_nullable(self) -> None:
        for column in MetaData.__table__.columns:
            if column.name in {"id", "document_id"}:
                continue
            assert column.nullable is True, column.name
