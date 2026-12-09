from rag_project.database.retrieval.merging import merge_doc_chunks_by_rrf
from rag_project.database.retrieval.models import RetrievedDocumentChunk


# test was AI generated
def test_merge_doc_chunks_by_rrf_returns_empty_list_for_empty_input() -> None:
    """Return an empty result when the input chunk list is empty."""
    assert merge_doc_chunks_by_rrf([]) == []


# test was AI generated
def test_merge_doc_chunks_by_rrf_combines_overlapping_chunks() -> None:
    """Rank overlapping chunks once using their combined reciprocal ranks."""
    shared_chunk = RetrievedDocumentChunk(id=1, text="Shared result")
    keyword_only_chunk = RetrievedDocumentChunk(id=2, text="Keyword result")
    semantic_only_chunk = RetrievedDocumentChunk(id=3, text="Semantic result")

    results = merge_doc_chunks_by_rrf(
        [keyword_only_chunk, shared_chunk],
        [semantic_only_chunk, shared_chunk],
    )

    assert results == [shared_chunk, keyword_only_chunk, semantic_only_chunk]
