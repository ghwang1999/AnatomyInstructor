from knowledge.models import KnowledgeBase
from retrieval.base import RetrievalItem


def hybrid_search(kb: KnowledgeBase, query: str, bm25_top_k: int, vector_top_k: int) -> list[RetrievalItem]:
    merged: dict[str, RetrievalItem] = {}

    for hit in kb.bm25_search(query, bm25_top_k):
        merged[hit.chunk.chunk_id] = RetrievalItem(
            chunk_id=hit.chunk.chunk_id,
            text=hit.chunk.text,
            source="bm25",
            score=hit.score,
            metadata=hit.chunk.metadata,
        )

    for hit in kb.vector_search(query, vector_top_k):
        if hit.chunk_id in merged:
            prev = merged[hit.chunk_id]
            prev.source = "bm25+vector"
            prev.score = max(prev.score, hit.score)
            continue
        merged[hit.chunk_id] = RetrievalItem(
            chunk_id=hit.chunk_id,
            text=hit.text,
            source="vector",
            score=hit.score,
            metadata=hit.metadata,
        )

    return sorted(merged.values(), key=lambda x: x.score, reverse=True)
