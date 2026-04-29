from pathlib import Path

from corpus.base import CorpusReader, Document


class MarkdownCorpusReader(CorpusReader):
    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() in {".md", ".markdown"}

    def read(self, file_path: Path) -> Document:
        return Document(
            doc_id=file_path.stem,
            source_path=str(file_path),
            text=file_path.read_text(encoding="utf-8"),
            metadata={"type": "markdown"},
        )
