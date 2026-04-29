import re
from dataclasses import dataclass

from rank_bm25 import BM25Okapi

from corpus.base import Chunk


def _tokenize(text: str) -> list[str]:
    return [w for w in re.split(r"\W+", text.lower()) if w]


@dataclass
class BM25Hit:
    chunk: Chunk
    score: float


class BM25Index:
    def __init__(self) -> None:
        self._chunks: list[Chunk] = []
        self._bm25: BM25Okapi | None = None

    def build(self, chunks: list[Chunk]) -> None:
        self._chunks = chunks
        corpus_tokens = [_tokenize(c.text) for c in chunks]
        self._bm25 = BM25Okapi(corpus_tokens if corpus_tokens else [[""]])

    def search(self, query: str, top_k: int = 5) -> list[BM25Hit]:
        if not self._bm25:
            return []
        scores = self._bm25.get_scores(_tokenize(query))
        pairs = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:top_k]
        return [BM25Hit(chunk=self._chunks[i], score=float(score)) for i, score in pairs]
