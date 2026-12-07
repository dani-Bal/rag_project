from collections.abc import Sequence

from chonkie import SentenceTransformerEmbeddings
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from rag_project.config import get_settings
from rag_project.database.models import Chunk
from rag_project.database.models import Chunk as DocumentChunkDB


class BM25SearchResult(BaseModel):
    id: int = Field(description="The unique id of the chunk.")
    content: str = Field(description="The chunk text content.")
    score: float = Field(
        description="The score assigned by BM25 Search, higher means higher relevance."
    )


def search_bm25(
    session: Session,
    query: str,
    top_k: int = 10,
) -> list[BM25SearchResult]:

    if not query.strip():
        return []

    score = func.pdb.score(Chunk.id).label("score")

    stmt = (
        select(
            Chunk.content,
            Chunk.id,
            score,
        )
        .where(Chunk.content.bool_op("|||")(query))
        .order_by(score.desc())
        .limit(top_k)
    )

    result = session.execute(stmt)

    return [BM25SearchResult.model_validate(row) for row in result.mappings()]


def search_most_similar_chunks(
    session: Session, query: str, num_docs: int
) -> Sequence[DocumentChunkDB]:
    """
    Search for most similar chunks using a vector search.

    Measure the distance between the embedded query and documents in the database
    using euclidean distance and return the document chunks ordered by their euclidean
    distance ascending.

    Args:
        session (Session): The database session to use.
        query (str): The query to use for retrieving similar chunks.
        num_docs (int): The number of document chunks to return at most.

    Returns:
        Sequence[DocumentChunkDB]: The chunks sorted by their euclidean distance ascending.
            First result is most similar, last result is least similar.
    """
    embedding_model = SentenceTransformerEmbeddings(model=get_settings().embedding_model)
    embedded_query = embedding_model.embed(text=query)

    db_chunks = session.scalars(
        select(DocumentChunkDB)
        .order_by(DocumentChunkDB.embedding.l2_distance(embedded_query))
        .limit(num_docs)
    )
    return db_chunks.all()
