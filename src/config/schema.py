from pathlib import Path

from pydantic import BaseModel, Field


class LLMConfig(BaseModel):
    base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    api_key: str = "sk-xxx"
    chat_model: str = "qwen3.6-flash"
    # 注意：以上默认值仅作为类型提示辅助，实际值来自 config.loader.DEFAULT_CONFIG


class ModelsConfig(BaseModel):
    rerank: str = "qwen3-vl-rerank"
    embedding: str = "text-embedding-v4"
    # 注意：以上默认值仅作为类型提示辅助，实际值来自 config.loader.DEFAULT_CONFIG


class PathsConfig(BaseModel):
    root_dir: str = "./cases_root"
    # Backward compatibility for old key name.
    cases_root_dir: str | None = None
    case_file_name: str = "case.md"
    corpus_subdir: str = "corpus"
    bm25_index_subdir: str = "indexes/bm25"
    vector_index_subdir: str = "indexes/vector"
    # 注意：以上默认值仅作为类型提示辅助，实际值来自 config.loader.DEFAULT_CONFIG

    def abs_cases_root_dir(self, root: Path) -> Path:
        base = self.root_dir if self.root_dir else (self.cases_root_dir or "./cases_root")
        return (root / base).resolve()

    def abs_case_dir(self, root: Path, case_id: str) -> Path:
        cases_root = self.abs_cases_root_dir(root)
        direct_case_file = (cases_root / self.case_file_name).resolve()
        # Compatibility: if root_dir is set to a single case folder, treat it directly.
        if direct_case_file.exists():
            return cases_root
        return (cases_root / case_id).resolve()

    def abs_case_file(self, root: Path, case_id: str) -> Path:
        return (self.abs_case_dir(root, case_id) / self.case_file_name).resolve()

    def abs_case_corpus_dir(self, root: Path, case_id: str) -> Path:
        return (self.abs_case_dir(root, case_id) / self.corpus_subdir).resolve()

    def abs_case_bm25_dir(self, root: Path, case_id: str) -> Path:
        return (self.abs_case_dir(root, case_id) / self.bm25_index_subdir).resolve()

    def abs_case_vector_dir(self, root: Path, case_id: str) -> Path:
        return (self.abs_case_dir(root, case_id) / self.vector_index_subdir).resolve()


class RetrievalConfig(BaseModel):
    bm25_top_k: int = 6
    vector_top_k: int = 6
    # 注意：以上默认值仅作为类型提示辅助，实际值来自 config.loader.DEFAULT_CONFIG


class ChunkingConfig(BaseModel):
    chunk_size: int = 500
    chunk_overlap: int = 80
    # 注意：以上默认值仅作为类型提示辅助，实际值来自 config.loader.DEFAULT_CONFIG


class TeachingConfig(BaseModel):
    max_turns_per_node: int = 3
    score_similarity_threshold: float = 0.80
    # 注意：以上默认值仅作为类型提示辅助，实际值来自 config.loader.DEFAULT_CONFIG


class UIConfig(BaseModel):
    default_case_id: str = "sample_anatomy_case"
    default_chat_model: str = "qwen3.6-flash"
    chat_model_options: list[str] = ["qwen3.6-flash", "qwen3.6-plus"]
    # 注意：以上默认值仅作为类型提示辅助，实际值来自 config.loader.DEFAULT_CONFIG


class ConversionConfig(BaseModel):
    """文档转换工具配置"""
    default_directory: str | None = None
    recursive: bool = False
    force: bool = False
    dry_run: bool = False
    verbose: bool = False
    # 注意：以上默认值仅作为类型提示辅助，实际值来自 config.loader.DEFAULT_CONFIG


class AppConfig(BaseModel):
    llm: LLMConfig = Field(default_factory=LLMConfig)
    models: ModelsConfig = Field(default_factory=ModelsConfig)
    paths: PathsConfig = Field(default_factory=PathsConfig)
    retrieval: RetrievalConfig = Field(default_factory=RetrievalConfig)
    chunking: ChunkingConfig = Field(default_factory=ChunkingConfig)
    teaching: TeachingConfig = Field(default_factory=TeachingConfig)
    ui: UIConfig = Field(default_factory=UIConfig)
    conversion: ConversionConfig = Field(default_factory=ConversionConfig)
    # 注意：以上默认值仅作为类型提示辅助，实际值来自 config.loader.DEFAULT_CONFIG
