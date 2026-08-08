# -*- coding: utf-8 -*-
"""
文档解析器：把 PDF / DOCX / TXT / Markdown 解析成带结构的文本块。

大白话解释：
- 不同格式的文件，读取方式完全不同（PDF 要逐页抽文字，Word 要读段落）。
- 解析器把这些差异统一起来：不管传什么格式，都输出同样的结构
  [{heading: 所属标题, page: 页码, text: 内容}]，方便后续分块统一处理。
"""
import re
from dataclasses import dataclass, field


@dataclass
class ParsedBlock:
    """一段带结构的文本。"""
    text: str                  # 正文内容
    heading: str | None = None  # 所属小标题（如"充电规格"）
    page: int | None = None    # 来源页码（PDF 有值）


class DocParser:
    """文档解析器：按扩展名分发到对应的解析方法。"""

    SUPPORTED_TYPES = {"pdf", "docx", "md", "txt"}

    @classmethod
    def parse(cls, file_path: str, file_type: str) -> list[ParsedBlock]:
        """解析文档，返回结构化文本块列表。"""
        file_type = file_type.lower().lstrip(".")
        if file_type not in cls.SUPPORTED_TYPES:
            raise ValueError(f"不支持的文件类型: {file_type}")
        method = getattr(cls, f"_parse_{file_type}")
        return method(file_path)


    # ============ PDF 解析 ============

    @staticmethod
    def _parse_pdf(file_path: str) -> list[ParsedBlock]:
        """PDF 解析：逐页抽取文本，保留页码。"""
        import pymupdf  # PyMuPDF 新导入方式

        blocks: list[ParsedBlock] = []
        doc = pymupdf.open(file_path)
        try:
            for page_num in range(doc.page_count):
                page = doc.load_page(page_num)
                text = page.get_text("text").strip()
                if text:
                    # 按空行切成段落，保留页码
                    for para in re.split(r"\n\s*\n", text):
                        para = para.strip()
                        if para:
                            blocks.append(ParsedBlock(text=para, page=page_num + 1))
        finally:
            doc.close()
        return blocks


    # ============ DOCX 解析 ============

    @staticmethod
    def _parse_docx(file_path: str) -> list[ParsedBlock]:
        """Word 解析：遍历段落，识别标题样式（Heading 1/2/3）。"""
        from docx import Document

        blocks: list[ParsedBlock] = []
        current_heading: str | None = None
        paragraph_buffer: list[str] = []

        def flush() -> None:
            """把缓冲的段落合并成一块。"""
            nonlocal paragraph_buffer
            if paragraph_buffer:
                text = "\n".join(paragraph_buffer).strip()
                if text:
                    blocks.append(ParsedBlock(text=text, heading=current_heading))
            paragraph_buffer = []

        doc = Document(file_path)
        for para in doc.paragraphs:
            text = para.text.strip()
            if not text:
                continue
            style = (para.style.name or "").lower()
            # 标题样式：记录当前标题，另起一块
            if style.startswith("heading") or style == "title":
                flush()
                current_heading = text
            else:
                paragraph_buffer.append(text)
        flush()
        return blocks


    # ============ Markdown 解析 ============

    @staticmethod
    def _parse_md(file_path: str) -> list[ParsedBlock]:
        """Markdown 解析：识别 # 标题层级，构建父子关系。"""
        with open(file_path, encoding="utf-8") as f:
            lines = f.read().splitlines()

        blocks: list[ParsedBlock] = []
        heading_stack: list[str] = []  # 标题栈（支持嵌套标题）
        paragraph_buffer: list[str] = []

        def current_heading() -> str | None:
            """拼接当前所在标题链（如"产品规格 > 充电"）。"""
            return " > ".join(heading_stack) if heading_stack else None

        def flush() -> None:
            nonlocal paragraph_buffer
            if paragraph_buffer:
                text = "\n".join(paragraph_buffer).strip()
                if text:
                    blocks.append(ParsedBlock(text=text, heading=current_heading()))
            paragraph_buffer = []

        heading_re = re.compile(r"^(#{1,6})\s+(.*)$")
        for line in lines:
            match = heading_re.match(line)
            if match:
                flush()
                level = len(match.group(1))
                title = match.group(2).strip()
                # 栈操作：同层级覆盖，深层追加
                heading_stack = heading_stack[: level - 1] + [title]
            elif line.strip().startswith(("```", "~~~")):
                # 代码块原样保留（合并进缓冲）
                paragraph_buffer.append(line)
            else:
                paragraph_buffer.append(line)
        flush()
        return blocks


    # ============ TXT 解析 ============

    @staticmethod
    def _parse_txt(file_path: str) -> list[ParsedBlock]:
        """纯文本解析：按空行分段，尝试识别常见标题格式。"""
        with open(file_path, encoding="utf-8") as f:
            content = f.read()

        blocks: list[ParsedBlock] = []
        current_heading: str | None = None
        paragraph_buffer: list[str] = []
        # 常见标题特征：短行 + 结尾无标点（如"产品参数"、"一、充电规格"）
        heading_like = re.compile(r"^.{1,30}$")

        def flush() -> None:
            nonlocal paragraph_buffer
            if paragraph_buffer:
                text = "\n".join(paragraph_buffer).strip()
                if text:
                    blocks.append(ParsedBlock(text=text, heading=current_heading))
            paragraph_buffer = []

        for para in re.split(r"\n\s*\n", content):
            para = para.strip()
            if not para:
                continue
            # 单行且像是标题 → 作为标题；否则当正文
            if "\n" not in para and heading_like.match(para) and not para.endswith(("。", "；", "，", "：", "？", "！", ".")):
                flush()
                current_heading = para
            else:
                paragraph_buffer.append(para)
        flush()
        return blocks
