"""PDF 文档转换器，使用 pypdf 库"""

from pathlib import Path

from converters.base import DocumentConverter, ConversionError


class PdfConverter(DocumentConverter):
    """PDF文档转换器"""

    def __init__(self):
        try:
            import pypdf
            self.pypdf = pypdf
        except ImportError:
            raise ConversionError(
                "pypdf 库未安装。请运行: pip install pypdf>=5.0.0"
            )

    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() == ".pdf"

    def get_extension(self) -> str:
        return ".pdf"

    def convert(self, file_path: Path) -> str:
        """将PDF转换为Markdown格式

        策略：
        1. 提取所有页面的文本
        2. 保留段落分隔
        """
        if not file_path.exists():
            raise ConversionError(f"文件不存在: {file_path}")

        try:
            reader = self.pypdf.PdfReader(file_path)
            markdown_lines = []

            for page in reader.pages:
                text = page.extract_text()
                if not text or text.strip() == "":
                    continue

                for line in text.split('\n'):
                    line = line.strip()
                    if line:
                        markdown_lines.append(line)

                markdown_lines.append("")

            return '\n'.join(markdown_lines)

        except Exception as e:
            raise ConversionError(f"PDF转换失败 {file_path}: {e}") from e