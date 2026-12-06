"""Define all tools for usage in the agent."""

from chonkie import SentenceTransformerEmbeddings
from pydantic_ai import RunContext
from sqlalchemy import select

from rag_project.agent.models import AgentContext, DocumentChunk
from rag_project.config import get_settings
from rag_project.database.models import Chunk as DocumentChunkDB
from rag_project.database.retrieval import search_bm25


def search_chunks_semantically(
    ctx: RunContext[AgentContext],
    query: str,
    num_docs: int,
) -> list[DocumentChunk]:
    """
    Retrieve the semantically most relevant documents for a query.

    A vector similarity search is used to find the most similar embedded chunks.

    Args:
        ctx (RunContext[AgentContext]): The agent context, used for dependency injection.
        query (str): The user query to find relevant documents for.
        num_docs (int): The number of documents to return at most

    Returns:
        list[DocumentChunk]: The most relevant documents for this query.
    """
    embedding_model = SentenceTransformerEmbeddings(model=get_settings().embedding_model)
    embedded_query = embedding_model.embed(text=query)
    session = ctx.deps.session

    db_chunks = session.scalars(
        select(DocumentChunkDB)
        .order_by(DocumentChunkDB.embedding.l2_distance(embedded_query))
        .limit(num_docs)
    )
    return [DocumentChunk(text=db_chunk.content) for db_chunk in db_chunks]


def search_by_keywords_bm25(
    ctx: RunContext[AgentContext], query: str, num_docs: int
) -> list[DocumentChunk]:
    """
    Search for keywords in document chunks using BM25 algorithm.

    This tool allows for searching for exact keyword matches in the
    chunks stored in the database. BM25 is a improved search algorithm
    compared to classic TF/IDF approach.

    Args:
        ctx (RunContext[AgentContext]): The agent context.
        query (str): The query to search in the database for. The query is
            tokenized and tokens are searched as disjunctive query, meaning tokens
            are OR-combined.
        num_docs (int): The number of documents to limit the query results to.

    Returns:
        list[DocumentChunk]: The found chunks ordered by descending score.
    """
    session = ctx.deps.session
    return [
        DocumentChunk(text=bm25_search_result.content)
        for bm25_search_result in search_bm25(session=session, query=query, top_k=num_docs)
    ]
