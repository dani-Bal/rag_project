"""Define all tools for usage in the agent."""

from collections.abc import Sequence
from typing import Literal, assert_never

from chonkie import SentenceTransformerEmbeddings
from pydantic_ai import RunContext
from sqlalchemy import select
from sqlalchemy.orm import Session

from rag_project.agent.models import AgentContext, DocumentChunk
from rag_project.config import get_settings
from rag_project.database.models import Chunk as DocumentChunkDB
from rag_project.database.retrieval.merging import merge_doc_chunks_by_rrf
from rag_project.database.retrieval.models import RetrievedDocumentChunk
from rag_project.database.search import search_bm25

type SearchStrategy = Literal["hybrid", "semantic", "keyword"]


# TODO move database function to retrieval module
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
    db_chunks = search_most_similar_chunks(session=ctx.deps.session, query=query, num_docs=num_docs)
    return [DocumentChunk(text=db_chunk.content) for db_chunk in db_chunks]


# todo move to search module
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


def search_hybrid(
    ctx: RunContext[AgentContext],
    query: str,
    num_docs: int,
    search_strategy: SearchStrategy = "hybrid",
) -> list[DocumentChunk]:
    """
    Search document chunks semantically, by keywords or both.

    Explanation of modes:
    `keyword`: Search by keywords using BM25 ranking. The query is
    tokenized and tokens are searched as disjunctive query, meaning tokens
    are OR-combined.

    `semantically`: Retrieve the semantically most relevant documents for a query.
    A vector similarity search is used to find the most similar embedded chunks.

    `hybrid`: Search using keyword and vector search combined and merge results using
    reciprocal rank fusion. Hybrid search should be the preferred approach for starting.

    Args:
        ctx (RunContext[AgentContext]): The agent run context object.
        query (str): The query to use for searching.
        num_docs (int): The number of docs to return at most.
        search_strategy (SearchStrategy, optional): The search strategy to use for searching.
            Defaults to "hybrid".

    Returns:
        list[DocumentChunk]: _description_
    """
    search_by_keyword = search_semantically = False
    search_results: list[list[RetrievedDocumentChunk]] = []
    match search_strategy:
        case "hybrid":
            search_by_keyword = True
            search_semantically = True
        case "keyword":
            search_by_keyword = True
        case "semantic":
            search_semantically = True
        case _:
            assert_never("Unknown search method")
    if search_by_keyword:
        search_results.append(
            [
                RetrievedDocumentChunk(id=res.id, text=res.content)
                for res in search_bm25(session=ctx.deps.session, query=query, top_k=num_docs)
            ]
        )
    if search_semantically:
        search_results.append(
            [
                RetrievedDocumentChunk(id=res.id, text=res.content)
                for res in search_most_similar_chunks(
                    session=ctx.deps.session, query=query, num_docs=num_docs
                )
            ]
        )
    return [
        DocumentChunk(text=doc_chunk.text)
        for doc_chunk in merge_doc_chunks_by_rrf(
            *search_results, rrf_constant=get_settings().rrf_rank_constant
        )
    ]
