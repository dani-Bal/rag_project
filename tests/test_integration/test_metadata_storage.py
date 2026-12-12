"""Integration tests for metadata persistence.

Requires the ParadeDB-compatible PostgreSQL described in
``docs/PDF_METADATA_EXTRACTION_STATUS.md`` (``DB_*`` environment variables).
Chunks are built directly to avoid calling an embeddings endpoint.
"""

import os
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import URL, Engine, create_engine, select, text
from sqlalchemy.orm import Session

from rag_project.database.chunking import ChunkingStrategy, _chunk_fixed_size
from rag_project.database.database import (
    bootstrap_database,
    insert_document_into_database,
)
from rag_project.database.models import Document, MetaData
from rag_project.ingestion.pdf import extract_pdf

pytestmark = pytest.mark.integration

SEED_PDF = (
    Path(__file__).resolve().parents[2]
    / "seed_documents"
    / "Thema 2 - Intelligent RAG Evaluation Platform Entwicklung und Evaluation vertrauenswürdiger KI-Wissensassistenten.pdf"
)


@pytest.fixture(scope="module")
def engine_for_testing() -> Iterator[Engine]:
    database_url = URL.create(
        drivername="postgresql+psycopg",
        username=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        database=os.environ["DB_NAME"],
    )
    engine = create_engine(url=database_url)
    bootstrap_database(engine=engine)
    yield engine
    engine.dispose()


@pytest.fixture
def seeded_document(engine_for_testing: Engine) -> Iterator[int]:
    """Insert a real seed PDF under a unique name and remove it again afterwards.

    The database may already contain ``Thema 2 - Intelligent RAG Evaluation Platform Entwicklung und Evaluation vertrauenswürdiger KI-Wissensassistenten.pdf`` because the seed documents
    are ingested by the backend, so looking the row up by the seed file name is
    not guaranteed to be unique. A per-test name keeps this fixture independent
    from pre-existing data (and from leftovers of interrupted test runs).
    """
    document_name = f"integration-metadata-test-{uuid4().hex}-{SEED_PDF.name}"
    processed = extract_pdf(SEED_PDF.read_bytes(), filename=SEED_PDF.name)
    chunks = _chunk_fixed_size(processed.content)
    with Session(engine_for_testing) as session, session.begin():
        insert_document_into_database(
            session, document_name, processed, ChunkingStrategy.FIXED_SIZE, chunks
        )
        document_id = session.scalars(
            select(Document.id).where(Document.filename == document_name)
        ).one()
    yield document_id
    with Session(engine_for_testing) as session, session.begin():
        document = session.get(Document, document_id)
        if document is not None:
            session.delete(document)


def _metadata_columns(engine: Engine) -> set[str]:
    with Session(engine) as session:
        rows = session.execute(
            text(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_name = 'pdf_metadata'"
            )
        ).scalars()
        return set(rows)


class TestSchemaBootstrap:
    def test_live_schema_has_metadata_columns(self, engine_for_testing: Engine) -> None:
        assert set(MetaData.__table__.columns.keys()) <= _metadata_columns(engine_for_testing)

    def test_bootstrap_is_idempotent(self, engine_for_testing: Engine) -> None:
        bootstrap_database(engine=engine_for_testing)
        bootstrap_database(engine=engine_for_testing)
        assert set(MetaData.__table__.columns.keys()) <= _metadata_columns(engine_for_testing)


class TestPersistedMetadata:
    def test_metadata_record_is_persisted(
        self, engine_for_testing: Engine, seeded_document: int
    ) -> None:
        with Session(engine_for_testing) as session:
            record = session.scalars(
                select(MetaData).where(MetaData.document_id == seeded_document)
            ).one()

            assert record.page_count == 3
            assert record.author  # Thema 2 - Intelligent RAG Evaluation Platform Entwicklung und Evaluation vertrauenswürdiger KI-Wissensassistenten.pdf has /Author
            assert record.producer
            assert record.sources is not None and "title" in record.sources
            assert record.extracted_at is not None
            assert record.page_labels  # 3 labels, one per page
