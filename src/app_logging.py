"""应用内统一日志：包名 `anatomy_instructor.*`；流程与 LLM 分文件写入项目根下 ``logs/``。"""

from __future__ import annotations

import logging
import os
import sys
from datetime import datetime
from pathlib import Path

PACKAGE_ROOT = "anatomy_instructor"
LLM_LOGGER_PREFIX = f"{PACKAGE_ROOT}.llm"

_configured = False


def get_logger(module_name: str) -> logging.Logger:
    """传入模块的 ``__name__``（如 ``llm.dashscope_client``），得到带统一前缀的 Logger。"""
    return logging.getLogger(f"{PACKAGE_ROOT}.{module_name}")


def _make_formatter() -> logging.Formatter:
    return logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def configure_logging(
    project_root: Path | None = None,
    level: int | str | None = None,
) -> None:
    """配置日志：流程写入 ``logs/run_{timestamp}.log``，LLM 入出写入 ``logs/llm_trace_{timestamp}.log``，stderr 仍输出流程类记录。

    ``project_root`` 为项目根目录（含 ``config.yaml`` 的目录）；默认 ``Path.cwd()``。
    同一进程内重复调用无效。
    """
    global _configured
    if _configured:
        return

    if level is None:
        env = os.environ.get("ANATOMY_INSTRUCTOR_LOG_LEVEL", "INFO").upper()
        level = getattr(logging, env, logging.INFO)
    elif isinstance(level, str):
        level = getattr(logging, level.upper(), logging.INFO)

    root_dir = (project_root or Path.cwd()).resolve()
    log_dir = root_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_path = log_dir / f"run_{ts}.log"
    llm_path = log_dir / f"llm_trace_{ts}.log"

    fmt = _make_formatter()

    flow_pkg = logging.getLogger(PACKAGE_ROOT)
    flow_pkg.setLevel(level)
    flow_pkg.propagate = False

    fh_run = logging.FileHandler(run_path, encoding="utf-8")
    fh_run.setLevel(level)
    fh_run.setFormatter(fmt)
    flow_pkg.addHandler(fh_run)

    sh = logging.StreamHandler(sys.stderr)
    sh.setLevel(level)
    sh.setFormatter(fmt)
    flow_pkg.addHandler(sh)

    llm_pkg = logging.getLogger(LLM_LOGGER_PREFIX)
    llm_pkg.setLevel(level)
    llm_pkg.propagate = False

    fh_llm = logging.FileHandler(llm_path, encoding="utf-8")
    fh_llm.setLevel(level)
    fh_llm.setFormatter(fmt)
    llm_pkg.addHandler(fh_llm)

    _configured = True
