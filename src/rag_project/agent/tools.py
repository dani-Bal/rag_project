"""Alle Tools des Agents."""

from pydantic_ai import RunContext
from sqlalchemy import select

from rag_project.agent.models import AgentContext, DocumentChunk
from rag_project.database.chunking import get_embeddings
from rag_project.database.models import Chunk as DocumentChunkDB


def retrieve_most_relevant_documents(
    ctx: RunContext[AgentContext],
    query: str,
    num_docs: int,
) -> list[DocumentChunk]:
    """Retrieve the semantically most relevant documents for a query.

    Args:
        ctx (RunContext[AgentContext]): The agent context, used for dependency injection.
        query (str): The user query to find relevant documents for.
        num_docs (int): The number of documents to return at most

    Returns:
        list[DocumentChunk]: The most relevant documents for this query.
    """
    # Gleiche Embedding-Quelle wie beim Indexing (chunk_text), damit die
    # Query-Vektoren zu den gespeicherten Chunk-Vektoren passen.
    embedded_query = get_embeddings().embed_query(query)
    session = ctx.deps.session

    db_chunks = session.scalars(
        select(DocumentChunkDB)
        .order_by(DocumentChunkDB.embedding.l2_distance(embedded_query))
        .limit(num_docs)
    )
    return [DocumentChunk(text=db_chunk.content) for db_chunk in db_chunks]
