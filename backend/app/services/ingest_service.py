# -*- coding: utf-8 -*-
"""
入库服务：把上传的文档 → 解析 → 分块 → 向量化 → 写入向量库和数据库。

大白话解释：
- 这是知识库的"加工车间"：管理员上传一份商品资料，这里负责把它变成 AI 能用的样子。
- 整个过程比较耗时（要调外部向量化接口），所以放在后台任务里跑，
  用户不用干等着，页面显示"处理中"即可。
"""
import json
import logging
import os

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.chunk import Chunk as ChunkModel
from app.repositories.knowledge_repo import ChunkRepository, KnowledgeDocRepository
from app.utils.doc_parser import DocParser
from app.utils.helpers import normalize_heading
from app.utils.splitter import ChineseTextSplitter, Chunk
from app.vector import bm25
from app.vector.chroma_store import ChromaStore
from app.vector.embeddings import embed_texts

logger = logging.getLogger(__name__)


def _parse_and_split(file_path: str, file_type: str) -> list[Chunk]:
    """解析文档并分块，返回分块后的切片列表。"""
    blocks = DocParser.parse(file_path, file_type)
    splitter = ChineseTextSplitter()
    return splitter.split_blocks(blocks)


def process_document(doc_id: int) -> None:
    """后台处理单个文档：解析 → 分块 → 向量化 → 双写（Chroma + SQLite）。"""
    db = SessionLocal()
    try:
        doc = KnowledgeDocRepository.get_by_id(db, doc_id)
        if doc is None:
            logger.error(f"文档不存在: {doc_id}")
            return

        # 标记为处理中
        KnowledgeDocRepository.update(db, doc, status="processing")

        # 1. 解析 + 分块
        blocks = _parse_and_split(doc.storage_path, doc.file_type)
        if not blocks:
            KnowledgeDocRepository.update(db, doc, status="failed", error_message="文档解析后没有可用内容")
            return

        # 2. 向量化（分批调用外部接口）
        texts = [b.text for b in blocks]
        try:
            vectors = embed_texts(texts)
        except Exception as e:
            logger.exception("向量化失败")
            KnowledgeDocRepository.update(db, doc, status="failed", error_message=f"向量化失败: {e}")
            return

        # 3. 组装 Chroma 元数据和 SQLite 记录
        vector_ids: list[str] = []
        chunk_models: list[ChunkModel] = []
        chroma_docs: list[str] = []
        chroma_metas: list[dict] = []

        for i, (block, vector) in enumerate(zip(blocks, vectors)):
            vector_id = f"{doc_id}_{i}"
            heading = normalize_heading(block.heading)
            metadata = {"doc_id": str(doc_id), "doc_name": doc.filename}

            # SQLite 切片记录
            chunk_models.append(
                ChunkModel(
                    doc_id=doc_id,
                    chunk_index=i,
                    content=block.text,
                    page_number=block.page,
                    heading=heading,
                    char_count=len(block.text),
                    vector_id=vector_id,
                    metadata_json=json.dumps(metadata, ensure_ascii=False),
                )
            )
            # Chroma 记录
            vector_ids.append(vector_id)
            chroma_docs.append(block.text)
            chroma_metas.append({**metadata, "chunk_index": i})

        # 4. 双写：先写 SQLite 切片（拿到自增 id），再写 Chroma 向量。
        #    向量元数据里带上 SQLite 切片 id，这样检索结果能映射回切片（引用溯源）。
        ChunkRepository.bulk_create(db, chunk_models)
        # bulk_create 已 commit，重新从库里按 vector_id 取回带 id 的切片
        for model in chunk_models:
            vector_id = model.vector_id
            # 按 vector_id 从已提交的数据中取回真实 id（ChunkModel 此时已有 id）
            chunk_index = model.chunk_index
            for meta in chroma_metas:
                if meta.get("chunk_index") == chunk_index:
                    meta["chunk_id"] = model.id
                    break
        ChromaStore.add_vectors(vector_ids, vectors, chroma_docs, chroma_metas)

        # 5. 更新文档状态
        KnowledgeDocRepository.update(db, doc, status="ready", chunk_count=len(chunk_models), error_message=None)

        # 6. 刷新关键词检索索引
        bm25.rebuild_index()

        logger.info(f"文档 {doc.filename} 入库完成，共 {len(chunk_models)} 个切片")
    except Exception:
        logger.exception(f"文档处理异常: {doc_id}")
        db.rollback()
        doc = KnowledgeDocRepository.get_by_id(db, doc_id)
        if doc:
            KnowledgeDocRepository.update(db, doc, status="failed", error_message="文档处理失败")
    finally:
        db.close()


def delete_document_data(doc_id: int) -> None:
    """删除文档时同步清理：Chroma 向量 + 刷新 BM25 索引。"""
    try:
        ChromaStore.delete_by_doc(doc_id)
    except Exception:
        logger.warning(f"Chroma 删除向量失败: doc_id={doc_id}")
    bm25.rebuild_index()


def init_chroma_and_index() -> None:
    """应用启动时：确保目录存在、Chroma 集合就绪、BM25 索引可用。"""
    os.makedirs(settings.abs_upload_dir, exist_ok=True)
    os.makedirs(settings.abs_chroma_dir, exist_ok=True)
    # 初始化 Chroma 集合
    ChromaStore.count()
    # 初始化 BM25 索引
    bm25.rebuild_index()
