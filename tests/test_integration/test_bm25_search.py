import os
from collections.abc import Iterator

import pytest
from sqlalchemy import URL, Engine, create_engine
from sqlalchemy.orm import Session

from rag_project.database.database import bootstrap_database
from rag_project.database.models import Chunk, ChunkingRun, Document, MetaData
from rag_project.database.retrieval.search import search_bm25

pytestmark = pytest.mark.integration


# seeding was AI generated
def seed_bm25_chunks(session: Session) -> None:
    """Insert a small document with five chunks for BM25 search tests."""
    document = Document(
        filename="bm25-test.txt",
        content="BM25 integration test document",
        metadata_record=MetaData(
            title=None,
            author=None,
            subject=None,
            keywords=None,
            page_count=None,
            file_size_bytes=None,
            pdf_created_at=None,
        ),
        original_file=None,
    )
    session.add(document)
    session.flush()

    chunking_run = ChunkingRun(
        document_id=document.id,
        strategy="test",
        embedding_model=None,
    )
    session.add(chunking_run)
    session.flush()

    contents = [
        "BM25 ranks chunks containing the searched keyword.",
        "The quick brown fox jumps over the lazy dog.",
        "Database integration tests use PostgreSQL.",
        "Search relevance depends on matching query terms.",
        "This chunk contains unrelated example text.",
    ]
    session.add_all(
        Chunk(
            run_id=chunking_run.id,
            chunk_index=index,
            content=content,
            token_count=None,
            embedding=None,
        )
        for index, content in enumerate(contents)
    )
    session.flush()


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


@pytest.fixture(scope="module")
def seeded_session(engine_for_testing: Engine) -> Iterator[Session]:
    with Session(engine_for_testing) as session:
        seed_bm25_chunks(session)
        yield session


def test_bm25_search_empty_query(engine_for_testing: Engine) -> None:
    with Session(engine_for_testing) as session:
        assert search_bm25(session=session, query="") == []


def test_bm25_search_single_result(seeded_session: Session) -> None:
    results = search_bm25(session=seeded_session, query="BM25 keyword", top_k=3)

    assert len(results) == 1
    assert results[0].score > 0
    assert "BM25" in results[0].content


def test_bm25_search_result_capped(seeded_session: Session) -> None:
    results = search_bm25(
        session=seeded_session, query="BM25 fox Database relevance chunk", top_k=3
    )
    assert len(results) == 3
