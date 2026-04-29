from pathlib import Path

import chromadb
from chromadb.api.models.Collection import Collection
from openai import OpenAI

from corpus.base import Chunk


class ChromaVectorStore:
    def __init__(self, persist_path: Path, collection_name: str, api_key: str, base_url: str) -> None:
        self._client = chromadb.PersistentClient(path=str(persist_path))
        self._collection: Collection = self._client.get_or_create_collection(collection_name)
        self._llm_client = OpenAI(api_key=api_key, base_url=base_url)

    def _embed(self, texts: list[str], model_name: str) -> list[list[float]]:
        resp = self._llm_client.embeddings.create(model=model_name, input=texts)
        return [d.embedding for d in resp.data]

    def add_chunks(self, chunks: list[Chunk], embedding_model: str) -> None:
        if not chunks:
            return
        ids = [c.chunk_id for c in chunks]
        docs = [c.text for c in chunks]
        embeddings = self._embed(docs, embedding_model)
        metas = [{"doc_id": c.doc_id, "index": c.index, **c.metadata} for c in chunks]
        self._collection.upsert(ids=ids, documents=docs, embeddings=embeddings, metadatas=metas)

    def query(self, query: str, top_k: int, embedding_model: str) -> dict:
        q_emb = self._embed([query], embedding_model)
        return self._collection.query(query_embeddings=q_emb, n_results=top_k)
from pathlib import Path

import chromadb
from chromadb.api.models.Collection import Collection
from openai import OpenAI

from corpus.base import Chunk


class ChromaVectorStore:
    def __init__(self, persist_path: Path, collection_name: str, api_key: str, base_url: str) -> None:
        self._client = chromadb.PersistentClient(path=str(persist_path))
        self._collection: Collection = self._client.get_or_create_collection(collection_name)
        self._llm_client = OpenAI(api_key=api_key, base_url=base_url)

    def _embed(self, texts: list[str], model_name: str) -> list[list[float]]:
        resp = self._llm_client.embeddings.create(model=model_name, input=texts)
        return [d.embedding for d in resp.data]

    def add_chunks(self, chunks: list[Chunk], embedding_model: str) -> None:
        if not chunks:
            return
        ids = [c.chunk_id for c in chunks]
        docs = [c.text for c in chunks]
        embeddings = self._embed(docs, embedding_model)
        metas = [{"doc_id": c.doc_id, "index": c.index, **c.metadata} for c in chunks]
        self._collection.upsert(ids=ids, documents=docs, embeddings=embeddings, metadatas=metas)

    def query(self, query: str, top_k: int, embedding_model: str) -> dict:
        q_emb = self._embed([query], embedding_model)
        return self._collection.query(query_embeddings=q_emb, n_results=top_k)
