# -*- coding: utf-8 -*-
"""
BM25 关键词检索：用 jieba 中文分词 + BM25 算法在切片里搜关键词。

大白话解释：
- 向量检索能理解"语义"（比如"手机充电快不快"能匹配到"支持65W快充"），
  但有时关键词更直接（比如搜"快充 65W"）。
- BM25 是经典的"关键词打分"算法：哪段资料里出现的词多、越稀有，得分越高。
- 两种检索各有优势，混合起来取长补短（见 hybrid.py）。
"""
from functools import lru_cache

import jieba
from rank_bm25 import BM25Okapi

from app.core.database import SessionLocal
from app.repositories.knowledge_repo import ChunkRepository

# 加载 jieba 中文词典
jieba.setLogLevel("WARNING")


def tokenize(text: str) -> list[str]:
    """中文分词：把一句话拆成有意义的词。"""
    return [w for w in jieba.lcut(text) if w.strip() and w.strip() not in {" ", "　", "\n"}]


@lru_cache
def get_bm25_index():
    """构建（缓存的）BM25 索引。

    大白话解释：
    - 入库时会建立一份"关键词 → 哪些切片含有这个词"的索引，检索时直接查。
    - 用缓存：只有文档增删时才重建，平时直接复用，性能好。
    - 注意：文档变化后需要调用 rebuild 刷新索引。
    """
    return _build_index()


def _build_index():
    """从数据库里取全部切片，构建 BM25 索引。"""
    db = SessionLocal()
    try:
        chunks = ChunkRepository.get_all_for_bm25(db)
    finally:
        db.close()

    corpus = [tokenize(c.content) for c in chunks]
    ids = [c.id for c in chunks]

    if not corpus:
        # 空知识库：不创建 BM25 对象（rank_bm25 空语料会除零崩溃），用占位索引
        return {"bm25": None, "ids": [], "size": 0}

    bm25_obj = BM25Okapi(corpus)
    return {"bm25": bm25_obj, "ids": ids, "size": len(ids)}


def rebuild_index() -> None:
    """文档入库/删除后调用：清缓存重建 BM25 索引。"""
    get_bm25_index.cache_clear()
    _build_index()  # 预构建，避免首次检索卡顿


def search(query: str, top_k: int = 8) -> list[dict]:
    """BM25 关键词检索，返回 [{chunk_id, score}]（score 为 BM25 分）。"""
    index = get_bm25_index()
    if index["size"] == 0 or index["bm25"] is None:
        return []
    query_tokens = tokenize(query)
    if not query_tokens:
        return []
    scores = index["bm25"].get_scores(query_tokens)
    # 按分数从高到低排序
    ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
    results = []
    for i in ranked[:top_k]:
        if scores[i] > 0:
            results.append({"chunk_id": index["ids"][i], "score": scores[i]})
    return results
