#!/usr/bin/env python
"""Word/PDF到Markdown转换工具

将指定目录中的Word和PDF文件转换为Markdown格式。

Usage:
    python scripts/convert_documents.py [options] <directory>

Example:
    python scripts/convert_documents.py cases_root/sample_anatomy_case/corpus
    python scripts/convert_documents.py --recursive cases_root
    python scripts/convert_documents.py D:\GitHub\cases_root\sample_anatomy_case\corpus
"""

import argparse
import sys
from pathlib import Path
from typing import Optional

root = Path(__file__).resolve().parent.parent
src_path = root / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from converters import DEFAULT_CONVERTERS, ConversionError
from config.loader import load_config


class ConversionResult:
    """转换结果统计"""

    def __init__(self):
        self.success_count = 0
        self.skip_count = 0
        self.error_count = 0
        self.errors: list[tuple[Path, str]] = []

    def add_success(self, file_path: Path) -> None:
        self.success_count += 1

    def add_skip(self, file_path: Path, reason: str) -> None:
        self.skip_count += 1

    def add_error(self, file_path: Path, error: str) -> None:
        self.error_count += 1
        self.errors.append((file_path, error))

    def summary(self) -> str:
        total = self.success_count + self.skip_count + self.error_count
        lines = [
            f"\n转换完成，共处理 {total} 个文件:",
            f"  成功: {self.success_count}",
            f"  跳过: {self.skip_count}",
            f"  失败: {self.error_count}",
        ]
        if self.errors:
            lines.append("\n错误详情:")
            for file_path, error in self.errors:
                lines.append(f"  - {file_path}: {error}")
        return "\n".join(lines)


def find_documents(
    directory: Path,
    recursive: bool = False,
) -> list[Path]:
    """查找目录中的文档文件

    Args:
        directory: 要搜索的目录
        recursive: 是否递归搜索子目录

    Returns:
        文档文件列表
    """
    if not directory.is_dir():
        raise ValueError(f"目录不存在或不是目录: {directory}")

    documents = []
    pattern = "**/*" if recursive else "*"

    extensions = {".pdf", ".doc", ".docx"}

    for file_path in directory.glob(pattern):
        if file_path.is_file() and file_path.suffix.lower() in extensions:
            documents.append(file_path)

    documents.sort()
    return documents


def should_skip_conversion(
    source_file: Path,
    output_file: Path,
    force: bool = False,
) -> tuple[bool, Optional[str]]:
    """判断是否应该跳过转换

    Args:
        source_file: 源文件路径
        output_file: 输出文件路径
        force: 是否强制转换（忽略已存在）

    Returns:
        (是否跳过, 跳过原因)
    """
    if output_file.exists():
        if force:
            return (True, "已存在，但强制模式开启")

        if source_file.stat().st_mtime <= output_file.stat().st_mtime:
            return (True, "已存在且源文件未更新")

        return (True, "已存在但源文件已更新（使用 --force 强制覆盖）")

    return (False, None)


def convert_document(
    source_file: Path,
    output_file: Path,
    converters: list,
    dry_run: bool = False,
) -> tuple[bool, Optional[str]]:
    """转换单个文档

    Args:
        source_file: 源文件路径
        output_file: 输出文件路径
        converters: 转换器列表
        dry_run: 是否为试运行（不实际写入文件）

    Returns:
        (是否成功, 错误信息)
    """
    converter = None
    for conv in converters:
        if conv.supports(source_file):
            converter = conv
            break

    if converter is None:
        return (False, f"不支持的文件类型: {source_file.suffix}")

    try:
        markdown_text = converter.convert(source_file)

        if dry_run:
            return (True, f"试运行: 将生成 {output_file} ({len(markdown_text)} 字符)")

        output_file.write_text(markdown_text, encoding="utf-8")
        return (True, None)

    except ConversionError as e:
        return (False, str(e))
    except Exception as e:
        return (False, f"未知错误: {e}")


def main() -> int:
    """主函数"""
    parser = build_arg_parser()
    args = parser.parse_args()

    # 加载配置文件
    config_path = root / "config.yaml"
    config = load_config(config_path) if config_path.exists() else None

    # 命令行参数优先级高于配置文件
    directory_arg = args.directory
    default_dir = config.conversion.default_directory if config else None

    # 如果命令行没有指定目录，使用配置文件中的默认目录
    if directory_arg is None:
        if default_dir is None:
            print("错误：未指定目录参数，且配置文件中未设置 default_directory")
            print("使用方式：python scripts/convert_documents.py [选项] <目录>")
            print("或在 config.yaml 的 conversion.default_directory 中设置默认目录")
            return 1
        directory_arg = default_dir

    recursive = args.recursive if args.recursive is not None else (config.conversion.recursive if config else False)
    force = args.force if args.force is not None else (config.conversion.force if config else False)
    dry_run = args.dry_run if args.dry_run is not None else (config.conversion.dry_run if config else False)
    verbose = args.verbose if args.verbose is not None else (config.conversion.verbose if config else False)

    import logging
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    logger = logging.getLogger(__name__)

    # 处理目录路径，支持 Windows 反斜杠格式
    target_dir_str = directory_arg
    target_dir = Path(target_dir_str).resolve()

    if not target_dir.exists():
        logger.error(f"目录不存在: {target_dir}")
        return 1

    if not target_dir.is_dir():
        logger.error(f"不是目录: {target_dir}")
        return 1

    logger.info(f"扫描目录: {target_dir} (递归: {recursive})")
    documents = find_documents(target_dir, recursive=recursive)

    if not documents:
        logger.warning("未找到任何文档文件 (.pdf, .doc, .docx)")
        return 0

    logger.info(f"找到 {len(documents)} 个文档文件")

    result = ConversionResult()

    for source_file in documents:
        logger.debug(f"处理: {source_file}")

        output_file = source_file.with_suffix(".md")

        skip, skip_reason = should_skip_conversion(
            source_file,
            output_file,
            force=force,
        )

        if skip:
            result.add_skip(source_file, skip_reason)
            logger.debug(f"  跳过: {skip_reason}")
            continue

        success, error_msg = convert_document(
            source_file,
            output_file,
            DEFAULT_CONVERTERS,
            dry_run=dry_run,
        )

        if success:
            result.add_success(source_file)
            logger.info(f"  成功: {source_file} -> {output_file}")
        else:
            result.add_error(source_file, error_msg or "未知错误")
            logger.error(f"  失败: {source_file} - {error_msg}")

    print(result.summary())

    return 0 if result.error_count == 0 else 1


def build_arg_parser() -> argparse.ArgumentParser:
    """构建命令行参数解析器"""
    parser = argparse.ArgumentParser(
        description="Word/PDF到Markdown转换工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 使用配置文件中的默认目录
  python scripts/convert_documents.py

  # 指定目录进行转换
  python scripts/convert_documents.py cases_root/sample_anatomy_case/corpus

  # 递归转换整个cases_root目录
  python scripts/convert_documents.py --recursive cases_root

  # 使用 Windows 绝对路径（支持反斜杠格式，无需引号）
  python scripts/convert_documents.py D:\\GitHub\\cases_root\\sample_anatomy_case\\corpus

  # 试运行（不实际转换，仅显示会做什么）
  python scripts/convert_documents.py --dry-run

配置文件:
  默认从项目根目录的 config.yaml 读取配置，命令行参数优先级高于配置文件。
  配置节名: conversion
    - default_directory: 默认扫描目录路径
    - recursive: 是否递归扫描子目录
    - force: 是否强制覆盖已存在的 Markdown 文件
    - dry_run: 是否为试运行模式
    - verbose: 是否输出详细日志
        """
    )

    parser.add_argument(
        "directory",
        nargs="?",
        help="要扫描的目录路径（支持 Windows 反斜杠格式，如 D:\\\\path\\\\to\\\\dir）。\n不指定时使用 config.yaml 中 conversion.default_directory 的值",
    )

    parser.add_argument(
        "-r", "--recursive",
        action="store_true",
        help="递归扫描子目录",
    )

    parser.add_argument(
        "-f", "--force",
        action="store_true",
        help="强制覆盖已存在的Markdown文件",
    )

    parser.add_argument(
        "-n", "--dry-run",
        action="store_true",
        help="试运行模式（不实际转换，仅显示会做什么）",
    )

    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="详细日志输出",
    )

    return parser


if __name__ == "__main__":
    sys.exit(main())