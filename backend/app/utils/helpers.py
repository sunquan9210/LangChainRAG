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


def get_file_type(filename: str) -> str | None:
    """根据扩展名判断文件类型（小写，不带点）。"""
    suffix = Path(filename).suffix.lower().lstrip(".")
    if suffix in {"pdf", "docx", "md", "txt"}:
        return suffix
    return None


def verify_file_signature(content: bytes, expected_type: str) -> bool:
    """校验文件真实类型（看文件开头"魔数"），防止改名伪装文件。

    大白话解释：
    - 每个真实文件的开头都有几个特定字节，叫"魔数"（magic number）。
      比如 PDF 一定是 %PDF 开头，Word 是 PK 开头（ZIP 容器）。
    - 一个 .exe 即使改名成 .pdf，它的开头字节还是 MZ，一验就露馅。
    - 这样能拦截"把病毒改名成 PDF"之类的伪装文件。

    返回 True 表示"开头字节符合声称的类型"，False 表示可疑。
    """
    if expected_type == "pdf":
        # PDF 文件以 %PDF 开头
        return content[:4] == b"%PDF"
    if expected_type == "docx":
        # docx 是 ZIP 容器，以 PK（0x50 0x4B）开头
        return content[:2] == b"PK"
    if expected_type in ("txt", "md"):
        # 纯文本类型比较宽松：不允许出现空字节（二进制文件通常有大量 0x00）
        return b"\x00" not in content[:4096]
    return False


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
