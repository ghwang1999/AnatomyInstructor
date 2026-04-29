import re

from knowledge.models import KnowledgeBase
from retrieval.base import RetrievalItem


def exact_match_search(kb: KnowledgeBase, keyword: str, use_regex: bool = False) -> list[RetrievalItem]:
    items: list[RetrievalItem] = []
    pattern = re.compile(keyword, re.IGNORECASE) if use_regex else None
    for chunk in kb.chunks:
        text = chunk.text
        hit = bool(pattern.search(text)) if pattern else keyword.lower() in text.lower()
        if not hit:
            continue
        score = 1.0 if not pattern else float(len(pattern.findall(text)) or 1)
        items.append(
            RetrievalItem(
                chunk_id=chunk.chunk_id,
                text=text,
                source="exact_match",
                score=score,
                metadata=chunk.metadata,
            )
        )
    return sorted(items, key=lambda x: x.score, reverse=True)
