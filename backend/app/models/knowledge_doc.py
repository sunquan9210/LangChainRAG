# -*- coding: utf-8 -*-
"""
知识库文档表模型。

大白话解释：
- 管理员上传的每一份商品资料（如"手机说明书.pdf"）在这里记一条。
- status 记录文档处理到哪一步了：刚上传 → 正在切片入库 → 完成（或失败）。
  前端根据 status 展示进度。
"""
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class KnowledgeDoc(Base):
    """知识库文档元数据。"""

    __tablename__ = "knowledge_docs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # 原始文件名（展示用，如"华为P50说明书.pdf"）
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    # 文件类型：pdf / docx / md / txt
    file_type: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    # 文件大小（字节）
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    # 磁盘存储路径（用随机文件名，防止用户文件名引发的安全风险）
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    # 处理状态：uploading 上传中 → processing 处理中 → ready 完成 / failed 失败
    status: Mapped[str] = mapped_column(String(20), default="uploading", index=True, nullable=False)
    # 处理失败原因（仅 failed 时有值）
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    # 切片总数（列表展示用）
    chunk_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)

    # 关联：一个文档的多个切片（删除文档时级联删除切片）
    chunks = relationship("Chunk", back_populates="doc", cascade="all, delete-orphan", lazy="selectin")

    def __repr__(self) -> str:  # pragma: no cover - 调试用
        return f"<KnowledgeDoc id={self.id} filename={self.filename} status={self.status}>"
