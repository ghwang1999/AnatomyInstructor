from pathlib import Path

from corpus.base import CorpusReader, Document


class WordReaderStub(CorpusReader):
    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() in {".doc", ".docx"}

    def read(self, file_path: Path) -> Document:
        raise NotImplementedError(
            "Word reader not implemented. Convert Word to markdown first, then ingest markdown."
        )
