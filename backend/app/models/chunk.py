# -*- coding: utf-8 -*-
"""
切片表模型。

大白话解释：
- 一份商品资料很长，AI 一次装不下。入库时把它切成一段段"小短文"（切片）。
- 每一段小短文在这里记一条，包括：它属于哪个文档、原文是什么、在第几页、
  属于哪个小标题。AI 回答时引用到哪段，前端就能展示这段原文给用户看。
- 切片向量存在 Chroma 里（向量库），这里存的是文本和元数据。
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Chunk(Base):
    """知识库文档切片元数据。"""

    __tablename__ = "chunks"
    # 同一文档内切片序号唯一
    __table_args__ = (UniqueConstraint("doc_id", "chunk_index", name="uq_chunk_doc_index"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # 所属文档
    doc_id: Mapped[int] = mapped_column(ForeignKey("knowledge_docs.id"), index=True, nullable=False)
    # 切片顺序号（0,1,2...）
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    # 切片全文（引用溯源展示 / 关键词检索 BM25 用）
    content: Mapped[str] = mapped_column(Text, nullable=False)
    # 来源页码（PDF 有，其他格式可能为空）
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # 所属小标题（如"充电规格"），方便展示
    heading: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # 字符数（统计用）
    char_count: Mapped[int] = mapped_column(Integer, nullable=False)
    # Chroma 向量库中的 ID（格式：{doc_id}_{chunk_index}），删除文档时据此同步删向量
    vector_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    # 冗余元数据 JSON（文档名等，加速前端展示）
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)

    # 关联
    doc = relationship("KnowledgeDoc", back_populates="chunks")

    def __repr__(self) -> str:  # pragma: no cover - 调试用
        return f"<Chunk id={self.id} doc={self.doc_id} idx={self.chunk_index}>"
