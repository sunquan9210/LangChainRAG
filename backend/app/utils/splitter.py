# -*- coding: utf-8 -*-
"""
中文感知的文档分块器。

大白话解释：
- 知识库里的长文档，AI 一次装不下，要先切成一段段"小短文"（切片）。
- 如果硬按字数切，容易把一句话、一个规格参数从中间切断，导致检索时"找不到完整信息"。
- 这个分块器会尽量在"自然语义边界"切：先找段落空行，再找句号、分号，实在不行才按字数切。
  这样每个切片都尽量是完整、自洽的一段内容。
"""
import re
from dataclasses import dataclass

from app.core.config import settings


@dataclass
class Chunk:
    """一个切片。"""
    text: str
    heading: str | None = None
    page: int | None = None
    index: int = 0


class ChineseTextSplitter:
    """中文感知的分块器：优先在语义边界切，带重叠。"""

    def __init__(self, chunk_size: int | None = None, chunk_overlap: int | None = None):
        # 切片目标长度（中文字符数）
        self.chunk_size = chunk_size or settings.chunk_size
        # 相邻切片的重叠长度（避免切点切断关键信息）
        self.chunk_overlap = chunk_overlap or settings.chunk_overlap
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap 必须小于 chunk_size")

    def split_text(self, text: str) -> list[str]:
        """把一段长文本切成若干切片。"""
        text = text.strip()
        if not text:
            return []
        if len(text) <= self.chunk_size:
            return [text]

        # 分隔符按优先级排列：段落 > 句号 > 分号/逗号 > 空格 > 兜底
        separators = ["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""]
        chunks: list[str] = []
        current = ""
        start = 0

        while start < len(text):
            # 剩余部分如果小于等于目标长度，直接作为最后一块
            remaining = text[start:]
            if len(remaining) <= self.chunk_size:
                chunks.append((current + remaining).strip())
                break

            # 在当前窗口内找最合适的切点
            window = text[start : start + self.chunk_size]
            cut = self._find_best_cut(window, separators)
            if cut is None:
                # 找不到好切点，强制按目标长度切
                cut = self.chunk_size

            piece = text[start : start + cut]
            if current:
                chunks.append((current + piece).strip())
            else:
                chunks.append(piece.strip())

            # 下一段的起点 = 切点 - 重叠
            next_start = start + cut - self.chunk_overlap
            if next_start <= start:
                next_start = start + 1
            start = next_start
            current = "" if start >= len(text) else text[start : start + self.chunk_overlap]

        # 去掉空切片和重复切片
        result: list[str] = []
        for c in chunks:
            c = c.strip()
            if c and (not result or result[-1] != c):
                result.append(c)
        return result

    def _find_best_cut(self, window: str, separators: list[str]) -> int | None:
        """在窗口内从后往前找第一个分隔符位置（靠近目标长度最好）。"""
        for sep in separators:
            if sep == "":
                break
            # 从后往前找分隔符
            pos = window.rfind(sep)
            if pos != -1 and pos >= self.chunk_size * 0.5:
                return pos + len(sep)
        return None

    def split_blocks(self, blocks: list) -> list[Chunk]:
        """把解析出的结构化文本块切成切片，保留标题和页码信息。"""
        chunks: list[Chunk] = []
        idx = 0
        for block in blocks:
            text = block.text.strip() if hasattr(block, "text") else str(block).strip()
            if not text:
                continue
            pieces = self.split_text(text)
            for piece in pieces:
                chunks.append(
                    Chunk(
                        text=piece,
                        heading=block.heading if hasattr(block, "heading") else None,
                        page=block.page if hasattr(block, "page") else None,
                        index=idx,
                    )
                )
                idx += 1
        return chunks
