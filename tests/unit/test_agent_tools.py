from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import rag_project.agent.tools as agent_tools
from rag_project.agent.models import DocumentChunk
from rag_project.database.retrieval import BM25SearchResult


# test was AI generated
def test_search_by_keywords_bm25_maps_results_and_forwards_arguments(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Forward search arguments and map BM25 results to document chunks."""
    session = Mock()
    search_bm25 = Mock(
        return_value=[
            BM25SearchResult(content="First match", score=2.0),
            BM25SearchResult(content="Second match", score=1.0),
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
