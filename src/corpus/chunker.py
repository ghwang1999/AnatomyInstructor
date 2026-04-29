from corpus.base import Chunk, Document


def chunk_document(document: Document, chunk_size: int = 500, overlap: int = 80) -> list[Chunk]:
    text = document.text.strip()
    if not text:
        return []

    chunks: list[Chunk] = []
    start = 0
    idx = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        piece = text[start:end]
        chunks.append(
            Chunk(
                chunk_id=f"{document.doc_id}:{idx}",
                doc_id=document.doc_id,
                text=piece,
                index=idx,
                metadata={"source_path": document.source_path},
            )
        )
        if end >= len(text):
            break
        start = max(0, end - overlap)
        idx += 1
    return chunks
