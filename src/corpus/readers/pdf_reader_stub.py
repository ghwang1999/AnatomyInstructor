from pathlib import Path

from corpus.base import CorpusReader, Document


class PdfReaderStub(CorpusReader):
    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() == ".pdf"

    def read(self, file_path: Path) -> Document:
        raise NotImplementedError(
            "PDF reader not implemented. Convert PDF to markdown first, then ingest markdown."
        )
