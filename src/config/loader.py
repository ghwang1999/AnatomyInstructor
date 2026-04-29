from pathlib import Path
from typing import Any

import yaml

from config.schema import AppConfig


# 默认配置集中在此处，所有默认值只需修改这里
DEFAULT_CONFIG = {
    "llm": {
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "api_key": "sk-xxx",
        "chat_model": "qwen3.6-flash",
    },
    "models": {
        "rerank": "qwen3-vl-rerank",
        "embedding": "text-embedding-v4",
    },
    "paths": {
        "root_dir": "./cases_root",
        "case_file_name": "case.md",
        "corpus_subdir": "corpus",
        "bm25_index_subdir": "indexes/bm25",
        "vector_index_subdir": "indexes/vector",
    },
    "retrieval": {
        "bm25_top_k": 6,
        "vector_top_k": 6,
    },
    "chunking": {
        "chunk_size": 500,
        "chunk_overlap": 80,
    },
    "teaching": {
        "max_turns_per_node": 3,
        "score_similarity_threshold": 0.80,
    },
    "ui": {
        "default_case_id": "sample_anatomy_case",
        "default_chat_model": "qwen3.6-flash",
        "chat_model_options": ["qwen3.6-flash", "qwen3.6-plus"],
    },
    "conversion": {
        "default_directory": None,
        "recursive": False,
        "force": False,
        "dry_run": False,
        "verbose": False,
    },
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """深度合并两个字典，override 的值会覆盖 base"""
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def load_config(config_path: str | Path = "config.yaml") -> AppConfig:
    path = Path(config_path).resolve()
    if not path.exists():
        return AppConfig.model_validate(DEFAULT_CONFIG)

    user_config: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    merged_config = _deep_merge(DEFAULT_CONFIG, user_config)
    return AppConfig.model_validate(merged_config)
