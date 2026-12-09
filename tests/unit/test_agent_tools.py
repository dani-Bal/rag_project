from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import rag_project.agent.tools as agent_tools
from rag_project.agent.models import DocumentChunk
from rag_project.database.retrieval.search import BM25SearchResult


# test was AI generated
def test_search_by_keywords_bm25_maps_results_and_forwards_arguments(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Forward search arguments and map BM25 results to document chunks."""
    session = Mock()
    search_bm25 = Mock(
        return_value=[
            BM25SearchResult(id=1, content="First match", score=2.0),
            BM25SearchResult(id=2, content="Second match", score=1.0),
        ]
    )
    monkeypatch.setattr(agent_tools, "search_bm25", search_bm25)
    ctx = SimpleNamespace(deps=SimpleNamespace(session=session))

    results = agent_tools.search_by_keywords_bm25(
        ctx=ctx,  # type: ignore[arg-type]
        query="test keywords",
        num_docs=2,
    )

    search_bm25.assert_called_once_with(session=session, query="test keywords", top_k=2)
    assert results == [DocumentChunk(text="First match"), DocumentChunk(text="Second match")]


# test was AI generated
def test_search_hybrid_searches_both_sources_and_merges_overlapping_chunks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify hybrid search combines results from both retrieval sources.

    Args:
        monkeypatch: Fixture used to replace retrieval and settings dependencies.
    """
    session = Mock()
    shared = SimpleNamespace(id=1, content="Shared result")
    keyword_only = SimpleNamespace(id=2, content="Keyword result")
    semantic_only = SimpleNamespace(id=3, content="Semantic result")
    search_bm25 = Mock(return_value=[shared, keyword_only])
    search_semantic = Mock(return_value=[shared, semantic_only])
    monkeypatch.setattr(agent_tools, "search_bm25", search_bm25)
    monkeypatch.setattr(agent_tools, "search_most_similar_chunks", search_semantic)
    monkeypatch.setattr(agent_tools, "get_settings", lambda: SimpleNamespace(rrf_rank_constant=60))
    ctx = SimpleNamespace(deps=SimpleNamespace(session=session))

    results = agent_tools.search_hybrid(
        ctx=ctx,  # type: ignore[arg-type]
        query="test query",
        num_docs=2,
    )

    search_bm25.assert_called_once_with(session=session, query="test query", top_k=2)
    search_semantic.assert_called_once_with(session=session, query="test query", num_docs=2)
    assert results == [
        DocumentChunk(text="Shared result"),
        DocumentChunk(text="Keyword result"),
    ]


@pytest.mark.parametrize(
    ("strategy", "search_to_call", "search_to_skip"),
    [
        ("keyword", "search_bm25", "search_most_similar_chunks"),
        ("semantic", "search_most_similar_chunks", "search_bm25"),
    ],
)
def test_search_hybrid_uses_only_selected_strategy(
    monkeypatch: pytest.MonkeyPatch,
    strategy: str,
    search_to_call: str,
    search_to_skip: str,
) -> None:
    """Verify each single-source strategy calls only its selected retriever.

    Args:
        monkeypatch: Fixture used to replace retrieval and settings dependencies.
        strategy: Search strategy passed to ``search_hybrid``.
        search_to_call: Name of the retriever expected to run.
        search_to_skip: Name of the retriever expected not to run.
    """
    session = Mock()
    monkeypatch.setattr(
        agent_tools,
        "search_bm25",
        Mock(return_value=[SimpleNamespace(id=1, content="Found result")]),
    )
    monkeypatch.setattr(
        agent_tools,
        "search_most_similar_chunks",
        Mock(return_value=[SimpleNamespace(id=1, content="Found result")]),
    )
    monkeypatch.setattr(agent_tools, "get_settings", lambda: SimpleNamespace(rrf_rank_constant=60))
    ctx = SimpleNamespace(deps=SimpleNamespace(session=session))

    results = agent_tools.search_hybrid(
        ctx=ctx,  # type: ignore[arg-type]
        query="test query",
        num_docs=1,
        search_strategy=strategy,  # type: ignore[arg-type]
    )

    called_search = getattr(agent_tools, search_to_call)
    skipped_search = getattr(agent_tools, search_to_skip)
    called_search.assert_called_once()
    skipped_search.assert_not_called()
    assert results == [DocumentChunk(text="Found result")]
