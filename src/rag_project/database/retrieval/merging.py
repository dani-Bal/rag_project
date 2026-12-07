from collections import defaultdict

from rag_project.database.retrieval.models import RetrievedDocumentChunk


def merge_doc_chunks_by_rrf(
    *ordered_chunks: list[RetrievedDocumentChunk], rrf_constant: int = 60
) -> list[RetrievedDocumentChunk]:
    """
     Merge and reorder chunks by their combined relevancies using reciprocal ranks fusion.

     Calculate a global and combined relevance score for each chunk based on the rank
     of each retrieval sequence.

     NOTE: Each chunk list must be ordered descending by their relevance.

     Args:
        rrf_constant (int, optional): The reciprocal rank offset constant.
            Based on Cormack et al. (2009). Defaults to 60.

    Returns:
         list[RetrievedDocumentChunk]: The reordered chunks based on their combined global rank,
             ordered by their relevance descending.
    """
    scores_by_id: defaultdict[int, float] = defaultdict(lambda: 0.0)
    chunks_by_id: dict[int, RetrievedDocumentChunk] = {}

    k = rrf_constant
    for scored_chunks in ordered_chunks:
        for rank, chunk in enumerate(scored_chunks, start=1):
            scores_by_id[chunk.id] += 1 / (k + rank)
            chunks_by_id.setdefault(chunk.id, chunk)
    id_and_score_pairs = scores_by_id.items()
    reranked_chunk_id_score_pairs = sorted(id_and_score_pairs, key=lambda x: x[1], reverse=True)
    return [chunks_by_id[chunk_id] for chunk_id, _ in reranked_chunk_id_score_pairs]
