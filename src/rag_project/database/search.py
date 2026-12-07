from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from rag_project.database.models import Chunk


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
