"""文档转换器基类和异常定义"""

from abc import ABC, abstractmethod
from pathlib import Path


class DocumentConverter(ABC):
    """文档转换器抽象基类"""

    @abstractmethod
    def supports(self, file_path: Path) -> bool:
        """判断是否支持该文件类型

        Args:
            file_path: 文件路径

        Returns:
            是否支持该文件类型
        """
        raise NotImplementedError

    @abstractmethod
    def convert(self, file_path: Path) -> str:
        """将文档转换为 Markdown 格式文本

        Args:
            file_path: 源文件路径

        Returns:
            Markdown 格式的文本

        Raises:
            ConversionError: 转换失败时抛出
        """
        raise NotImplementedError

    @abstractmethod
    def get_extension(self) -> str:
        """返回支持的文件扩展名（用于日志）

        Returns:
            文件扩展名，如 '.pdf'、'.docx'
        """
        raise NotImplementedError


class ConversionError(Exception):
    """文档转换错误"""
    pass