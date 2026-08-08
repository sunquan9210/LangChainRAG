# -*- coding: utf-8 -*-
"""知识库文档 / 切片数据访问层。"""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.chunk import Chunk
from app.models.knowledge_doc import KnowledgeDoc


class KnowledgeDocRepository:
    """知识库文档表操作。"""

    @staticmethod
    def get_by_id(db: Session, doc_id: int) -> KnowledgeDoc | None:
        return db.get(KnowledgeDoc, doc_id)

    @staticmethod
    def create(
        db: Session,
        filename: str,
        file_type: str,
        file_size: int,
        storage_path: str,
        status: str = "uploading",
    ) -> KnowledgeDoc:
        doc = KnowledgeDoc(
            filename=filename,
            file_type=file_type,
            file_size=file_size,
            storage_path=storage_path,
            status=status,
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)
        return doc

    @staticmethod
    def update(db: Session, doc: KnowledgeDoc, **fields) -> KnowledgeDoc:
        for key, value in fields.items():
            setattr(doc, key, value)
        db.commit()
        db.refresh(doc)
        return doc

    @staticmethod
    def list_docs(
        db: Session,
        page: int = 1,
        page_size: int = 20,
        status: str | None = None,
        keyword: str | None = None,
    ):
        query = select(KnowledgeDoc)
        if status:
            query = query.where(KnowledgeDoc.status == status)
        if keyword:
            query = query.where(KnowledgeDoc.filename.like(f"%{keyword}%"))
        total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
        docs = db.scalars(
            query.order_by(KnowledgeDoc.id.desc()).offset((page - 1) * page_size).limit(page_size)
        ).all()
        return docs, total

    @staticmethod
    def stats(db: Session) -> dict:
        """知识库统计：文档数、切片数、总大小。"""
        doc_count = db.scalar(select(func.count()).select_from(KnowledgeDoc)) or 0
        chunk_count = db.scalar(select(func.count()).select_from(Chunk)) or 0
        total_size = db.scalar(select(func.coalesce(func.sum(KnowledgeDoc.file_size), 0))) or 0
        return {"doc_count": doc_count, "chunk_count": chunk_count, "total_size": total_size}

    @staticmethod
    def delete(db: Session, doc: KnowledgeDoc) -> None:
        """删除文档（级联删除切片）。"""
        db.delete(doc)
        db.commit()


class ChunkRepository:
    """切片表操作。"""

    @staticmethod
    def bulk_create(db: Session, chunks: list[Chunk]) -> None:
        """批量插入切片（一次性提交，性能远好于逐条插入）。"""
        db.add_all(chunks)
        db.commit()

    @staticmethod
    def list_by_doc(db: Session, doc_id: int, page: int = 1, page_size: int = 20):
        query = select(Chunk).where(Chunk.doc_id == doc_id)
        total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
        chunks = db.scalars(
            query.order_by(Chunk.chunk_index.asc()).offset((page - 1) * page_size).limit(page_size)
        ).all()
        return chunks, total

    @staticmethod
    def get_all_for_bm25(db: Session) -> list[Chunk]:
        """取全部切片（构建关键词检索索引用）。毕设规模下全量可接受。"""
        return db.scalars(select(Chunk)).all()

    @staticmethod
    def get_by_ids(db: Session, ids: list[int]) -> list[Chunk]:
        """按切片 id 批量查询（引用溯源/详情用）。"""
        if not ids:
            return []
        return db.scalars(select(Chunk).where(Chunk.id.in_(ids))).all()
