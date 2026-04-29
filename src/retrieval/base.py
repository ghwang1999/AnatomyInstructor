from dataclasses import dataclass, field


@dataclass
class RetrievalItem:
    chunk_id: str
    text: str
    source: str
    score: float
    metadata: dict = field(default_factory=dict)
