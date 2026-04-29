"""文档转换模块

提供将各种文档格式转换为Markdown格式的功能。
"""

from converters.base import DocumentConverter, ConversionError
from converters.pdf_converter import PdfConverter
from converters.word_converter import WordConverter

__all__ = [
    "DocumentConverter",
    "ConversionError",
    "PdfConverter",
    "WordConverter",
]

DEFAULT_CONVERTERS = [
    PdfConverter(),
    WordConverter(),
]