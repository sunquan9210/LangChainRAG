# -*- coding: utf-8 -*-
"""
通用小工具：随机文件名、文件大小格式化、文件类型判断等。
"""
import re
import uuid
from pathlib import Path


def random_filename(original_name: str) -> str:
    """把原始文件名改成随机名（防路径穿越/重名覆盖）。

    保留扩展名，如 "手机说明书.pdf" → "8f3a1b2c.pdf"
    """
    suffix = Path(original_name).suffix.lower()
    return f"{uuid.uuid4().hex}{suffix}"


def format_size(size_bytes: int) -> str:
    """字节数转人性化显示（B/KB/MB）。"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes / (1024 * 1024):.1f} MB"


def get_file_type(filename: str) -> str | None:
    """根据扩展名判断文件类型（小写，不带点）。"""
    suffix = Path(filename).suffix.lower().lstrip(".")
    if suffix in {"pdf", "docx", "md", "txt"}:
        return suffix
    return None


def normalize_heading(heading: str | None) -> str | None:
    """清理标题（去掉多余空格/换行，截断超长）。"""
    if not heading:
        return None
    cleaned = re.sub(r"\s+", " ", heading).strip()
    return cleaned[:100] if cleaned else None


def snippet(text: str, max_len: int = 120) -> str:
    """截取文本摘要（引用卡片展示用）。"""
    text = re.sub(r"\s+", " ", text or "").strip()
    return text[:max_len] + ("..." if len(text) > max_len else "")
