# -*- coding: utf-8 -*-
"""
Chroma 向量库存储封装。

大白话解释：
- Chroma 是一个"向量数据库"：专门存"数字串 + 原文"的地方，能快速找出和问题最接近的片段。
- 这个文件把 Chroma 的操作（存向量、查向量、删向量）封装起来，
  业务代码不用关心 Chroma 的细节。
"""
from functools import lru_cache

import chromadb

from app.core.config import settings

# 全局集合名
COLLECTION_NAME = "knowledge_chunks"


@lru_cache
def get_chroma_client() -> chromadb.PersistentClient:
    """获取（缓存的）Chroma 客户端。数据持久化在磁盘目录。"""
    return chromadb.PersistentClient(path=settings.abs_chroma_dir)


@lru_cache
def get_collection():
    """获取（缓存的）向量集合。集合 = 一张"向量表"。"""
    client = get_chroma_client()
    return client.get_or_create_collection(name=COLLECTION_NAME)


class ChromaStore:
    """向量库操作。"""

    @staticmethod
    def add_vectors(
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict],
    ) -> None:
        """批量写入向量（入库时调用）。"""
        if not ids:
            return
        collection = get_collection()
        # 若部分 id 已存在，先删掉再写（支持文档重新入库）
        try:
            collection.delete(ids=ids)
        except Exception:
            pass
        collection.add(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)

    @staticmethod
    def query(query_embedding: list[float], n_results: int = 8) -> list[dict]:
        """按向量相似度查询，返回 [{id, metadata, distance}]。"""
        collection = get_collection()
        result = collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            include=["metadatas", "distances"],
        )
        ids = result.get("ids", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]
        items = []
        for i, cid in enumerate(ids):
            meta = metadatas[i] if i < len(metadatas) else {}
            # chunk_id 是 SQLite 切片主键（入库时回填进元数据），用于映射回切片
            chunk_id = meta.get("chunk_id")
            items.append(
                {
                    "id": cid,
                    "chunk_id": int(chunk_id) if chunk_id is not None else None,
                    "metadata": meta,
                    "distance": distances[i] if i < len(distances) else 1.0,
                }
            )
        return items

    @staticmethod
    def delete_by_doc(doc_id: int) -> int:
        """删除某文档的全部向量（按 doc_id 元数据过滤），返回删除数量。"""
        collection = get_collection()
        result = collection.delete(where={"doc_id": str(doc_id)})
        return len(result) if result else 0

    @staticmethod
    def count() -> int:
        """返回向量总数（统计展示用）。"""
        return get_collection().count()

    @staticmethod
    def reset_collection() -> None:
        """清空整个集合（测试/重置用）。"""
        client = get_chroma_client()
        client.delete_collection(COLLECTION_NAME)
        get_collection.cache_clear()
        get_chroma_client.cache_clear()
