"""Word 文档转换器，使用 python-docx 库"""

from pathlib import Path

from converters.base import DocumentConverter, ConversionError


class WordConverter(DocumentConverter):
    """Word文档转换器"""

    def __init__(self):
        try:
            import docx
            self.docx = docx
        except ImportError:
            raise ConversionError(
                "python-docx 库未安装。请运行: pip install python-docx>=1.1.0"
            )

    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() in {".docx"}

    def get_extension(self) -> str:
        return ".docx"

    def convert(self, file_path: Path) -> str:
        """将Word文档转换为Markdown格式

        策略：
        1. 识别标题样式（Heading 1-6）并转换为 # 标记
        2. 处理段落文本
        3. 处理加粗、斜体等格式
        4. 处理列表（有序和无序）
        5. 处理表格
        """
        if not file_path.exists():
            raise ConversionError(f"文件不存在: {file_path}")

        if file_path.suffix.lower() == ".doc":
            raise ConversionError(
                f"不支持的文件格式: .doc。请先转换为 .docx 格式。\n"
                f"可以使用 LibreOffice 或 Microsoft Word 打开后另存为 .docx 格式。"
            )

        try:
            doc = self.docx.Document(str(file_path))
            markdown_lines = []

            for paragraph in doc.paragraphs:
                style_name = paragraph.style.name

                if style_name.startswith('Heading'):
                    level = style_name.split(' ')[-1]
                    level = int(level) if level.isdigit() else 1
                    level = max(1, min(level, 6))
                    heading_prefix = '#' * level
                    text = paragraph.text.strip()
                    if text:
                        markdown_lines.append(f"{heading_prefix} {text}")
                elif paragraph.text.strip():
                    text = self._apply_paragraph_formatting(paragraph)
                    markdown_lines.append(text)
                elif markdown_lines and markdown_lines[-1] != "":
                    markdown_lines.append("")

            if doc.tables:
                markdown_lines.append("")
                for table in doc.tables:
                    table_md = self._convert_table(table)
                    markdown_lines.extend(table_md)
                    markdown_lines.append("")

            cleaned_lines = self._cleanup_empty_lines(markdown_lines)
            return '\n'.join(cleaned_lines)

        except Exception as e:
            raise ConversionError(f"Word转换失败 {file_path}: {e}") from e

    def _apply_paragraph_formatting(self, paragraph) -> str:
        """应用段落中的文本格式（加粗、斜体等）"""
        text = ""
        for run in paragraph.runs:
            run_text = run.text
            if not run_text:
                continue

            if run.bold:
                run_text = f"**{run_text}**"

            if run.italic:
                run_text = f"*{run_text}*"

            text += run_text

        return text.strip()

    def _convert_table(self, table) -> list[str]:
        """转换表格为Markdown格式"""
        if not table.rows:
            return []

        markdown_lines = []

        rows_data = []
        for row in table.rows:
            row_data = []
            for cell in row.cells:
                cell_text = cell.text.strip().replace('\n', ' ')
                row_data.append(cell_text)
            rows_data.append(row_data)

        if not rows_data:
            return []

        col_count = len(rows_data[0])
        col_widths = [
            max(len(row[i]) for row in rows_data if i < len(row))
            for i in range(col_count)
        ]

        for idx, row in enumerate(rows_data):
            cells = [cell.ljust(col_widths[i]) for i, cell in enumerate(row[:col_count])]
            markdown_lines.append("| " + " | ".join(cells) + " |")

            if idx == 0:
                separator = "| " + " | ".join(["-" * w for w in col_widths]) + " |"
                markdown_lines.append(separator)

        return markdown_lines

    def _cleanup_empty_lines(self, lines: list[str]) -> list[str]:
        """清理多余的空行"""
        cleaned = []
        empty_count = 0

        for line in lines:
            if line == "":
                empty_count += 1
                if empty_count <= 1:
                    cleaned.append(line)
            else:
                empty_count = 0
                cleaned.append(line)

        while cleaned and cleaned[0] == "":
            cleaned.pop(0)
        while cleaned and cleaned[-1] == "":
            cleaned.pop()

        return cleaned