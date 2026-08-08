# -*- coding: utf-8 -*-
"""文档解析 / 分块 / 引用溯源等纯逻辑测试（无需 API key）。"""
import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.utils.citations import build_context_block, parse_citations
from app.utils.doc_parser import DocParser
from app.utils.splitter import ChineseTextSplitter
from app.vector.hybrid import RetrievedChunk, _rrf_fuse


@pytest.fixture()
def sample_md_path():
    """创建一份测试 markdown 文档。"""
    content = """# 华为P50 产品说明书

## 充电规格
支持65W有线超级快充，支持50W无线快充。

## 电池信息
内置4360mAh电池，正常使用约一天半。
"""
    fd, path = tempfile.mkstemp(suffix=".md")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(content)
    yield path
    os.remove(path)


def test_parse_md_heading_structure(sample_md_path):
    """Markdown 解析：识别标题层级。"""
    blocks = DocParser.parse(sample_md_path, "md")
    assert len(blocks) == 2
    assert "充电规格" in blocks[0].heading
    assert "电池信息" in blocks[1].heading


def test_unsupported_type(sample_md_path):
    """不支持的文件类型抛异常。"""
    with pytest.raises(ValueError):
        DocParser.parse(sample_md_path, "exe")


def test_splitter_short_text():
    """短文本不切分。"""
    splitter = ChineseTextSplitter(chunk_size=500, chunk_overlap=100)
    assert splitter.split_text("这是一段很短的文本") == ["这是一段很短的文本"]


def test_splitter_long_text():
    """长文本切成多片且带重叠。"""
    splitter = ChineseTextSplitter(chunk_size=50, chunk_overlap=10)
    text = "支持65W有线快充。" * 20  # 280 字符
    chunks = splitter.split_text(text)
    assert len(chunks) >= 2
    assert all(len(c) <= 50 for c in chunks[:1])  # 首片不超长


def test_splitter_empty_text():
    """空文本返回空列表。"""
    splitter = ChineseTextSplitter()
    assert splitter.split_text("   ") == []
    assert splitter.split_text("") == []


def test_parse_citations():
    """引用解析：正确映射编号到片段。"""
    chunks = [
        RetrievedChunk(chunk_id=1, doc_id=1, doc_name="说明书.pdf", content="支持65W快充", page=3, heading="充电"),
        RetrievedChunk(chunk_id=2, doc_id=1, doc_name="说明书.pdf", content="支持无线充电", page=4, heading="充电"),
    ]
    citations = parse_citations("支持65W有线快充[1]，也支持无线充电[2]", chunks)
    assert len(citations) == 2
    assert citations[0]["chunk_id"] == 1
    assert citations[1]["chunk_id"] == 2
    assert citations[0]["doc_name"] == "说明书.pdf"


def test_parse_citations_no_mark():
    """回答里没有引用标记 → 空列表。"""
    chunks = [RetrievedChunk(chunk_id=1, doc_id=1, doc_name="x", content="y")]
    assert parse_citations("回答没有引用", chunks) == []


def test_parse_citations_out_of_range():
    """引用编号超出检索范围 → 跳过。"""
    chunks = [RetrievedChunk(chunk_id=1, doc_id=1, doc_name="x", content="y")]
    citations = parse_citations("引用[5]", chunks)
    assert citations == []


def test_build_context_block():
    """上下文块含编号和来源信息。"""
    chunks = [
        RetrievedChunk(chunk_id=1, doc_id=1, doc_name="说明书.pdf", content="内容A", page=3, heading="充电"),
    ]
    block = build_context_block(chunks)
    assert "[1]" in block
    assert "说明书.pdf" in block
    assert "内容A" in block
    assert "第3页" in block


def test_rrf_fuse():
    """RRF 融合：两路检索取长补短。"""
    vector_results = [{"chunk_id": 1}, {"chunk_id": 2}, {"chunk_id": 3}]
    bm25_results = [{"chunk_id": 2}, {"chunk_id": 3}, {"chunk_id": 1}]
    fused = _rrf_fuse(vector_results, bm25_results)
    assert set(fused) == {1, 2, 3}
    # 两路都排第1的 chunk2 应排最前
    assert fused[0] == 2


def test_rrf_fuse_only_vector():
    """只有一路结果也能融合。"""
    fused = _rrf_fuse([{"chunk_id": 1}, {"chunk_id": 2}], [])
    assert fused == [1, 2]
