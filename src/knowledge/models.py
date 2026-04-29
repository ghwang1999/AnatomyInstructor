from dataclasses import dataclass
from pathlib import Path

from config.schema import AppConfig
from corpus.base import Chunk, CorpusReader
from corpus.chunker import chunk_document
from corpus.readers.markdown_reader import MarkdownCorpusReader
from corpus.readers.txt_reader import TxtCorpusReader
from knowledge.bm25_index import BM25Hit, BM25Index
from knowledge.vector_store_chroma import ChromaVectorStore


@dataclass
class VectorHit:
    chunk_id: str
    text: str
    score: float
    metadata: dict


class KnowledgeBase:
    def __init__(self, config: AppConfig, root: Path, case_id: str) -> None:
        self._config = config
        self._root = root
        self._case_id = case_id
        bm25_dir = config.paths.abs_case_bm25_dir(root, case_id)
        vector_dir = config.paths.abs_case_vector_dir(root, case_id)
        bm25_dir.mkdir(parents=True, exist_ok=True)
        vector_dir.mkdir(parents=True, exist_ok=True)
        self._bm25 = BM25Index()
        self._vector = ChromaVectorStore(
            persist_path=vector_dir,
            collection_name=f"anatomy_chunks_{case_id}",
            api_key=config.llm.api_key,
            base_url=config.llm.base_url,
        )
        self._readers: list[CorpusReader] = [
            TxtCorpusReader(),
            MarkdownCorpusReader(),
        ]
        self._chunks: list[Chunk] = []

    @property
    def chunks(self) -> list[Chunk]:
        return self._chunks

    def build_from_case_directory(self) -> None:
        corpus_dir = self._config.paths.abs_case_corpus_dir(self._root, self._case_id)
        chunks: list[Chunk] = []
        for file in sorted(corpus_dir.glob("**/*")):
            if not file.is_file():
                continue
            reader = next((r for r in self._readers if r.supports(file)), None)
            if not reader:
                continue
            doc = reader.read(file)
            chunks.extend(
                chunk_document(
                    doc,
                    chunk_size=self._config.chunking.chunk_size,
                    overlap=self._config.chunking.chunk_overlap,
                )
            )
        self._chunks = chunks
        self._bm25.build(chunks)
        self._vector.add_chunks(chunks, embedding_model=self._config.models.embedding)

    def bm25_search(self, query: str, top_k: int) -> list[BM25Hit]:
        return self._bm25.search(query=query, top_k=top_k)

    def vector_search(self, query: str, top_k: int) -> list[VectorHit]:
        result = self._vector.query(query, top_k, self._config.models.embedding)
        ids = result.get("ids", [[]])[0]
        docs = result.get("documents", [[]])[0]
        dists = result.get("distances", [[]])[0]
        metas = result.get("metadatas", [[]])[0]
        hits: list[VectorHit] = []
        for chunk_id, text, dist, meta in zip(ids, docs, dists, metas):
            hits.append(VectorHit(chunk_id=chunk_id, text=text, score=float(dist), metadata=meta or {}))
        return hits

    def get_chunk_by_id(self, chunk_id: str) -> Chunk | None:
        for chunk in self._chunks:
            if chunk.chunk_id == chunk_id:
                return chunk
        return None


def build_knowledge_base(config: AppConfig, root: Path, case_id: str) -> KnowledgeBase:
    return KnowledgeBase(config=config, root=root, case_id=case_id)
