# -*- coding: utf-8 -*-
"""
引用溯源：解析 AI 回答中的 [编号] 标记，关联到知识库片段。

大白话解释：
- 我们让大模型在回答里标注"这段说法来自资料几"，比如"支持65W快充[1]"。
- 回答生成完后，这个模块负责：找出所有 [1][2] 标记 → 查出对应资料片段 →
  组装成前端能展示的"引用来源卡片"数据。
- 模型偶尔不按规矩标，所以做了容错：找不到的编号直接跳过，不强求。
"""
import json
import re
from typing import Any

from app.utils.helpers import snippet


def _json_safe(obj: Any) -> str:
    """转 JSON 字符串（处理中文等特殊字符）。"""
    return json.dumps(obj, ensure_ascii=False)


def parse_citations(answer: str, retrieved_chunks: list) -> list[dict]:
    """从 AI 回答中解析引用编号，映射到检索到的知识库片段。

    Args:
        answer: AI 生成的完整回答（可能含 [1][2] 标记）
        retrieved_chunks: 本次检索返回的片段列表（app.vector.hybrid.RetrievedChunk）

    Returns:
        引用条目列表：[{chunk_id, doc_id, doc_name, page, heading, snippet, score}]
    """
    if not retrieved_chunks:
        return []

    # 找到所有 [编号] 标记（去重、排序）
    ref_numbers = sorted({int(n) for n in re.findall(r"\[(\d+)\]", answer)})
    if not ref_numbers:
        return []

    citations: list[dict] = []
    seen_chunk_ids: set[int] = set()

    for num in ref_numbers:
        # 编号对应检索结果中的第几个（1-based）
        idx = num - 1
        if 0 <= idx < len(retrieved_chunks):
            chunk = retrieved_chunks[idx]
            if chunk.chunk_id in seen_chunk_ids:
                continue
            seen_chunk_ids.add(chunk.chunk_id)
            citations.append(
                {
                    "chunk_id": chunk.chunk_id,
                    "doc_id": chunk.doc_id,
                    "doc_name": chunk.doc_name,
                    "page": chunk.page,
                    "heading": chunk.heading,
                    "snippet": snippet(chunk.content, 160),
                    "score": round(float(chunk.score), 4) if chunk.score else 0.0,
                }
            )
    return citations


def build_context_block(retrieved_chunks: list) -> str:
    """把检索到的片段组装成"参考资料"文本，喂给大模型。

    大白话解释：
    - 大模型不认识你的知识库，所以要把相关片段原文拼进它的输入。
    - 每个片段编上号 [1][2]...，并注明来源文档和页码，模型回答时按编号引用。
    """
    if not retrieved_chunks:
        return ""

    lines = ["【参考资料】（回答时如引用请标注编号）"]
    for i, chunk in enumerate(retrieved_chunks, start=1):
        source = f"[{i}] 来源：《{chunk.doc_name}》"
        if chunk.page:
            source += f" 第{chunk.page}页"
        if chunk.heading:
            source += f" 章节：{chunk.heading}"
        lines.append(source)
        lines.append(chunk.content)
        lines.append("")
    return "\n".join(lines)


def clean_answer(answer: str) -> str:
    """清洗回答：合并多余空行（保留 [编号] 标记供前端渲染角标）。"""
    answer = re.sub(r"\n{3,}", "\n\n", answer)
    return answer.strip()
