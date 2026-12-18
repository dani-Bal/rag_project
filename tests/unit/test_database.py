"""Minimal tests for database module."""

from collections.abc import Generator
from io import BytesIO
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from pypdf import PdfWriter
from sqlalchemy.orm import Session

from rag_project.database.chunking import Chunk, ChunkingStrategy, get_embeddings
from rag_project.database.database import (
    bootstrap_database,
    insert_document,
    insert_document_into_database,
    seed_documents,
)
from rag_project.database.document import ProcessedDocument
from rag_project.database.metadata import Metadata


def _metadata() -> Metadata:
    return Metadata(
        title="",
        author="",
        subject="",
        keywords="",
        page_count=1,
        file_size_bytes=100,
        pdf_created_at=None,
    )


def _invalid_document(content: Any, metadata: Any) -> Any:
    """Build a ProcessedDocument with intentionally invalid fields."""
    return ProcessedDocument(content=content, metadata=metadata)


class TestBootstrapDatabase:
    @pytest.fixture
    def mock_engine(self) -> Generator[MagicMock]:
        mock = MagicMock()
        conn = MagicMock()
        conn.__enter__ = MagicMock(return_value=conn)
        conn.__exit__ = MagicMock(return_value=None)
        mock.begin.return_value.__enter__ = MagicMock(return_value=conn)
        mock.begin.return_value.__exit__ = MagicMock(return_value=None)
        yield mock

    def test_creates_vector_extension(self, mock_engine: MagicMock) -> None:
        with (
            patch("rag_project.database.database.text"),
            patch("rag_project.database.models.Base") as mock_base,
        ):
            bootstrap_database(mock_engine)
            mock_base.metadata.create_all.assert_called_once()

    def test_calls_create_all_once(self, mock_engine: MagicMock) -> None:
        with (
            patch("rag_project.database.database.text"),
            patch("rag_project.database.models.Base") as mock_base,
        ):
            bootstrap_database(mock_engine)
            assert mock_base.metadata.create_all.call_count == 1


def test_seed_documents_uses_filename_for_missing_title(tmp_path: Path) -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buffer = BytesIO()
    writer.write(buffer)
    (tmp_path / "annual_report.pdf").write_bytes(buffer.getvalue())

    with (
        patch("rag_project.database.database.get_database_url_from_config"),
        patch("rag_project.database.database.ensure_database"),
        patch("rag_project.database.database.create_engine"),
        patch("rag_project.database.database.bootstrap_database"),
        patch("rag_project.database.database.Session"),
        patch("rag_project.database.database.insert_document") as insert,
    ):
        seed_documents(tmp_path)

    metadata = insert.call_args.kwargs["document"].metadata
    assert metadata.title == "annual report"
    assert metadata.sources["title"] == "filename"


class TestInsertDocumentIntoDatabase:
    @pytest.fixture
    def mock_session(self) -> Generator[MagicMock]:
        mock = MagicMock(spec=Session)
        mock.begin.return_value.__enter__ = MagicMock()
        mock.begin.return_value.__exit__ = MagicMock()
        yield mock

    @pytest.fixture
    def sample_metadata(self) -> Generator[Metadata]:
        yield Metadata(
            title="Test",
            author="A",
            subject="S",
            keywords="",
            pdf_created_at=None,
            page_count=1,
            file_size_bytes=1024,
        )

    @pytest.fixture
    def sample_document(self, sample_metadata: Metadata) -> ProcessedDocument:
        return ProcessedDocument(content="Content", metadata=sample_metadata)

    def test_persists_document_with_chunks(
        self, mock_session: MagicMock, sample_document: ProcessedDocument
    ) -> None:
        chunks = [Chunk(text="C1", token_count=2), Chunk(text="C2", token_count=3)]
        insert_document_into_database(
            mock_session, "f.pdf", sample_document, ChunkingStrategy.FIXED_SIZE, chunks
        )
        assert mock_session.add.call_count == 4

    def test_persists_single_chunk(
        self, mock_session: MagicMock, sample_metadata: Metadata
    ) -> None:
        document = ProcessedDocument(content="One chunk.", metadata=sample_metadata)
        chunks = [Chunk(text="C", token_count=2)]
        insert_document_into_database(
            mock_session, "f.pdf", document, ChunkingStrategy.FIXED_SIZE, chunks
        )
        assert mock_session.add.call_count == 3


class TestInsertDocument:
    @pytest.fixture
    def mock_session(self) -> Generator[MagicMock]:
        mock = MagicMock(spec=Session)
        mock.begin.return_value.__enter__ = MagicMock()
        mock.begin.return_value.__exit__ = MagicMock()
        yield mock

    @pytest.fixture
    def sample_document(self) -> Generator[ProcessedDocument]:
        metadata = Metadata(
            title="D",
            author="",
            subject="",
            keywords="",
            page_count=1,
            file_size_bytes=100,
            pdf_created_at=None,
        )
        yield ProcessedDocument(content="Test content.", metadata=metadata)

    def test_delegates_to_chunk_text(
        self, mock_session: MagicMock, sample_document: ProcessedDocument
    ) -> None:
        with patch("rag_project.database.database.chunk_text") as mock_chunk:
            mock_chunk.return_value = [Chunk(text="C", token_count=2)]
            insert_document(mock_session, "f.pdf", sample_document, ChunkingStrategy.FIXED_SIZE)
            mock_chunk.assert_called_once_with("Test content.", ChunkingStrategy.FIXED_SIZE)

    def test_delegates_to_insert_document_into_database(
        self, mock_session: MagicMock, sample_document: ProcessedDocument
    ) -> None:
        with (
            patch("rag_project.database.database.chunk_text") as mock_chunk,
            patch("rag_project.database.database.insert_document_into_database") as mock_insert,
        ):
            mock_chunk.return_value = [Chunk(text="C", token_count=2)]
            insert_document(mock_session, "f.pdf", sample_document, ChunkingStrategy.FIXED_SIZE)
            mock_chunk.assert_called_once()
            mock_insert.assert_called_once()

    @pytest.mark.parametrize(
        "invalid_doc",
        [
            _invalid_document("", _metadata()),
            _invalid_document(None, _metadata()),
            _invalid_document("x", None),
        ],
        ids=["empty", "none_content", "none_metadata"],
    )
    def test_validation_errors(self, mock_session: MagicMock, invalid_doc: Any) -> None:
        with pytest.raises(ValueError):
            insert_document(mock_session, "f.pdf", invalid_doc, ChunkingStrategy.FIXED_SIZE)

    def test_validation_invalid_strategy(self, mock_session: MagicMock) -> None:
        metadata = Metadata(
            title="D",
            author="",
            subject="",
            keywords="",
            page_count=1,
            file_size_bytes=100,
            pdf_created_at=None,
        )
        document = ProcessedDocument(content="x", metadata=metadata)
        with pytest.raises(ValueError, match="Strategie"):
            insert_document(mock_session, "f.pdf", document, "invalid")  # type: ignore[arg-type]

    def test_integration_with_mocked_subsystems(
        self, mock_session: MagicMock, sample_document: ProcessedDocument
    ) -> None:
        with (
            patch("rag_project.database.database.chunk_text") as mock_chunk,
            patch("rag_project.database.database.insert_document_into_database") as mock_insert,
        ):
            mock_chunk.return_value = [
                Chunk(text="C1", token_count=2),
                Chunk(text="C2", token_count=2),
            ]
            insert_document(mock_session, "f.pdf", sample_document, ChunkingStrategy.SEMANTIC)
            mock_chunk.assert_called_once_with("Test content.", ChunkingStrategy.SEMANTIC)
            mock_insert.assert_called_once()


class TestInsertDocumentIntoDatabaseMetadata:
    """The insert path must persist the extracted metadata provenance."""

    @pytest.fixture
    def mock_session(self) -> Generator[MagicMock]:
        mock = MagicMock(spec=Session)
        mock.begin.return_value.__enter__ = MagicMock()
        mock.begin.return_value.__exit__ = MagicMock()
        yield mock

    def _document(self) -> ProcessedDocument:
        metadata = Metadata(
            title="T",
            sources={"title": "xmp"},
            extra={"info": {"custom": "x"}},
        )
        return ProcessedDocument(content="First page text.", metadata=metadata)

    def _added(self, mock_session: MagicMock) -> list[Any]:
        return [call.args[0] for call in mock_session.add.call_args_list]

    def test_metadata_record_carries_provenance(self, mock_session: MagicMock) -> None:
        insert_document_into_database(
            mock_session,
            "f.pdf",
            self._document(),
            ChunkingStrategy.FIXED_SIZE,
            [Chunk(text="First page text.", token_count=4)],
        )

        (document,) = [item for item in self._added(mock_session) if hasattr(item, "filename")]
        assert document.metadata_record.sources == {"title": "xmp"}
        assert document.metadata_record.extra == {"info": {"custom": "x"}}
        assert document.metadata_record.extracted_at is not None


class TestAgentToolsIntegration:
    @pytest.fixture(autouse=True)
    def _reset_cache(self) -> Generator[None]:
        get_embeddings.cache_clear()
        yield

    def test_embeddings_consistency(self) -> None:
        with patch("rag_project.database.chunking.OpenAIEmbeddings") as mock_emb_cls:
            mock_emb_cls.return_value = MagicMock()
            emb1 = get_embeddings()
            emb2 = get_embeddings()
            assert emb1 is emb2
            mock_emb_cls.assert_called_once()

    def test_embeddings_config_from_settings(self) -> None:
        with (
            patch("rag_project.database.chunking.get_settings") as mock_settings,
            patch("rag_project.database.chunking.OpenAIEmbeddings") as mock_emb_cls,
        ):
            mock_settings.return_value.embedding_model_name = "test-model"
            mock_settings.return_value.embedding_model_provider_url = "https://test.example.com"
            mock_settings.return_value.embedding_model_api_key = "test-key"
            _ = get_embeddings()
            mock_emb_cls.assert_called_once()
            call_kwargs = mock_emb_cls.call_args[1]
            assert call_kwargs["model"] == "test-model"
            assert call_kwargs["base_url"] == "https://test.example.com"
            assert "api_key" in call_kwargs
