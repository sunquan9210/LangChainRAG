# -*- coding: utf-8 -*-
"""
混合检索：向量检索 + 关键词检索，用 RRF 算法融合，可选重排（Rerank）。

大白话解释：
- 向量检索找"意思相近"的资料，关键词检索找"字面相同"的资料，各有所长。
- RRF（Reciprocal Rank Fusion）融合算法很聪明：不看分数大小，只看"排名"。
  两个检索结果里排名都靠前的片段，融合后排最前。这样不需要调权，稳定好用。
- Rerank（重排）是最后一道精细筛子：拿前 20 个候选，让专门的排序模型
  按"和问题的相关程度"重新打分排一遍，取最相关的几个。
"""
import json
from dataclasses import dataclass, field

from app.core.config import settings
from app.core.database import SessionLocal
from app.repositories.knowledge_repo import ChunkRepository
from app.vector import bm25
from app.vector.chroma_store import ChromaStore
from app.vector.embeddings import embed_query


@dataclass
class RetrievedChunk:
    """检索结果片段（供引用溯源和组装上下文用）。"""
    chunk_id: int
    doc_id: int
    doc_name: str
    content: str
    page: int | None = None
    heading: str | None = None
    score: float = 0.0


def _rrf_fuse(vector_results: list[dict], bm25_results: list[dict], k: int = 60) -> list[int]:
    """RRF 融合：合并两个检索结果，返回融合后的 chunk_id 排序。"""
    # 统计每个 chunk 在两路结果中的排名
    fused: dict[int, float] = {}

    def add_ranked(ranked_ids: list[int], weight: float = 1.0) -> None:
        for rank, cid in enumerate(ranked_ids):
            fused[cid] = fused.get(cid, 0.0) + weight / (k + rank + 1)

    add_ranked([v["chunk_id"] for v in vector_results if v.get("chunk_id") is not None])
    add_ranked([v["chunk_id"] for v in bm25_results])

    # 按融合分从高到低排序
    ranked = sorted(fused.items(), key=lambda kv: kv[1], reverse=True)
    return [cid for cid, _ in ranked]


def _load_chunks(chunk_ids: list[int]) -> dict[int, RetrievedChunk]:
    """根据切片 id 从数据库加载详细信息。"""
    db = SessionLocal()
    try:
        chunks = ChunkRepository.get_by_ids(db, chunk_ids)
    finally:
        db.close()

    result: dict[int, RetrievedChunk] = {}
    for c in chunks:
        metadata = {}
        if c.metadata_json:
            try:
                metadata = json.loads(c.metadata_json)
            except (json.JSONDecodeError, TypeError):
                metadata = {}
        result[c.id] = RetrievedChunk(
            chunk_id=c.id,
            doc_id=c.doc_id,
            doc_name=metadata.get("doc_name", f"文档{c.doc_id}"),
            content=c.content,
            page=c.page_number,
            heading=c.heading,
        )
    return result


def _rerank(query: str, candidates: list[RetrievedChunk], top_k: int) -> list[RetrievedChunk]:
    """调用 bge-reranker 重排候选片段（可选功能）。"""
    if not settings.rerank_enabled:
        # 未启用重排：直接用融合顺序，把 BM25 分映射为伪分数
        for i, c in enumerate(candidates):
            c.score = max(0.0, 1.0 - i * 0.05)
        return candidates[:top_k]

    try:
        import httpx

        response = httpx.post(
            f"{settings.zhipu_base_url}/rerank",
            headers={"Authorization": f"Bearer {settings.zhipu_api_key}"},
            json={
                "model": settings.rerank_model,
                "query": query,
                "documents": [c.content[:512] for c in candidates],
                "top_n": top_k,
            },
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
        results = sorted(data.get("results", []), key=lambda r: r.get("index", 0))
        reranked = []
        for r in results:
            idx = r.get("index", 0)
            if 0 <= idx < len(candidates):
                candidates[idx].score = r.get("relevance_score", 0.0)
                reranked.append(candidates[idx])
        return reranked or candidates[:top_k]
    except Exception:
        # 重排失败时降级：用原顺序
        for i, c in enumerate(candidates):
            c.score = max(0.0, 1.0 - i * 0.05)
        return candidates[:top_k]


def hybrid_search(query: str, top_k: int | None = None) -> list[RetrievedChunk]:
    """混合检索主入口：向量 + 关键词 → RRF 融合 → 可选重排。"""
    top_k = top_k or settings.top_k
    candidate_k = settings.rerank_candidate_k

    # 1. 向量检索（候选多一些，供重排挑选）
    try:
        query_emb = embed_query(query)
        vector_results = ChromaStore.query(query_emb, n_results=candidate_k)
    except Exception:
        vector_results = []

    # 2. 关键词检索
    bm25_results = bm25.search(query, top_k=candidate_k)

    # 3. RRF 融合得到候选排序
    fused_ids = _rrf_fuse(vector_results, bm25_results)
    if not fused_ids:
        return []

    # 4. 加载切片详情
    chunk_map = _load_chunks(fused_ids)
    candidates = [chunk_map[cid] for cid in fused_ids if cid in chunk_map]

    # 5. 可选重排
    return _rerank(query, candidates, top_k)
