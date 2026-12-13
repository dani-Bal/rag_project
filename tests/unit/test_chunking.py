"""Minimal tests for chunking strategies."""

from collections.abc import Generator
from unittest.mock import MagicMock, patch

import pytest

from rag_project.database.chunking import (
    Chunk,
    ChunkingStrategy,
    _chunk_by_sentences,
    _chunk_fixed_size,
    _chunk_recursive,
    _chunk_semantic,
    _make_chunk,
    _token_length,
    chunk_text,
)


class TestMakeChunk:
    def test_basic_chunk(self) -> None:
        chunk = _make_chunk("Hello world")
        assert chunk.text == "Hello world"
        assert chunk.token_count > 0
        assert chunk.embedding is None


class TestTokenLength:
    def test_empty_string(self) -> None:
        assert _token_length("") == 0

    def test_nonempty_string(self) -> None:
        assert _token_length("hello") > 0


class TestFixedSizeChunking:
    def test_splits_long_text(self) -> None:
        text = "word " * 100
        chunks = _chunk_fixed_size(text)
        assert len(chunks) > 1
        assert all(c.text and c.token_count <= 35 for c in chunks)

    def test_short_text_single_chunk(self) -> None:
        chunks = _chunk_fixed_size("Short text.")
        assert len(chunks) == 1


class TestRecursiveChunking:
    def test_respects_token_budget(self) -> None:
        text = "sentence. " * 50
        chunks = _chunk_recursive(text)
        assert len(chunks) > 0
        assert all(c.text and c.token_count <= 35 for c in chunks)


class TestSentenceChunking:
    def test_sentences_intact(self) -> None:
        text = "Dies ist ein Satz. Und noch einer."
        chunks = _chunk_by_sentences(text)
        assert len(chunks) > 0
        assert all(c.text.strip().endswith(".") for c in chunks if "." in c.text)

    def test_empty_input_returns_empty_list(self) -> None:
        assert _chunk_by_sentences("") == []


class TestSemanticChunking:
    @pytest.fixture
    def mock_emb(self) -> Generator[MagicMock]:
        with patch("rag_project.database.chunking.get_embeddings") as mock:
            mock.return_value.embed_documents.side_effect = [
                [1.0, 0.0, 0.0],
                [0.5, 0.5, 0.0],
                [0.0, 1.0, 0.0],
                [0.0, 0.0, 1.0],
            ]
            yield mock

    def test_chunking_with_mock_embeddings(self, mock_emb: MagicMock) -> None:
        text = "Satz eins. Satz zwei. Satz drei. Satz vier."
        chunks = _chunk_semantic(text)
        assert len(chunks) > 0
        assert all(isinstance(c, Chunk) for c in chunks)


class TestChunkTextIntegration:
    @pytest.fixture
    def mock_get_emb(self) -> Generator[None]:
        with patch("rag_project.database.chunking.get_embeddings") as mock:
            mock.return_value.embed_documents.side_effect = lambda texts: [
                [1.0] * 384
                for _ in texts  # type: ignore[misc, arg-type]
            ]  # type: ignore[misc, arg-type]
            mock.return_value.embed_query.return_value = [7.0] * 384
            yield

    def test_unknown_strategy_raises(self) -> None:
        with pytest.raises(ValueError, match="Strategie muss vorhanden sein."):
            chunk_text("test", "unknown")  # type: ignore[arg-type]

    def test_empty_content_raises(self) -> None:
        with pytest.raises(ValueError, match="Inhalt darf nicht leer"):
            chunk_text("", ChunkingStrategy.FIXED_SIZE)

    def test_all_strategies_produce_chunks(self, mock_get_emb: None) -> None:
        text = "Test. " * 10
        for strategy in ChunkingStrategy:
            if strategy is ChunkingStrategy.LATE:
                with pytest.raises(NotImplementedError):
                    chunk_text(text, strategy)
            else:
                chunks = chunk_text(text, strategy)
                assert len(chunks) > 0
                assert all(isinstance(c, Chunk) for c in chunks)

    def test_fixed_size_backfills_embeddings(self, mock_get_emb: None) -> None:
        chunks = chunk_text("word " * 20, ChunkingStrategy.FIXED_SIZE)
        assert all(c.embedding is not None for c in chunks)


class TestChunkDataclass:
    def test_required_fields_present(self) -> None:
        chunk = Chunk(text="test", token_count=5)
        assert chunk.text == "test"
        assert chunk.token_count == 5
        assert chunk.embedding is None

    def test_optional_embedding(self) -> None:
        chunk = Chunk(text="test", token_count=5, embedding=[1.0, 2.0, 3.0])
        assert chunk.embedding == [1.0, 2.0, 3.0]
