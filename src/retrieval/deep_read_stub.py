from retrieval.base import RetrievalItem


class DeepReadTool:
    def read_neighbors(self, chunk_id: str, window: int = 1) -> list[RetrievalItem]:
        raise NotImplementedError(
            "DeepReadTool is reserved for future pagination/neighbor-chunk reading."
        )
